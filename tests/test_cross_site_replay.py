"""Regression checks for paired component changes and the frozen cross-site controls."""
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "execution"))
import cross_site_replay as replay


class CrossSiteReplayTest(unittest.TestCase):
    def test_auc_counts_ties_as_half(self):
        self.assertEqual(replay._auc(np.array([5., 1.]), np.array([1., 0.])), .875)
        with self.assertRaises(ValueError):
            replay._auc(np.empty(0), np.ones(1))

    def test_neighborhood_scores_precede_median(self):
        # One bright red pixel saturates. One darker pixel fails the SWIR gate.
        red = np.array([.20, .03])
        green = np.array([.10, .025])
        swir = np.array([.01, .04])
        stages = replay._river_stages(red, green, swir)
        self.assertEqual(stages["full"], .5)
        self.assertGreater(stages["floor + gate"], .5)
        self.assertGreater(stages["floor + cap"], .5)
        self.assertNotEqual(stages["full"], replay._river_stages(*map(np.median, (red, green, swir)))["full"])

    def test_replayed_endpoints_and_alternate_paths(self):
        rows = replay.run(ROOT)
        self.assertEqual(len(rows), 6*7 + 7*6)
        fires = [r for r in rows if r["record"] == "BH-DFSI"]
        def mean(stage):
            return np.mean([r["value"] for r in fires if r["stage"] == stage])
        self.assertAlmostEqual(mean("baseline"), .9259347824)
        self.assertAlmostEqual(mean("full"), .8982913239)
        self.assertLess(mean("floor + soil"), mean("NBR floor"))
        self.assertGreater(mean("floor + soil + vegetation"), mean("floor + vegetation"))
        river = {r["stage"]: r["value"] for r in rows if "(11455495)" in r["site"]}
        self.assertEqual(round(river["baseline"], 3), .698)
        self.assertEqual(round(river["full"], 3), .286)

    def test_drift_fails_closed(self):
        with self.assertRaises(ValueError):
            replay._check(.8, .81, "changed control")
        with self.assertRaises(ValueError):
            replay._check(np.nan, .81, "invalid result")
