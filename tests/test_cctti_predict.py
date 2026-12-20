"""The image rule, field comparisons, site history and exact offline replay."""
import csv
import json
from pathlib import Path
import sys
import unittest
from xml.etree import ElementTree

import numpy as np
from pyproj import Geod

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
import cctti_predict as study
import cctti_prediction_stats as stats
from plot_cctti_prediction import render


def example(n=600, invert=True):
    power = np.linspace(.2, .6, n, dtype=np.float32)
    green = np.linspace(.1, .22, n, dtype=np.float32)
    if invert:
        green = green[::-1]
    b = {k: np.full(n, .15, dtype='float32') for k in study.ref.ASSETS}
    b.update(B08=(power + green*(power+.001))/2, B04=(power - green*(power+.001))/2,
             SCL=np.full(n, 5, dtype='uint8'))
    return b


def fake(code, year, flag, win, group='transfer'):
    return dict(cohort=group, year=year, code=code, flag=flag, win=win, gain=.03 if win else 0.,
                vs_ndvi=.004, vs_msavi2=.03 if win else 0., vs_savi=.03 if win else 0.,
                simple=.85 if win else .82, ndvi=.846 if win else .816, savi=.82, msavi2=.82,
                exclusion=None)


class PredictionTests(unittest.TestCase):
    def test_decision_no_labels(self):
        self.assertTrue(study.decide(example(500))['flag'])
        self.assertFalse(study.decide(example(499))['flag'])
        self.assertFalse(study.decide(example(invert=False))['flag'])
        with self.assertRaises(ValueError):
            study.decide(dict(example(), crop=np.ones(600)))
        b = example()
        b['B04'][:] = b['B08']
        self.assertFalse(study.decide(b)['flag'])
        b = example()
        b['B08'][:200] = .9
        self.assertFalse(study.decide(b)['flag'])

    def test_land_mask(self):
        b = example()
        b['SCL'][:10] = 4
        b['SCL'][10:60] = 6
        b['SCL'][60:100] = 8
        b['B11'][100:120] = 0
        self.assertEqual(study.decide(b)['land'], 490)
        self.assertFalse(study.decide(b)['flag'])

    def test_near_ties_match_direct_count(self):
        d = np.array([.1, .11, .12, .32, .14, .29, .3, .107, .02])
        power = np.arange(len(d)) / 10
        t = np.arange(len(d)) % 2 == 0
        near = (d[~t][None, :] >= d[t][:, None] - .01) & (d[~t][None, :] <= d[t][:, None] + .01)
        result = study.close_pairs(d, power, t)
        self.assertAlmostEqual(result['close_share'], near.mean())
        self.assertAlmostEqual(result['close_brightness'], (power[t][:, None] - power[~t][None, :])[near].mean())
        self.assertIsNone(study.close_pairs(np.array([0., 1.]), np.array([.1, .2]),
                                           np.array([True, False]))['close_brightness'])

    def test_new_locations(self):
        earlier = {**study.prior.sites(), **study.transfer.sites()}
        other = {(v['lon'], v['lat']) for v in earlier.values()}
        self.assertEqual(len(other), 36)
        centers = {(v['lon'], v['lat']) for v in study.rivals.frames().values()}
        geo = Geod(ellps='WGS84')
        self.assertGreater(min(geo.inv(*a, *b)[2] for a in centers for b in other), 44000)
        self.assertEqual(set(study.visits()), {f'{y}-{k}' for y in (2022, 2023)
                                               for k in ('CON', 'LEW', 'LIM')})

    def test_bootstrap_keeps_site_years_together(self):
        rows = [fake(c, y, c == 'A', False, cohort)
                for cohort in ('conditions', 'transfer') for c in ('A', 'B') for y in [1, 2]]
        w = stats.weights(rows, 2000)
        np.testing.assert_array_equal(w[:, ::2], w[:, 1::2])
        np.testing.assert_array_equal(w[:, :4].sum(axis=1), 4)
        self.assertTrue((w[:, 0] != w[:, 4]).any())
        self.assertEqual(stats.evaluate(rows)['result'], 'insufficient')
        one_side = stats.evaluate([dict(r, flag=False) for r in rows])
        self.assertIsNone(one_side['rate_gap_95'])
        self.assertEqual(one_side['discarded_draws'], 20000)
        self.assertIsNone(one_side['precision'])

    def test_confusion_and_decision(self):
        rows = [fake(str(i), 1, i % 2 == 0, i % 2 == 0,
                     'conditions' if i < 10 else 'transfer') for i in range(20)]
        res = stats.evaluate(rows)
        self.assertEqual((res['precision'], res['recall'], res['wins']), (1., 1., 10))
        self.assertEqual(res['result'], 'predictive')
        self.assertFalse(res['policies']['savi']['recommend'])
        reverse = stats.evaluate([dict(r, flag=not r['flag']) for r in rows])
        self.assertEqual(reverse['result'], 'failed')
        self.assertEqual((reverse['false_alarms'], reverse['misses']), (10, 10))

    def test_match_only_complete_years(self):
        rows = [fake(k, y, i == 0, i == 0, 'history') for y in (2022, 2023)
                for p in study.PAIRS for i, k in enumerate(p)]
        result = stats.history(rows[1:], study.PAIRS)
        self.assertEqual(result['result'], 'encouraging')
        self.assertEqual(result['all_eligible']['n'], 15)
        self.assertEqual(result['paired']['n'], 14)
        self.assertEqual(result['pair_average'], 1.)
        self.assertEqual(stats.history(rows[3:], study.PAIRS)['result'], 'insufficient')
        self.assertEqual(stats.history([dict(r, win=False) for r in rows], study.PAIRS)['result'], 'mixed')

    def test_replay(self):
        rows, report, cases = study.compute()
        self.assertEqual(len(rows), 94)
        self.assertEqual(len({r['key'] for r in rows}), 94)
        self.assertEqual(report['archive']['n'], 69)
        self.assertEqual(report['returns']['n'], 6)
        self.assertEqual(len(cases), 12)
        for r in rows:
            if r['exclusion']:
                self.assertIsNone(r['gain'])
            else:
                self.assertAlmostEqual(r['gain'], r['simple'] - max(r['savi'], r['msavi2']))
                self.assertEqual(r['win'], r['gain'] > .01 + np.finfo(float).eps)
        wheat = study.wheat_diagnostic()
        for item in wheat:
            self.assertGreaterEqual(min(item['spring'], item['winter']), 500)
            self.assertEqual(item['clears_three'], all(item['vs_' + k] > .01 + np.finfo(float).eps
                                                     for k in ('savi', 'msavi2', 'ndvi')))
            if item['group'] == 'return':
                case, = [c for c in cases if c['key'] == item['key']]
                self.assertAlmostEqual(case['vs_23_ndvi'], item['vs_ndvi'])
        for name, data in [('scores', rows), ('cases', cases), ('wheat', wheat)]:
            with (study.OUT / f'{name}.csv').open() as handle:
                saved = list(csv.DictReader(handle))
            self.assertEqual(len(data), len(saved))
            for r, stored in zip(data, saved):
                self.assertEqual(set(r), set(stored))
                for k, v in r.items():
                    if isinstance(v, float):
                        self.assertAlmostEqual(v, float(stored[k]), places=11)
                    else:
                        self.assertEqual('' if v is None else str(v), stored[k])

        def compare(a, b):
            if isinstance(a, dict):
                self.assertEqual(set(a), set(b))
                for k in a:
                    compare(a[k], b[k])
            elif isinstance(a, (list, float)):
                np.testing.assert_allclose(a, b, atol=1e-11, rtol=0)
            else:
                self.assertEqual(a, b)

        compare(report, json.loads((study.OUT / 'summary.json').read_text()))
        svg = render(cases)
        self.assertEqual(svg, (study.OUT / 'cases.svg').read_text())
        self.assertEqual(len(ElementTree.fromstring(svg).findall('.//*[@class="score"]')), 36)
