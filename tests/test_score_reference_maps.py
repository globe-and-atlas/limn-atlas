"""Offline checks for the reference-map scoring rules. Needs numpy and scipy."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "execution"))
import score_reference_maps as ref


class ReferenceScoringTest(unittest.TestCase):
    def test_auc_is_one_for_perfect_separation_and_half_for_ties(self):
        self.assertEqual(ref.auc(np.array([2.0, 3.0]), np.array([0.0, 1.0])), 1.0)
        self.assertEqual(ref.auc(np.array([0.0, 1.0]), np.array([2.0, 3.0])), 0.0)
        self.assertEqual(ref.auc(np.zeros(4), np.zeros(6)), 0.5)
        # One target above both background values, one tied with one of them: (2 + 1.5) / 4.
        self.assertAlmostEqual(ref.auc(np.array([5.0, 1.0]), np.array([1.0, 0.0])), 0.875)
        with self.assertRaises(ValueError):
            ref.auc(np.array([]), np.array([1.0]))

    def test_auc_matches_brute_force(self):
        rng = np.random.default_rng(3)
        a, b = rng.integers(0, 5, 40).astype(float), rng.integers(0, 5, 50).astype(float)
        brute = np.mean([(x > y) + 0.5 * (x == y) for x in a for y in b])
        self.assertAlmostEqual(ref.auc(a, b), brute)

    def test_water_edges_are_dropped_on_both_sides(self):
        occurrence = np.zeros((9, 9), "int16")
        occurrence[:, 5:] = 100
        occurrence[0, 0] = 50  # ambiguous: in neither class
        target, background = ref.water_classes(occurrence, np.ones((9, 9), bool), edge_px=2)
        self.assertFalse(target[:, :7].any())
        self.assertTrue(target[:, 7:].all())
        self.assertFalse(background[:, 3:].any())
        self.assertTrue(background[1:, :3].all())
        self.assertFalse(background[0, 0])

    def test_crop_classes_keep_only_field_interiors(self):
        cdl = np.full((12, 12), 24, "int16")
        cdl[:, 6:] = 5
        cdl[0, 0] = 176  # grassland: neither class, and it trims its neighbours
        target, background = ref.crop_classes(cdl, np.ones((12, 12), bool), edge_px=2)
        self.assertFalse(target[:, 4:].any())
        self.assertFalse(background[:, :8].any())
        self.assertTrue(background[:, 8:].all())
        self.assertFalse(any(target[y, x] for y, x in [(0, 0), (0, 1), (1, 0), (1, 1), (0, 2), (2, 0)]))
        self.assertTrue(target[2, 2])  # 2.8 pixels from the grassland corner, outside the 2-pixel disk
        self.assertTrue(target[5, 1])

    def test_tiles_of_one_pass_share_a_key(self):
        self.assertEqual(ref.pass_of("S2B_3VWH_20210927_1_L2A"), ref.pass_of("S2B_3VWJ_20210927_0_L2A"))
        self.assertNotEqual(ref.pass_of("S2B_3VWH_20210927_1_L2A"), ref.pass_of("S2A_3VWH_20210927_0_L2A"))

    def test_margin(self):
        self.assertEqual([ref.result(0.95, r) for r in (0.93, 0.945, 0.955, 0.97)], ["wins", "ties", "ties", "loses"])

    def test_cover_classes_split_built_and_bare_from_vegetation(self):
        wc = np.full((10, 10), 10, "int16")
        wc[:, 5:] = 50
        wc[0, 5:] = 60
        wc[9, :] = 80  # water: in neither class
        target, background = ref.cover_classes(wc, np.ones((10, 10), bool), edge_px=2)
        self.assertTrue(target[:9, 7:].all())
        self.assertFalse(target[:, :7].any())
        self.assertTrue(background[:9, :3].all())
        self.assertFalse(background[:, 3:].any())
        self.assertFalse((target | background)[9].any())

    def test_tidal_classes_leave_out_permanent_water(self):
        occ = np.zeros((10, 12), "int16")
        occ[:, 4:8] = 50
        occ[:, 8:] = 100
        target, background = ref.tidal_classes(occ, np.ones((10, 12), bool), edge_px=1)
        self.assertTrue(target[:, 5:8].all())
        self.assertFalse(target[:, 8:].any())
        self.assertTrue(background[:, :3].all())
        self.assertFalse(background[:, 3:].any())

    def test_paved_classes_keep_interiors_and_avoid_built_up(self):
        paved = np.zeros((12, 12), bool)
        paved[2:10, 2:10] = True
        wc = np.full((12, 12), 30, "int16")
        wc[:, 11] = 50
        target, background = ref.paved_classes(paved, wc, np.ones((12, 12), bool), edge_px=1)
        self.assertTrue(target[3:9, 3:9].all())
        self.assertFalse(target[2].any())
        self.assertFalse(background[2:10, 2:10].any())
        self.assertFalse(background[1, 2:10].any() or background[2:10, 1].any())
        self.assertTrue(background[1, 1])  # diagonal corner is 1.4 pixels away, outside the 1-pixel disk
        self.assertFalse(background[:, 10:].any())
        self.assertTrue(background[0, 0])

    def test_surface_filter(self):
        self.assertTrue(ref.surface_matches({"surface": "Asphalt "}, "asphalt"))
        self.assertFalse(ref.surface_matches({"surface": "concrete"}, "asphalt"))
        self.assertFalse(ref.surface_matches({}, "asphalt"))
        self.assertTrue(ref.surface_matches({}, None))

    def test_asphalt_background_avoids_pavement_of_any_surface(self):
        asphalt = np.zeros((12, 12), bool)
        asphalt[2:7, 2:7] = True
        paved = asphalt.copy()
        paved[2:7, 9:11] = True  # concrete lot: not target, and background keeps clear of it
        wc = np.full((12, 12), 30, "int16")
        target, background = ref.asphalt_classes(asphalt, paved, wc, np.ones((12, 12), bool), edge_px=1)
        self.assertTrue(target[3:6, 3:6].all())
        self.assertFalse(target[:, 7:].any())
        self.assertFalse(background[2:7, 8:12].any())
        self.assertTrue(background[10, 0])

    def test_every_record_has_three_sites_and_a_rival(self):
        self.assertEqual(set(ref.SITES), {"mepsi", "cctti", "hsai", "tfidi", "pcadi", "pcadi-asphalt"})
        for key in ("mepsi", "cctti", "hsai", "tfidi", "pcadi"):
            self.assertEqual(len(ref.SITES[key]), 3)
            self.assertIn(key, ref.RIVAL)
            self.assertIn(key, ref.OURS)


if __name__ == "__main__":
    unittest.main()
