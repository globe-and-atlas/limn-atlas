import io
import json
import sys
import tarfile
import unittest
from contextlib import redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import Mock, patch

from PIL import Image

EXECUTION_DIR = Path(__file__).resolve().parents[1] / "execution"
with patch.object(sys, "path", [str(EXECUTION_DIR), *sys.path]):
    import render_demo_gallery as gallery


PRODUCT = "S2A_MSIL2A_20230427T133151_N0509_R081_T22JCQ_20230427T183900"
SCENE = {"id": PRODUCT, "properties": {"datetime": "2023-04-27T13:31:51Z", "eo:cloud_cover": 3.4}}
TILE = {"date": SCENE["properties"]["datetime"], "dataPath": f"creo://EODATA/{PRODUCT}.SAFE/GRANULE", "shId": 123}
requires_shapely = unittest.skipUnless(find_spec("shapely") is not None, "Catalog footprint checks require Shapely")


def catalog_item(product: str, cloud: float, right: float) -> dict:
    return {
        "id": product,
        "properties": {**SCENE["properties"], "eo:cloud_cover": cloud},
        "geometry": {"type": "Polygon", "coordinates": [[[0, 0], [right, 0], [right, 10], [0, 10], [0, 0]]]},
    }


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

    def test_full_run_without_shapely_exits_before_opening_network_session(self):
        with (
            patch("sys.argv", ["render_demo_gallery.py"]),
            patch.object(gallery, "find_spec", return_value=None),
            patch.object(gallery.requests, "Session") as session,
            self.assertLogs(gallery.LOGGER, level="ERROR") as logs,
        ):
            self.assertEqual(gallery.main(), 2)
        session.assert_not_called()
        self.assertIn("python3 -m pip install Shapely==2.1.2", logs.output[0])

    @requires_shapely
    def test_catalog_ranks_full_coverage_over_a_clear_sliver_across_pages(self):
        record = {**self.record, "bbox": [0, 0, 10, 10]}
        full = catalog_item("full", 15, 10)
        session = Mock()
        session.post.side_effect = [
            Mock(**{"json.return_value": {"features": [catalog_item("sliver", 0, 2)], "context": {"next": 1}}}),
            Mock(**{"json.return_value": {"features": [full]}}),
        ]
        self.assertEqual(gallery.catalog_scene(session, record), (full, 1.0))
        self.assertEqual(session.post.call_args.kwargs["json"]["next"], 1)

    @requires_shapely
    def test_catalog_breaks_coverage_ties_by_cloud_then_product_id(self):
        record = {**self.record, "bbox": [0, 0, 10, 10]}
        preferred = catalog_item("a-best", 4, 10)
        session = Mock()
        session.post.return_value.json.return_value = {
            "features": [catalog_item("b-best", 4, 10), catalog_item("a-cloudy", 5, 10), preferred],
        }
        self.assertEqual(gallery.catalog_scene(session, record), (preferred, 1.0))

    @requires_shapely
    def test_catalog_rejects_coverage_under_ninety_percent(self):
        record = {**self.record, "bbox": [0, 0, 10, 10]}
        session = Mock()
        session.post.return_value.json.return_value = {"features": [catalog_item("partial", 0, 8.9)]}
        with self.assertRaisesRegex(gallery.SceneUnavailable, "89.00%") as rejected:
            gallery.catalog_scene(session, record)
        self.assertAlmostEqual(rejected.exception.best_coverage, 0.89)

    @requires_shapely
    def test_catalog_refuses_an_unresolved_acquisition(self):
        session = Mock()
        session.post.return_value.json.return_value = {"features": []}
        with self.assertRaisesRegex(gallery.SceneUnavailable, "Catalog found no scene"):
            gallery.catalog_scene(session, self.record)

    def test_render_excludes_low_true_color_pixel_coverage(self):
        frame = Image.new("RGBA", (gallery.SIZE, gallery.SIZE))
        frame.paste("black", (0, 0, gallery.SIZE // 2, gallery.SIZE))
        png = io.BytesIO()
        frame.save(png, format="PNG")
        entry = gallery.base_entry(self.record)
        with (
            patch.object(gallery, "catalog_scene", return_value=(SCENE, 1.0)),
            patch.object(gallery, "process_image", return_value=(png.getvalue(), TILE)),
        ):
            with self.assertRaisesRegex(gallery.SceneUnavailable, "50.00%"):
                gallery.render_entry(Mock(), self.record, entry)
        self.assertEqual(entry["trueColorValidPct"], 50.0)
        self.assertIsNone(entry["images"])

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
