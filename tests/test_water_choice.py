"""Check the blind decision rules, deployment accounting and sealed results."""
from pathlib import Path
import json
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'execution'))
from water_choice import predict, N, M, OUT
from score_water_choice import evaluate, diagnose, measure, summarize


class WaterChoiceTest(unittest.TestCase):
    def test_exact_warning_boundary(self):
        a = np.ones(10,dtype=bool)
        b = a.copy()
        b[0] = False
        result = predict(a,b,b)
        self.assertTrue(result['flag'])
        self.assertEqual(result['larger'],N)
        self.assertEqual(result['closer'],M)
        self.assertFalse(predict(~a,~a,a)['flag'])
        self.assertIsNone(predict(a,a,a)['closer'])
        self.assertFalse(predict(np.append(a,True),np.append(b,True),np.append(a,True))['flag'])

    def test_exact_pass_boundaries(self):
        water = np.arange(110)<10
        mask = np.arange(110)<9
        mask[10] = True
        self.assertTrue(measure(mask,water,~water)['passed'])
        mask[11] = True
        self.assertFalse(measure(mask,water,~water)['passed'])

    def test_diagnosis_penalizes_joint_calls(self):
        data = [dict(site=str(i),failed=actual,primary=call)
                for i,(actual,call) in enumerate([(M,M),(N,M),('both',N),
                                                   ('neither',N),(M,'abstain')])]
        r = diagnose(data,'primary')
        self.assertEqual(r['precision'],.25)
        self.assertAlmostEqual(r['coverage'],1/3)
        self.assertEqual(r['constant'],{N:1,M:1})
        self.assertFalse(r['promising'])

    def test_abstention_and_site_weight(self):
        water = np.arange(200)<100
        bad = np.arange(200)<80
        def scene(name,scl):
            return evaluate(name,predict(bad,water,scl),{N:bad,M:water,'union':water},water,~water)
        rows = [scene('W01-Q1',water),scene('W02-Q1',bad),scene('W02-Q2',np.arange(200)<90)]
        self.assertEqual(rows[0]['primary'],N)
        self.assertEqual(rows[-1]['primary'],'abstain')
        r = summarize(rows,{})
        self.assertEqual(r['policies']['primary']['rate'],.5)
        self.assertEqual(r['policies']['primary']['saved'],['W01-Q1'])
        self.assertFalse(r['deploy'])

    def test_sealed_inventory(self):
        s = json.loads((OUT/'summary.json').read_text())
        self.assertEqual(s['scenes']+len(s['excluded']),64)
        self.assertEqual(sum(s['failures'].values()),s['scenes'])
        for r in s['rules'].values():
            self.assertEqual(r['calls']+r['abstain'],s['scenes'])
            self.assertEqual(r['correct'],sum(r['directions'].values()))
