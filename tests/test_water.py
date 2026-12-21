"""Regression checks for the local water decision guide."""
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"execution"))
import build_water as water


class WaterTest(unittest.TestCase):
    def test_thresholds(self):
        a = np.array([800, 700, 601, 900], dtype="float32")/10000
        b = dict(B03=a, B04=a[::-1], B08=a[::-1], B11=a)
        scored = water.classify(b)
        self.assertFalse(scored["WRI"][1].any())
        self.assertFalse(scored["MNDWI"][1].any())
        self.assertEqual(scored["NDWI"][1].tolist(),[False,True,False,True])
        with self.assertRaises(ValueError):
            water.classify(dict(b,B03=a*0))

    def test_half_credit(self):
        a = np.array([0.,1.,0.,0.])
        y = np.array([True,True,False,False])
        self.assertEqual(water.evaluate(a,a>0,y),dict(hit=1,falseAlarm=0,auc=.75))
        with self.assertRaises(ValueError):
            water.evaluate(a,a>0,y|~y)

    def test_snapshot(self):
        raw=(water.OUT/"data.js").read_text()
        sites=json.loads(raw.removeprefix("window.waterScenes = ").strip().removesuffix(";"))
        self.assertEqual([s["scores"]["WRI"]["hit"] for s in sites],[197161,105989,11217])
        self.assertEqual([round(s["scores"]["NDWI"]["auc"],3) for s in sites],[.978,.993,1])
        for site in sites:
            self.assertEqual(set(site["scores"]),{"NDWI","MNDWI","WRI"})
            for k,v in site["scores"].items():
                self.assertTrue(0<=v["hit"]<=site["water"])
                self.assertTrue(0<=v["falseAlarm"]<=site["land"])
                self.assertTrue((water.OUT/(site["id"]+"-"+k+".png")).is_file())
