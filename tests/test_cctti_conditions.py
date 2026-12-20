"""Offline prediction, paired comparison and selection checks."""
import csv
import json
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
import cctti_conditions as study


def observations(hi, lo, n=8):
    rows = []
    for year in study.YEARS:
        for i in range(2 * n):
            high = i < n
            d = hi if high else lo
            rows.append(dict(code=str(i), year=year, high=high, delta=d, ndvi=.75,
                             fraction=float(high), positive_bsi=.8, green_share=.4, adjusted=.75 + d,
                             chosen=.75 + d if high else .75, vs_ndvi=d if high else 0,
                             vs_adjusted=0 if high else -d))
    return rows


class ConditionTests(unittest.TestCase):
    def test_protocol(self):
        frames = study.sites()
        self.assertEqual(len(frames), 48)
        self.assertEqual(len({(v['lat'], v['lon']) for v in frames.values()}), 24)
        for f in frames.values():
            for m in study.transfer.sites().values():
                self.assertGreater(max(abs(f['lat'] - m['lat']), abs(f['lon'] - m['lon'])), .26)

    def test_label_free_cutoff_and_screen(self):
        b = {k: np.full(1003, .1, dtype='float32') for k in study.ref.ASSETS}
        b['SCL'][:] = 4
        b['B08'][:] = .15
        b['B11'][:710] = .5
        b['SCL'][-1] = 6
        b['B05'][-2] = 0.
        b['B03'][-3] = 0.
        decision = study.decide(b)
        self.assertEqual((decision['sample'], decision['joint'], decision['high']), (1000, 710, True))
        b['B08'][0] = .5
        self.assertFalse(study.decide(b)['high'])
        with self.assertRaises(ValueError):
            study.decide(dict(**b, target=np.ones(1003)))
        b['SCL'][:800] = 3
        self.assertIn('reason', study.decide(b))

    def test_packing_is_lossless(self):
        v = np.array([-1, 0, 9000, 40000], dtype='float32') / 10000
        np.testing.assert_array_equal(study.pack(v).astype('float32') / 10000, v)
        with self.assertRaises(ValueError):
            study.pack(np.array([.01025]))

    def test_helping_more_does_not_imply_switching(self):
        stats = study.summarize(observations(.012, .004), {})
        self.assertTrue(stats['verdict']['predictive_enrichment'])
        self.assertTrue(stats['verdict']['practical_high'])
        self.assertFalse(stats['verdict']['recommend_switch'])
        np.testing.assert_allclose(stats['pooled']['contrast']['interval'], [.008, .008])
        self.assertAlmostEqual(stats['pooled']['vs_adjusted']['mean'], -.002)

    def test_selective_rule_must_beat_both(self):
        stats = study.summarize(observations(.008, -.003), {})
        self.assertTrue(stats['verdict']['recommend_switch'])
        self.assertFalse(stats['verdict']['practical_high'])
        self.assertAlmostEqual(stats['pooled']['vs_ndvi']['mean'], .004)
        self.assertAlmostEqual(stats['pooled']['vs_adjusted']['mean'], .0015)
        self.assertAlmostEqual(stats['annual']['2020']['hindsight_best'], .754)

    def test_cluster_resampling_pairs_the_two_years(self):
        rows = observations(.01, -.01)
        for row in rows:
            row['delta'] *= 1 if row['year'] == 2020 else -1
        stats = study.pooled(rows)
        self.assertEqual(stats['locations'], 16)
        self.assertEqual(stats['contrast']['interval'], [0., 0.])

    def test_small_group_withholds_verdict(self):
        result = study.summarize(observations(.1, -.1, 4), {})
        self.assertFalse(result['verdict']['adequate_samples'])
        self.assertIsNone(result['verdict']['predictive_enrichment'])
        self.assertIsNone(result['verdict']['recommend_switch'])

    def test_clay_uses_one_vote_per_location(self):
        clay = {'1': dict(clay_pct=20, coverage=.84), '2': dict(clay_pct=40, coverage=.9),
                '3': dict(clay_pct=50, coverage=.34)}
        s = study.soil_diagnostic(observations(.012, 0), clay)
        self.assertEqual(s['locations'], 2)
        self.assertEqual(s['split_pct'], 30.)
        self.assertEqual(s['strata']['lower_clay']['high']['n'], 2)
