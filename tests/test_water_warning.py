"""Unit checks for single-scene warning, conditional fallback and site bootstrap."""
from pathlib import Path
import sys
import unittest
import json

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'execution'))
import score_water_warning as study
from water_warning import forecast


class WarningTest(unittest.TestCase):
    def test_cutoffs_and_mask(self):
        valid = np.ones((5,11),dtype=bool)
        valid[-1,-4:] = False
        scl = np.arange(51)==0
        rejected = np.zeros(51,dtype=bool)
        p = forecast(valid,rejected,rejected,scl)
        self.assertEqual((p['land'],p['disputed'],p['edges']), (50,1,2))
        self.assertEqual(p['risk'],1)
        self.assertTrue(p['warning'])
        self.assertFalse(forecast(valid,scl,rejected,scl)['warning'])
        valid[1,0] = False
        self.assertEqual(forecast(valid,rejected[:-1],rejected[:-1],scl[:-1])['edges'],1)

    def test_site_weights_and_ties(self):
        rows = [dict(site=site,failure=y,warning=score>=1,risk=score)
                for site,y,score in [('a',True,2),('a',False,1),('b',True,1),('c',False,3)]]
        r = study.diagnostics(rows,['a','b','c'],np.array([[1,1,1],[2,1,0],[0,0,3]]))
        self.assertAlmostEqual(r['auroc'][0],1.5/4)
        self.assertAlmostEqual(r['auroc'][1],2.5/3)
        self.assertIsNone(study.points(r,2)['auroc'])
        self.assertEqual(study.interval(r['recall'])['undefined'],1)
        self.assertEqual(r['precision'][0],.5)

    def test_conditional_removal(self):
        water = np.arange(200)<100
        n = np.arange(200)<70
        m = np.arange(200)<94
        scl = np.arange(200)<102
        def example(flag):
            return study.evaluate('W01-Q1',dict(warning=flag),n,m,scl,water,~water)
        row = example(True)
        self.assertTrue(row['failure'])
        self.assertTrue(row['remove_passed'])
        self.assertFalse(row['ndwi_passed'])
        self.assertEqual(row['remove_hits'],94)
        self.assertEqual(example(False)['remove_alarms'],2)

    def test_frozen_accounting(self):
        s = json.loads((study.OUT/'summary.json').read_text())
        self.assertEqual(s['scenes']+len(s['excluded']),96)
        for r in s['rules'].values():
            self.assertEqual(sum(r[k] for k in ['tp','fp','tn','fn']),s['scenes'])
        for v in s['methods'].values():
            self.assertEqual(v['passes']-s['methods']['scl']['passes'],len(v['saved'])-len(v['lost']))

    def test_each_component_has_its_own_ranking(self):
        rows = [dict(site='a',failure=True,land=10,disputed=2,edges=1,disagreement=True,boundary=True),
                dict(site='b',failure=False,land=10,disputed=1,edges=2,disagreement=True,boundary=True)]
        for rule,value in [('disagreement',1),('boundary',0)]:
            result = study.diagnostics(rows,['a','b'],np.ones((1,2)),rule)
            self.assertEqual(result['auroc'][0],value)
