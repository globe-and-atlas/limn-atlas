"""Damage prediction and processing-stage regression checks."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'execution'))
from water_loss import risks, OUT
from water_loss_diagnosis import on_grid, outcome
from score_water_loss import diagnose


class WaterLossTest(unittest.TestCase):
    def test_exact_limits_and_invalid_boundary(self):
        valid = np.ones((10,10),bool)
        s = valid.ravel().copy()
        g = np.full(100,50)
        n = np.ones(100,int)
        n[55] = 50
        m = np.full(100,100)
        p = risks(valid,s,g,n,m)
        self.assertTrue(p['flags']['dark'])
        m[55] = 101
        self.assertFalse(risks(valid,s,g,n,m)['flags']['dark'])
        m[55] = 100
        valid[5,3] = False
        keep = valid.ravel()
        self.assertEqual(risks(valid,s[keep],g[keep],n[keep],m[keep])['counts']['deep'],0)
        self.assertFalse(risks(~valid,np.zeros(1,bool),g[:1],n[:1],m[:1])['flags']['dark'])

    def test_native_nodata_and_floor(self):
        a = np.ones((1000,1000),dtype=int)
        a[:2,:2] = [[-1000,-1],[0,4]]
        self.assertEqual(on_grid(a,-1000)[0,0],1.)
        self.assertEqual(on_grid(np.where(a==-1000,-1000,np.maximum(1,a)),-1000)[0,0],2.)
        x = np.ones(3)
        self.assertEqual(outcome([x,x,x],np.ones(3,bool))['rejected'],3)

    def test_tied_diagnostic_scores(self):
        rows = [dict(site=s,harm=h,dark=True,dark_score=v)
                for s,h,v in [('A',True,.1),('B',False,.1),('C',False,.05)]]
        r = diagnose(rows,'dark',np.array([[1,1,1],[0,1,2]]),list('ABC'))
        self.assertEqual(r['auc'][0],.75)
        self.assertTrue(np.isnan(r['auc'][1]))

    def test_frozen_outcomes(self):
        for folder in (OUT,OUT.parent/'water-loss-2025'):
            s=json.loads((folder/'summary.json').read_text())
            self.assertEqual(s['scenes']+len(s['excluded']),60)
            for region in ('interior','full'):
                trial = s[region]
                for rule in trial['rules'].values():
                    self.assertEqual(rule['tp']+rule['fn'],trial['harm'])
                    self.assertEqual(rule['fp']+rule['tn'],s['scenes']-trial['harm'])
                self.assertGreaterEqual(trial['methods']['dark']['means']['recall'],
                                        trial['methods']['always']['means']['recall'])
