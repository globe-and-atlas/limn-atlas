"""Offline checks for the rival comparison rules. Needs numpy and Pillow."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "execution"))
import render_rival_comparisons as rivals


class RivalRulesTest(unittest.TestCase):
    def test_rival_gets_exactly_our_values_in_its_own_order(self):
        ours = np.array([0.0, 0.9, 0.2, 0.5])
        shown = rivals.take_ranks(ours, np.array([4.0, 1.0, 3.0, 2.0]))
        self.assertEqual(list(shown), [0.9, 0.0, 0.5, 0.2])
        self.assertEqual(sorted(shown), sorted(ours))

    def test_match_is_full_for_the_same_order_and_near_zero_for_noise(self):
        rng = np.random.default_rng(1)
        ours = rng.random(20000)
        self.assertEqual(rivals.match(ours, rivals.take_ranks(ours, ours ** 3))["matchPct"], 100)
        self.assertLess(abs(rivals.match(ours, rivals.take_ranks(ours, rng.random(20000)))["matchPct"]), 3)
        with self.assertRaises(ValueError):
            rivals.match(np.zeros(5), np.zeros(5))

    def test_verdict_limits(self):
        self.assertEqual([rivals.verdict(p) for p in (90, 89, 70, 69, -5)], ["same", "mostly", "mostly", "different", "different"])

    def test_every_compared_record_has_a_rival(self):
        self.assertLessEqual(set(rivals.RIVALS), set(rivals.OURS))
        self.assertNotIn("mepsi", rivals.RIVALS)  # withdrawn 2026-12-17
        self.assertNotIn("tfidi", rivals.RIVALS)  # withdrawn 2026-12-17

    def test_published_scores_recompute(self):
        scores = rivals.scores()
        self.assertEqual(sum(r["rival"] > r["ours"] for r in scores["bhdfsi"]["rows"]), 5)
        self.assertEqual(sum(r["rival"] > r["ours"] for r in scores["cduai"]["rows"]), 5)
        self.assertIn({"place": "Morgan City, LA", "ours": 0.926, "rival": 0.949}, scores["cduai"]["rows"])


if __name__ == "__main__":
    unittest.main()
