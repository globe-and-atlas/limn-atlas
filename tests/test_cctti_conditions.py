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

    def test_within_site_compares_only_matching_locations(self):
        rows = observations(.003, -.001)
        rows[16].update(high=False, fraction=.2, delta=.002)
        rows[24].update(high=True, fraction=.8, delta=-.002)
        stats = study.within_site(rows[1:])
        self.assertEqual(stats['sites'], 15)
        self.assertEqual(stats['switched'], 1)
        self.assertEqual(stats['switched_high_gain_larger'], 0)

    def test_group_boundaries(self):
        rows = [dict(delta=x) for x in (-.01, .01, .011, -.011, 0.)]
        s = study.group(rows)
        self.assertEqual((s['wins'], s['ties'], s['losses']), (1, 3, 1))
        self.assertEqual((s['positive'], s['negative']), (2, 2))

    def test_frozen_predictions(self):
        frames = study.decisions()
        for year in study.YEARS:
            self.assertEqual(sum(m.get('high', False) for m in frames.values() if m['year'] == year), 10)
        self.assertEqual(sum(m['high'] != frames['2021-' + m['code']]['high']
                             for m in frames.values() if m['year'] == 2020), 4)

    def test_each_year_gets_equal_weight(self):
        rows = observations(.012, .004)
        keep = [r for r in rows if not (r['year'] == 2021 and r['code'] == '3')]
        for r in keep:
            if r['year'] == 2021:
                r['delta'] += .002
        s = study.pooled(keep)
        self.assertAlmostEqual(s['always_adjusted_vs_ndvi']['mean'], (.008 + (7 * .014 + 8 * .006) / 15) / 2)
        self.assertAlmostEqual(s['high']['mean'], .013)
        self.assertAlmostEqual(s['contrast']['mean'], .008)

    def test_offline_study(self):
        from cctti_clay import clay_sites
        from plot_cctti_conditions import render
        from xml.etree import ElementTree
        rows = study.score_rows()
        self.assertEqual(len(rows), 48)
        with (study.OUT / 'scores.csv').open() as f:
            stored = list(csv.DictReader(f))
        self.assertEqual(len(rows), len(stored))
        for r, expected in zip(rows, stored):
            for key, value in r.items():
                if isinstance(value, float):
                    self.assertAlmostEqual(value, float(expected[key]), places=12)
                else:
                    self.assertEqual('' if value is None else str(value), expected[key])
            if r['delta'] is not None:
                self.assertEqual(r['chosen'], r['adjusted'] if r['high'] else r['ndvi'])
                self.assertAlmostEqual(r['vs_ndvi'] - r['vs_adjusted'], r['delta'])
        actual = study.summarize(rows, clay_sites())
        stored = json.loads((study.OUT / 'summary.json').read_text())

        def compare(a, b):
            if isinstance(a, dict):
                self.assertEqual(set(a), set(b))
                for k in a:
                    compare(a[k], b[k])
            elif isinstance(a, (float, list)):
                np.testing.assert_allclose(a, b, atol=1e-12, rtol=0.)
            else:
                self.assertEqual(a, b)

        compare(actual, {k: v for k, v in stored.items() if not k.startswith('exploratory_without')})
        subset = [r for r in rows if r['delta'] is not None and (r['year'], r['code']) != (2020, 'FIN')]
        compare(study.pooled(subset), stored['exploratory_without_bucyrus_2020'])
        svg = render(rows, study.CUTOFF)
        self.assertEqual(svg, (study.OUT / 'conditions.svg').read_text())
        circles = ElementTree.fromstring(svg).findall('{http://www.w3.org/2000/svg}circle')
        self.assertEqual(len(circles), sum(r['delta'] is not None for r in rows))

    def test_native_clip_grid_matches_cropscape(self):
        from cctti_cdl_mirror import native_bounds
        s = study.sites()['2021-BEL']
        crs, bounds, _ = study.ref.frame_for(None, (s['lat'], s['lon']))
        self.assertEqual(native_bounds(crs, bounds), (520935, 1720305, 543225, 1742955))

    def test_source_inventory(self):
        sources = json.loads((study.OUT / 'crop-sources.json').read_text())
        self.assertEqual(set(sources), set(study.sites()))
        self.assertEqual(sum('cropscape_agreement' in m for m in sources.values()), 11)
        for k, m in sources.items():
            if k.startswith('2021-'):
                self.assertTrue(m['ids'])
                self.assertTrue(all(t.startswith('cropland_2021_') for t in m['ids']))
