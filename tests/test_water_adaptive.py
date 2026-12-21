"""Threshold and pairing checks, without network access."""
import csv
import json
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'execution'))
import score_water_adaptive as study


class AdaptiveTest(unittest.TestCase):
    def test_histogram(self):
        self.assertEqual(study.otsu(np.array([-.5,.5])), -.5+1/256)
        self.assertEqual(study.otsu(np.ones(10)), 0)
        with self.assertRaises(ValueError):
            study.otsu(np.array([np.nan]))

    def test_guard_bounds(self):
        bands = {a:np.random.default_rng(i).uniform(.01,.6,2000).astype('float32')
                 for i,a in enumerate(study.BANDS)}
        _,_,m = study.predict(bands)
        self.assertTrue(np.all(m['Guarded'] >= m['NDWI']))
        self.assertTrue(np.all(m['Guarded'] <= m['Union']))

    def test_pairing(self):
        rows = []
        for site,recalls in [('A',[.2,.6]),('B',[.8])]:
            for i,recall in enumerate(recalls):
                for method in [study.BASE,study.PRIMARY]:
                    found = .95 if method==study.PRIMARY else recall
                    rows.append(dict(scene=site+str(i),site=site,method=method,
                                     recall=found,fpr=.01,balanced=(found+.99)/2))
        result = study.summarize(rows)
        self.assertAlmostEqual(result['methods']['NDWI']['means']['recall'],.6)
        self.assertEqual(result['methods'][study.PRIMARY]['rescued'],['A0'])
        self.assertFalse(result['switch'])

    def test_peru_controls(self):
        with (study.seasons.OUT/'scores.csv').open() as f:
            controls = {r['method']:r for r in csv.DictReader(f) if r['scene']=='seasons/W06-Q1'}
        result = json.loads((study.OUT/'summary.json').read_text())
        self.assertEqual(len(result['puno']),7)
        for k,r in controls.items():
            row, = [v for v in result['puno'] if v['method']==k]
            self.assertEqual([row[a] for a in ('hits','alarms','water','land')],
                             [int(r[a]) for a in ('hit','falseAlarm','water','land')])
        self.assertNotIn('Puno Bay, Peru',result['sites'])
