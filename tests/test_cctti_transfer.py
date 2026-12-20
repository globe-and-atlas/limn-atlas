"""Controls, eligibility and interpretation of the frozen CCTTI holdout."""
import csv
import json
import sys
from pathlib import Path
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "execution"))
import cctti_transfer as trial


class TransferTests(unittest.TestCase):
    def test_frozen_geography_repeated(self):
        s = trial.sites()
        places = [{(v['lat'], v['lon']) for v in s.values() if v['year'] == y} for y in trial.YEARS]
        self.assertEqual(len(places[0]), 12)
        self.assertEqual(places[0], places[1])
        self.assertFalse(set(n.split('-')[1] for n in s) & {'IL', 'KS', 'WA'})

    def test_original_three_match_published_branch(self):
        trial.controls()

    def test_no_floor_or_clip(self):
        # NDVI of both pixels is negative. The soil penalty reverses their order.
        b = {k: np.array(vals, dtype=np.float32)
             for k, vals in {'B08': [.08, .09], 'B04': [.1, .1], 'B02': [.01, .4], 'B11': [.6, .02]}.items()}
        self.assertEqual(trial.paired(b, np.array([True, False])), (0., 1.))

    def test_incomplete_rows_fail(self):
        with self.assertRaises(ValueError):
            trial.paired({'B08': np.array([1.])}, np.array([True, False]))

    def test_tie_boundary_and_minimum(self):
        stats = trial.summary([.01, -.01, .011, -.011, .005])
        self.assertEqual((stats['wins'], stats['ties'], stats['losses']), (1, 3, 1))
        self.assertIsNone(stats['practical_gain'])

    def test_paired_site_interval(self):
        stats = trial.summary([.002] * 12)
        self.assertTrue(stats['clear_advantage'])
        self.assertFalse(stats['practical_gain'])
        np.testing.assert_allclose(stats['interval'], [.002, .002])
        self.assertTrue(trial.summary([.011] * 4 + [0] * 2)['practical_gain'])
        self.assertFalse(trial.summary([.011] * 3 + [0] * 3)['practical_gain'])

    def test_offline_holdout_replay(self):
        rows = trial.score_rows()
        self.assertEqual([(r['year'], r['site']) for r in rows if r['delta'] == ''], [(2022, 'Pendleton OR')])
        with (trial.OUT / 'scores.csv').open() as handle:
            stored = list(csv.DictReader(handle))
        self.assertEqual(len(rows), len(stored))
        for row, expected in zip(rows, stored):
            for key, value in row.items():
                if isinstance(value, float):
                    self.assertAlmostEqual(value, float(expected[key]), places=12)
                else:
                    self.assertEqual(str(value), expected[key])
        expected = json.loads((trial.OUT / 'summary.json').read_text())
        for year, count, wins in [(2022, 11, 2), (2023, 12, 0)]:
            subset = [r for r in rows if r['year'] == year and r['delta'] != '']
            stats = trial.summary([r['delta'] for r in subset])
            self.assertEqual((stats['n'], stats['wins'], stats['losses']), (count, wins, 0))
            for key in ('ndvi', 'adjusted'):
                stats[key] = np.mean([r[key] for r in subset])
            for key, value in stats.items():
                np.testing.assert_allclose(value, expected[str(year)][key], atol=1e-12, rtol=0)
        self.assertEqual(trial.comparison_plot(rows), (trial.OUT / 'differences.svg').read_text())
