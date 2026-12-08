import io
import json
import sys
import tarfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image

EXECUTION_DIR = Path(__file__).resolve().parents[1] / "execution"
with patch.object(sys, "path", [str(EXECUTION_DIR), *sys.path]):
    import render_demo_gallery as gallery


PRODUCT = "S2A_MSIL2A_20230427T133151_N0509_R081_T22JCQ_20230427T183900"
SCENE = {"id": PRODUCT, "properties": {"datetime": "2023-04-27T13:31:51Z", "eo:cloud_cover": 3.4}}
TILE = {"date": SCENE["properties"]["datetime"], "dataPath": f"creo://EODATA/{PRODUCT}.SAFE/GRANULE", "shId": 123}


def process_response(tiles):
    png = io.BytesIO()
    Image.new("RGBA", (gallery.SIZE, gallery.SIZE), "black").save(png, format="PNG")
    archive = io.BytesIO()
    with tarfile.open(fileobj=archive, mode="w") as bundle:
        for name, content in [
            ("default.png", png.getvalue()),
            ("userdata.json", json.dumps({"tiles": tiles}).encode()),
        ]:
            member = tarfile.TarInfo(name)
            member.size = len(content)
            bundle.addfile(member, io.BytesIO(content))
    return Mock(content=archive.getvalue())


class GalleryRenderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.record = gallery.load_selection()[0]

    def test_dry_run_prints_selection_without_opening_network_session(self):
        out = io.StringIO()
        with (
            patch("sys.argv", ["render_demo_gallery.py", "--dry-run"]),
            patch.object(gallery.requests, "Session") as session,
            redirect_stdout(out),
        ):
            self.assertEqual(gallery.main(), 0)
        session.assert_not_called()
        self.assertEqual(len(out.getvalue().splitlines()), 11)
        self.assertTrue(out.getvalue().startswith("bhdfsi: ["))

    def test_catalog_follows_pages_for_an_existing_pinned_product(self):
        session = Mock()
        session.post.side_effect = [
            Mock(**{"json.return_value": {"features": [], "context": {"next": 1}}}),
            Mock(**{"json.return_value": {"features": [SCENE]}}),
        ]
        self.assertEqual(gallery.catalog_scene(session, self.record, PRODUCT), SCENE)
        self.assertEqual(session.post.call_args.kwargs["json"]["next"], 1)

    def test_catalog_refuses_an_unresolved_acquisition(self):
        session = Mock()
        session.post.return_value.json.return_value = {"features": []}
        with self.assertRaisesRegex(gallery.SceneUnavailable, "Catalog found no scene"):
            gallery.catalog_scene(session, self.record, None)

    def test_process_requests_share_extent_and_single_scene_filter(self):
        session = Mock()
        session.post.return_value = process_response([TILE])
        for script in (self.record["evalscript"], gallery.TRUE_COLOR_EVALSCRIPT):
            _, tile = gallery.process_image(session, self.record["bbox"], SCENE, script)
            self.assertEqual(tile, TILE)
            self.assertTrue(session.post.call_args.kwargs["json"]["evalscript"].startswith(script))
        overlay, true_color = [call.kwargs["json"] for call in session.post.call_args_list]
        self.assertEqual(overlay["input"], true_color["input"])
        self.assertIn(PRODUCT, overlay["evalscript"])

    def test_process_refuses_empty_ambiguous_or_mismatched_tiles(self):
        for tiles in ([], [TILE, TILE], [{**TILE, "dataPath": "creo://EODATA/OTHER.SAFE"}]):
            with self.subTest(tiles=tiles):
                session = Mock()
                session.post.return_value = process_response(tiles)
                with self.assertRaises(gallery.SceneUnavailable):
                    gallery.process_image(session, self.record["bbox"], SCENE, self.record["evalscript"])
