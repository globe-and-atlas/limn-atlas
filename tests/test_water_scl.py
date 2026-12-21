"""The SCL water mask must be an actual competitor on the identical sample."""
from pathlib import Path
import json
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'execution'))
import score_water_scl as study
from water_choice import predict, N, M


class SCLTest(unittest.TestCase):
    def test_selection(self):
        n = np.arange(100)<99
        m = np.ones(100,dtype=bool)
        self.assertEqual(study.select(predict(n,m,m)),N)  # too little disagreement
        n = np.arange(100)<90
        self.assertEqual(study.select(predict(n,m,m)),M)
        self.assertEqual(study.select(predict(n,m,np.arange(100)<95)),N)

    def test_direct_classification(self):
        water = np.arange(200)<100
        n = np.arange(200)<70
        m = np.arange(200)<95
        row = study.score('W01-Q1',predict(n,m,water),n,m,water,water,~water)
        self.assertEqual(row['SCL_hits'],100)
        self.assertEqual(row['selector_hits'],95)
        self.assertEqual(row['NDWI_hits'],70)
        self.assertEqual(row['SCL_alarms'],0)

    def test_weights(self):
        w = np.arange(200)<100
        miss = np.arange(200)<50
        def scene(key,n,s):
            return study.score(key,predict(n,n,s),n,n,s,w,~w)
        rows = [scene('W01-Q1',w,miss),scene('W01-Q2',w,miss),scene('W02-Q1',miss,w)]
        r = study.summarize(rows,{})
        t = r['tests']['selector_vs_SCL']
        self.assertEqual(t['change']['passed'],0)
        self.assertEqual(t['saved'],['W01-Q1','W01-Q2'])
        self.assertEqual(t['lost'],['W02-Q1'])
        self.assertEqual(t['worst_omission'],-1)
        self.assertFalse(r['recommend'])

    def test_sealed_totals(self):
        r = json.loads((study.OUT/'summary.json').read_text())
        self.assertEqual(r['scenes']+len(r['excluded']),72)
        for name,t in r['tests'].items():
            a,b = name.split('_vs_')
            self.assertEqual(r['methods'][a]['passes']-r['methods'][b]['passes'],
                             len(t['saved'])-len(t['lost']))
        switch = r['tests']['selector_vs_NDWI']
        self.assertTrue(set(switch['saved']+switch['lost'])<=set(r['switches']))
