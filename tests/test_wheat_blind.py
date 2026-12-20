"""Regression checks for the masked declaration study."""
import csv
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
import wheat_blind as blind
import wheat_fields as wheat
import wheat_score as evaluation


def synthetic_scene(n):
    b = {k: np.full(n, .14, dtype='float32') for k in blind.ref.ASSETS}
    b['SCL'] = np.full(n, 4, dtype='uint8')
    b['B08'] = np.linspace(.16, .44, n, dtype='float32')
    return b


def dummy_summary(n, gap):
    return [dict(site=str(i), stage=stage, status='primary', simple=.9, ndvi=.9-gap, savi=.9-gap,
                 msavi2=.9-gap, vs_ndvi=gap, vs_savi=gap, vs_msavi2=gap, beats_three=gap > .01)
            for i in range(n) for stage in blind.WINDOWS]


class MaskedWheatTest(unittest.TestCase):
    def test_declaration_filter(self):
        data = dict(AN=2021, TYPPAR='PAC', NBPRO=1, PRCSUPPR1=100, GRAMEL='', CODPRO1='BAH')
        for code in ('BAA', 'BAH', 'BPA', 'BPH'):
            self.assertTrue(wheat.eligible(SimpleNamespace(**dict(data, CODPRO1=code))))
        for change in [dict(CODPRO1='BSH'), dict(AN=2020), dict(TYPPAR='X'), dict(NBPRO=2),
                       dict(PRCSUPPR1=99), dict(GRAMEL='O')]:
            self.assertFalse(wheat.eligible(SimpleNamespace(**{**data, **change})))

    def test_location_isolation(self):
        roster = blind.roster()
        coords, earlier, tokens = [], wheat.earlier(), set()
        count = 0
        for k, spec in roster['sites'].items():
            p = (spec['lon'], spec['lat'])
            self.assertGreaterEqual(wheat.distance(p, earlier), 45)
            if coords:
                self.assertGreaterEqual(wheat.distance(p, coords), 32)
            coords.append(p)
            ids, pix, _ = blind.points(k, spec)
            self.assertFalse(tokens.intersection(ids))
            tokens.update(ids)
            count += len(pix)
            with np.load(wheat.DATA / f'{k}-points.npz') as z:
                self.assertEqual(set(z.files), {'field', 'ids', 'pix'})
        self.assertEqual((len(coords), len(tokens), count), (11, 715, 76547))

    def test_temporal_intersection_and_minimum(self):
        b = {s: synthetic_scene(30) for s in blind.WINDOWS}
        b['early']['SCL'][:4] = 6
        b['middle']['SCL'][4] = 8
        b['late']['B05'][10:16] = 0.
        field = np.repeat([0, 1, 2], 10)
        dates = dict.fromkeys(b, 'fixture')
        rows = blind.predict('demo', ['x','y','z'], field, dates, b)
        self.assertEqual(len(rows), 9)
        for stage in b:
            a, low, high = [r for r in rows if r['stage'] == stage]
            self.assertEqual((a['common'], low['common'], high['common']), (5, 4, 10))
            self.assertTrue(a['eligible'])
            self.assertIsNone(low['simple'])
            self.assertGreater(high['simple'], a['simple'])
            self.assertGreater(high['ndvi'], a['ndvi'])
            nir = b[stage]['B08'][5:10]
            red = b[stage]['B04'][5:10]
            self.assertAlmostEqual(a['savi'], float(np.median(1.5*(nir-red)/(nir+red+.5))))
        self.assertEqual(blind.predict('absent', ['x','y','z'], field, {}, {}), [])

    def test_thresholds(self):
        self.assertEqual(evaluation.outcome(.75-.74), 'tie')
        self.assertEqual(evaluation.outcome(.74-.75), 'tie')
        self.assertEqual(evaluation.outcome(.01001), 'win')
        self.assertEqual(evaluation.outcome(-.01001), 'loss')
        low = evaluation.summarize(dummy_summary(5, .02))
        self.assertIsNone(low['consistent'])
        test = evaluation.summarize(dummy_summary(6, .003))
        self.assertTrue(test['consistent'])
        self.assertFalse(test['practical'])
        self.assertTrue(evaluation.summarize(dummy_summary(6, .02))['practical'])
        with self.assertRaises(ValueError):
            evaluation.summarize(dummy_summary(6, .02)[:-1])

    def test_sites_bootstrap_as_units(self):
        demo = dummy_summary(6, .0)
        for r in demo:
            v = int(r['site']) * .01
            r['vs_savi'] = {'early':v, 'middle':-v, 'late':0}[r['stage']]
        result = evaluation.summarize(demo)
        self.assertEqual(result['overall']['savi']['interval'], [0., 0.])
        self.assertFalse(result['consistent'])

    def test_incomplete_dates_never_enter_main_result(self):
        base = dummy_summary(6, -.02)
        absent = [dict(r, site='single', status='incomplete dates') for r in dummy_summary(1, .05)]
        pair = [dict(r, site='pair') for r in absent]
        for row in [absent[1], absent[2], pair[2]]:
            row['simple'] = None
        result = evaluation.summarize(base + absent + pair)
        self.assertEqual(result['overall'], evaluation.summarize(base)['overall'])
        self.assertEqual(result['two_dates']['n'], 2)
        self.assertEqual(result['one_date']['n'], 1)

    def test_changed_window_rejected(self):
        m = {s: {'window': list(w)} for s, w in blind.WINDOWS.items()}
        m['early']['window'][0] = '2021-04-01'
        with self.assertRaisesRegex(ValueError, 'Date protocol changed'):
            blind.load_samples('fixture', m, 5)

    def test_tied_ranks(self):
        self.assertAlmostEqual(blind.ref.auc(np.array([.5, .75]), np.array([.5, .25])), .875)

    def test_replay_results(self):
        from xml.etree import ElementTree as ET
        import plot_wheat_blind
        scores, fields, result = evaluation.compute()
        folder = blind.OUT
        for records, filename in [(scores, 'scores.csv'), (fields, 'fields.csv')]:
            with (folder / filename).open() as handle:
                stored = list(csv.DictReader(handle))
            expected = [{k: ('' if v is None else str(v)) for k, v in r.items()} for r in records]
            self.assertEqual(expected, stored)
        self.assertEqual(result, json.loads((folder / 'summary.json').read_text()))
        chart = plot_wheat_blind.render(scores, fields, result)
        self.assertEqual(chart, (folder / 'comparisons.svg').read_text())
        cells = ET.fromstring(chart).findall(".//*[@class='score']")
        self.assertEqual(len(cells), 99)
        self.assertEqual(sum(c.text == '–' for c in cells), 3*sum(r['simple'] is None for r in scores))
        self.assertEqual(len(scores), 33)
        self.assertEqual(sum(r['winter']+r['spring']+r['lost'] for r in fields), 715)

    def test_changed_key_does_not_score(self):
        from unittest.mock import patch
        with patch.object(evaluation, 'replay', return_value=([], {})), patch.object(
                evaluation, 'sha', return_value='changed'):
            with self.assertRaisesRegex(ValueError, 'Answer file differs'):
                evaluation.compute()

    def test_pair_influence(self):
        import wheat_sensitivity as sensitivity
        w, s = np.array([.5, .7, .85]), np.array([.4, .5, .9, .95])
        matrix = sensitivity.pair_credit(w, s)
        self.assertEqual(matrix[0, 1], .5)
        expected = [blind.ref.auc(np.delete(w, i), s) for i in range(w.size)]
        expected.extend(blind.ref.auc(w, np.delete(s, i)) for i in range(s.size))
        np.testing.assert_array_equal(sensitivity.omit_one(matrix), expected)
        rows = sensitivity.influence()
        with (blind.OUT / 'sensitivity.csv').open() as handle:
            self.assertEqual([{k: str(v) for k, v in r.items()} for r in rows], list(csv.DictReader(handle)))
        self.assertEqual(len(rows), 24)
        self.assertEqual([(r['site'], r['stage'], r['deletions_beating_three']) for r in rows
                          if r['deletions_beating_three']], [('Q06', 'early', 51), ('Q06', 'middle', 49)])
