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
        self.assertEqual(len(out.getvalue().splitlines()), 16)
        self.assertTrue(out.getvalue().startswith("bhdfsi: ["))

    def test_failed_selection_uses_review_frames_of_non_live_records(self):
        selection = gallery.load_selection(failed=True)
        self.assertEqual([record["key"] for record in selection], list(gallery.FAILED))
        for record in selection:
            frame = gallery.FAILED[record["key"]]
            self.assertFalse(record["canRender"], record["key"])
            self.assertTrue(record["evalscript"], record["key"])
            self.assertEqual(record["bookmark"]["date"], frame["date"])
            self.assertEqual(record["inferenceLimit"], frame["reason"])
            self.assertEqual(record["frameLabel"], frame["frame"])
            self.assertTrue(record["retainedFormula"], record["key"])
            entry = gallery.base_entry(record)
            self.assertEqual(entry["frameLabel"], frame["frame"])
        self.assertFalse(set(gallery.FAILED) & set(gallery.FEATURED))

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
        self.assertEqual(gallery.catalog_scene(session, record), ([full], 1.0))
        self.assertEqual(session.post.call_args.kwargs["json"]["next"], 1)

    @requires_shapely
    def test_catalog_prefers_the_clearest_tile_that_covers_the_frame(self):
        record = {**self.record, "bbox": [0, 0, 10, 10]}
        clear = catalog_item("clear", 1, 9.5)
        session = Mock()
        session.post.return_value.json.return_value = {"features": [catalog_item("cloudy-full", 24, 10), clear]}
        scenes, coverage = gallery.catalog_scene(session, record)
        self.assertEqual(scenes, [clear])
        self.assertAlmostEqual(coverage, 0.95)

    @requires_shapely
    def test_catalog_breaks_coverage_ties_by_cloud_then_product_id(self):
        record = {**self.record, "bbox": [0, 0, 10, 10]}
        preferred = catalog_item("a-best", 4, 10)
        session = Mock()
        session.post.return_value.json.return_value = {
            "features": [catalog_item("b-best", 4, 10), catalog_item("a-cloudy", 5, 10), preferred],
        }
        self.assertEqual(gallery.catalog_scene(session, record), ([preferred], 1.0))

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

    @requires_shapely
    def test_catalog_joins_adjacent_tiles_of_one_pass(self):
        record = {**self.record, "bbox": [0, 0, 10, 10]}
        west = catalog_item("S2A_MSIL2A_20230427T133151_N0509_R081_T22JCQ_20230427T183900", 3, 6)
        east = catalog_item("S2A_MSIL2A_20230427T133151_N0509_R081_T22JDQ_20230427T183900", 9, 10)
        east["geometry"]["coordinates"][0] = [[5, 0], [10, 0], [10, 10], [5, 10], [5, 0]]
        other_pass = catalog_item("S2B_MSIL2A_20230425T132239_N0509_R038_T22JDQ_20230425T170000", 0, 8)
        session = Mock()
        session.post.return_value.json.return_value = {"features": [east, other_pass, west]}
        self.assertEqual(gallery.catalog_scene(session, record), ([west, east], 1.0))

    @requires_shapely
    def test_catalog_prefers_a_clear_joined_pass_over_a_cloudy_single_tile(self):
        record = {**self.record, "bbox": [0, 0, 10, 10]}
        west = catalog_item("S2A_MSIL2A_20230427T133151_N0509_R081_T22JCQ_20230427T183900", 1, 6)
        east = catalog_item("S2A_MSIL2A_20230427T133151_N0509_R081_T22JDQ_20230427T183900", 2, 10)
        east["geometry"]["coordinates"][0] = [[5, 0], [10, 0], [10, 10], [5, 10], [5, 0]]
        cloudy = catalog_item("S2B_MSIL2A_20230425T132239_N0509_R038_T22JDQ_20230425T170000", 24, 10)
        session = Mock()
        session.post.return_value.json.return_value = {"features": [cloudy, east, west]}
        self.assertEqual(gallery.catalog_scene(session, record), ([west, east], 1.0))

    @requires_shapely
    def test_catalog_never_joins_tiles_from_different_passes(self):
        record = {**self.record, "bbox": [0, 0, 10, 10]}
        west = catalog_item("S2A_MSIL2A_20230427T133151_N0509_R081_T22JCQ_20230427T183900", 3, 6)
        east = catalog_item("S2B_MSIL2A_20230425T132239_N0509_R038_T22JDQ_20230425T170000", 0, 10)
        east["geometry"]["coordinates"][0] = [[5, 0], [10, 0], [10, 10], [5, 10], [5, 0]]
        session = Mock()
        session.post.return_value.json.return_value = {"features": [east, west]}
        with self.assertRaisesRegex(gallery.SceneUnavailable, "60.00%"):
            gallery.catalog_scene(session, record)

    def test_process_accepts_one_tile_per_product_of_a_joined_pass(self):
        other = PRODUCT.replace("T22JCQ", "T22JDQ")
        scenes = [SCENE, {**SCENE, "id": other}]
        tiles = [TILE, {**TILE, "dataPath": f"creo://EODATA/{other}.SAFE/GRANULE", "shId": 124}]
        session = Mock()
        session.post.return_value = process_response(tiles)
        _, reported = gallery.process_image(session, self.record["bbox"], scenes, self.record["evalscript"])
        self.assertEqual(reported, tiles)
        session.post.return_value = process_response([TILE, TILE])
        with self.assertRaises(gallery.SceneUnavailable):
            gallery.process_image(session, self.record["bbox"], scenes, self.record["evalscript"])

    def test_render_retries_an_empty_process_answer(self):
        png = io.BytesIO()
        Image.new("RGBA", (gallery.SIZE, gallery.SIZE), "black").save(png, format="PNG")
        empty = gallery.SceneUnavailable("Process reported 0 matching tiles", transient=True)
        entry = gallery.base_entry(self.record)
        with (
            patch.object(gallery, "catalog_scene", return_value=([SCENE], 1.0)),
            patch.object(gallery, "process_image", side_effect=[empty, *[(png.getvalue(), [TILE])] * 3]),
            patch.object(gallery, "sleep") as wait,
            patch.object(gallery, "write_atomic"),
            patch.object(Path, "mkdir"),
        ):
            gallery.render_entry(Mock(), self.record, entry)
        wait.assert_called_once()
        self.assertTrue(entry["images"]["overlay"].endswith("-overlay.png"))

    def test_render_rejects_an_overlay_that_does_not_repeat(self):
        def frame(colour):
            png = io.BytesIO()
            Image.new("RGBA", (gallery.SIZE, gallery.SIZE), colour).save(png, format="PNG")
            return png.getvalue(), [TILE]
        entry = gallery.base_entry(self.record)
        answers = [frame("black"), frame("red"), frame("blue")] * gallery.ATTEMPTS
        with (
            patch.object(gallery, "catalog_scene", return_value=([SCENE], 1.0)),
            patch.object(gallery, "process_image", side_effect=answers),
            patch.object(gallery, "sleep"),
        ):
            with self.assertRaisesRegex(gallery.SceneUnavailable, "every Catalog tile|repeat"):
                gallery.render_entry(Mock(), self.record, entry)
        self.assertIsNone(entry["images"])

    def test_render_excludes_low_true_color_pixel_coverage(self):
        frame = Image.new("RGBA", (gallery.SIZE, gallery.SIZE))
        frame.paste("black", (0, 0, gallery.SIZE // 2, gallery.SIZE))
        png = io.BytesIO()
        frame.save(png, format="PNG")
        entry = gallery.base_entry(self.record)
        with (
            patch.object(gallery, "catalog_scene", return_value=([SCENE], 1.0)),
            patch.object(gallery, "process_image", return_value=(png.getvalue(), [TILE])),
        ):
            with self.assertRaisesRegex(gallery.SceneUnavailable, "50.00%"):
                gallery.render_entry(Mock(), self.record, entry)
        self.assertEqual(entry["trueColorValidPct"], 50.0)
        self.assertIsNone(entry["images"])

    def test_process_requests_share_extent_and_single_scene_filter(self):
        session = Mock()
        session.post.return_value = process_response([TILE])
        for script in (self.record["evalscript"], gallery.TRUE_COLOR_EVALSCRIPT):
            _, tiles = gallery.process_image(session, self.record["bbox"], [SCENE], script)
            self.assertEqual(tiles, [TILE])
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
                    gallery.process_image(session, self.record["bbox"], [SCENE], self.record["evalscript"])
