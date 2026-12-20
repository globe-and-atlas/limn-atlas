"""Regression checks for the paired wheat study and blind decision."""
import csv
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'execution'))
import two_date as trial
import two_date_score as score
from wheat_fields import distance


def fake_scene(n,swir):
    b = {k:np.full(n,.10,dtype='float32') for k in trial.w.ref.ASSETS}
    b['B08'] = np.linspace(.25,.55,n,dtype='float32')
    b['B11'][:] = swir
    b['SCL'][:] = 4
    return b


def mock_row(i,gap,other=None):
    r = dict(site=f'S{i}',candidate=.75)
    for k in score.CONTROLS:
        diff = other if k=='mean_ndvi' and other is not None else gap
        r[k] = .75-diff
        r['vs_'+k] = diff
    r['simultaneous'] = all(score.outcome(r['vs_'+k])=='win' for k in score.COMPARISONS)
    return r


class TwoDateTest(unittest.TestCase):
    def test_replay(self):
        import xml.etree.ElementTree as ET
        import plot_two_date
        import two_date_influence
        fields,table,summary = score.compute()
        self.assertEqual(len(fields),16)
        self.assertEqual(len(table),12)
        self.assertEqual(sum(r['spring']+r['winter'] for r in table),1027)
        self.assertEqual(sum(r['pixels'] for r in fields),80442)
        self.assertEqual(json.loads((trial.OUT/'summary.json').read_text()),summary)
        for name,group in [('fields',fields),('scores',table),('influence',two_date_influence.check())]:
            with (trial.OUT/f'{name}.csv').open() as stream:
                saved = list(csv.DictReader(stream))
            self.assertEqual(saved,[{k:str(v) for k,v in r.items()} for r in group])
        svg = plot_two_date.render(fields,table,summary)
        self.assertEqual(svg,(trial.OUT/'comparisons.svg').read_text())
        xml = ET.fromstring(svg)
        for kind,count in [('gap',24),('missing',4),('auc',120)]:
            self.assertEqual(len(xml.findall(".//*[@class='"+kind+"']")),count)
        self.assertEqual(sum(r['simultaneous'] for r in table),1)
        self.assertFalse(summary['switch'])

    def test_changed_answers_rejected(self):
        from unittest.mock import patch
        real = trial.w.sha
        with patch.object(trial.w,'sha',side_effect=lambda p:'x' if p.name=='answers.json' else real(p)):
            with self.assertRaisesRegex(ValueError,'Answer key'):
                score.compute()

    def test_leave_one_field_reselects_best(self):
        from two_date_influence import field_omissions
        rng = np.random.default_rng(35)
        rows = [dict(zip(trial.NAMES,rng.random(len(trial.NAMES)),strict=True)) for _ in range(12)]
        winter = np.array([True]*7+[False]*5)
        check = field_omissions(rows,winter)
        direct = [score.score_site(rows[:i]+rows[i+1:],np.delete(winter,i)) for i in range(len(rows))]
        self.assertGreater(len(set(r['leaders'] for r in direct)),1)
        self.assertEqual(check['simultaneous'],sum(r['simultaneous'] for r in direct))
        self.assertEqual(check['min_single'],min(r['vs_best_single'] for r in direct))
        self.assertEqual(check['max_mean'],max(r['vs_mean_ndvi'] for r in direct))


    def test_disjoint_geometry(self):
        info = trial.roster()
        us,qc = trial.previous()
        coords,seen = [],set()
        n = 0
        for site,spec in info['sites'].items():
            pt = spec['lon'],spec['lat']
            self.assertGreaterEqual(distance(pt,us),45)
            self.assertGreaterEqual(distance(pt,qc),24)
            if coords:
                self.assertGreaterEqual(distance(pt,coords),24)
            coords.append(pt)
            ids,pix,_ = trial.w.points(site,spec,data=trial.DATA)
            self.assertFalse(seen.intersection(ids))
            seen.update(ids)
            n += len(pix)
            with np.load(trial.DATA/f'{site}-points.npz') as z:
                self.assertEqual(set(z.files),{'ids','pix','field'})
        self.assertEqual((len(coords),len(seen),n),(16,1409,120123))

    def test_earlier_multiplier_later_ndvi(self):
        early,late = fake_scene(12,.54),fake_scene(12,.05)
        late['B08'] = late['B08'][::-1].copy()
        a,b = [{k:d[k] for k in trial.w.transfer.BANDS} for d in (early,late)]
        scores = trial.pixel_scores(a,b)
        def nd(d):
            return (d['B08']-d['B04'])/(d['B08']+d['B04']+.001)
        x,y = a['B11']+a['B04'],a['B08']+a['B02']
        factor = 1-np.maximum(0,(x-y)/(x+y+.001))
        np.testing.assert_array_equal(scores['candidate'],nd(b)*factor)
        np.testing.assert_array_equal(scores['mean_ndvi'],(nd(a)+nd(b))/2)
        np.testing.assert_array_equal(scores['early_simple'],nd(a)*factor)
        np.testing.assert_array_equal(scores['late_simple'],nd(b))
        self.assertNotAlmostEqual(float(np.median(scores['candidate'])),float(np.median(nd(b))*np.median(factor)))
        self.assertEqual(set(scores),set(trial.NAMES))

    def test_common_centers_and_aggregation(self):
        b = dict(early=fake_scene(20,.5),late=fake_scene(20,.06))
        b['early']['SCL'][:4] = 6
        b['late']['B05'][4] = 0
        b['late']['SCL'][10:16] = 8
        field = np.repeat([0,1],10)
        a,c = trial.predict('S',['a','b'],field,b)
        self.assertEqual((a['common'],c['common']),(5,4))
        self.assertTrue(a['eligible'])
        self.assertFalse(c['eligible'])
        values = trial.pixel_scores(*[{k:b[t][k][5:10] for k in trial.w.transfer.BANDS} for t in trial.DATES])
        for name in trial.NAMES:
            self.assertEqual(a[name],float(np.median(values[name])))
            self.assertIsNone(c[name])
        missing = trial.predict('S',['a','b'],field,{'early':b['early']})
        self.assertTrue(all(not r['eligible'] and not r['common'] for r in missing))

    def test_hindsight_benchmark_and_ties(self):
        rows = [dict.fromkeys(trial.NAMES,v) for v in [.5,.75,.5,.25]]
        for k in ('early_savi','late_ndvi'):
            rows[0][k] = .6
        observed = score.score_site(rows,np.array([True,True,False,False]))
        self.assertEqual(observed['leaders'],'early_savi late_ndvi')
        self.assertEqual(observed['best_single'],1.)
        self.assertEqual(observed['vs_best_single'],-.125)
        self.assertEqual(observed['vs_mean_ndvi'],0.)
        self.assertFalse(observed['simultaneous'])

    def test_practical_and_consistency_rules(self):
        self.assertIsNone(score.summarize([])['switch'])
        self.assertIsNone(score.summarize([mock_row(i,.04) for i in range(5)])['switch'])
        self.assertTrue(score.summarize([mock_row(i,.02) for i in range(6)])['switch'])
        self.assertFalse(score.summarize([mock_row(i,.02,.01) for i in range(6)])['switch'])
        small = score.summarize([mock_row(i,.005) for i in range(6)])
        self.assertTrue(small['consistent']['best_single'])
        self.assertFalse(small['practical'])
        threshold = score.summarize([mock_row(i,.04 if i<4 else -.2) for i in range(6)])
        self.assertTrue(threshold['practical'])
        self.assertFalse(threshold['switch'])
        with self.assertRaises(ValueError):
            score.summarize([mock_row(0,.3)]*6)

    def test_bootstrap_pairs_and_order(self):
        rows = [mock_row(i,i*.02,-i*.02) for i in range(9)]
        a = score.summarize(rows)
        self.assertEqual(a,score.summarize(rows[::-1]))
        summary = a['comparisons']
        for k in ('interval','leave_one_out'):
            np.testing.assert_allclose(summary['best_single'][k],-np.array(summary['mean_ndvi'][k])[::-1])
