"""Held-out observation timing, calendar controls and mask checks."""
import csv
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'execution'))
import wheat_timing as trial
import wheat_timing_model as model
import wheat_timing_score as score
import wheat_timing_fields as fields


def scene(n):
    b = {k:np.full(n,.10,dtype='float32') for k in trial.w.ref.ASSETS}
    b['B08'] = np.linspace(.25,.55,n,dtype='float32')
    b['B11'][:] = .47
    b['SCL'][:] = 4
    return b


def row(i,first=.02,may12=.03):
    r = dict(site=str(i),n_dates=2,heat='20240514',first='20240501',may12='20240501',
             best=.82,heat_ndvi=.80,random=.81,random_exact=.5,random_near=.5)
    for k,d in [('heat',0),('first',first),('may12',may12)]:
        r.update({k+'_auc':.82-d,k+'_regret':d,k+'_exact':d==0,k+'_near':d<=.01})
        r['vs_'+k] = d
    return r


class Timing(unittest.TestCase):
    def test_heat_inputs(self):
        weather = {str(y):dict(t=([-2.] if y==2014 else [5.])*80) for y in model.NORMAL}
        weather['2024'] = dict(t=[-3.]*30+[1.])
        v = model.curve(weather,2024)
        self.assertEqual(v[0],5)
        self.assertEqual(v[-1],321)
        self.assertEqual(model.target(2024,v,43),'20240410')
        self.assertEqual(model.target(2024,v,999),'20240619')
        weather['2024']['t'].append(12.)
        with self.assertRaises(ValueError):
            model.curve(weather,2024)

    def test_training_ties(self):
        train = {'Q':{'observed':{'20230421':1.,'20230507':.5}}}
        cal = model.fit((1,3,4,8,9),train,lambda k,p:'20230507' if p==4 else '20230421')
        self.assertEqual(cal['ties'],[1,3,8,9])
        self.assertEqual(cal['parameter'],3)

    def test_dates(self):
        targets = dict(heat='20240511',fixed='20240419')
        r = trial.choose('D',{'early':'20240501','middle':'20240521'},targets)
        self.assertEqual(r['heat'],'20240501')
        self.assertEqual(r['may12'],'20240521')
        self.assertEqual(r['first'],r['fixed'])
        r = trial.choose('D',{'middle':'20240524','late':'20240616'},targets)
        self.assertEqual(r['heat'],'20240524')
        self.assertIsNone(r['early'])
        self.assertIsNone(trial.choose('D',{},targets)['heat'])

    def test_matched_pixels(self):
        b = {s:scene(20) for s in trial.DATES}
        b['early']['B03'][:3]=0
        b['middle']['SCL'][3:5]=6
        b['late']['SCL'][10:16]=9
        ids,field = ['a','b'],np.repeat([0,1],10)
        r,t = trial.predict('D',ids,field,b)
        self.assertEqual([r['common'],t['common']],[5,4])
        self.assertIsNone(t['late_ndvi'])
        n = b['late']['B08'][5:10]
        expected = (n-.1)/(n+.1+.001)*(1-np.maximum(0,(.57-(n+.1))/(.57+(n+.1)+.001)))
        for stage in trial.DATES:
            self.assertAlmostEqual(r[stage+'_simple'],float(np.median(expected)),places=6)
        del b['late']
        r,t = trial.predict('D',ids,field,b)
        self.assertTrue(t['eligible'])
        self.assertIsNone(r['late_simple'])
        del b['early']
        self.assertFalse(trial.predict('D',ids,field,b)[0]['eligible'])

    def test_pair_ranking_ties(self):
        q = trial.choose('D',dict(early='20240505',late='20240601'),
                         dict(heat='20240521',fixed='20240419'))
        test = [dict(early_simple=0,early_ndvi=1,late_simple=v,late_ndvi=v) for v in (1,1,0,1)]
        r = score.score_site(test,np.array([True,True,False,False]),q)
        self.assertEqual(r['heat_auc'],.75)
        self.assertEqual(r['first_auc'],.5)
        self.assertEqual(r['random'],.625)
        self.assertEqual(r['random_near'],.5)
        self.assertTrue(r['heat_exact'])
        self.assertIsNone(r['middle_simple'])
        self.assertEqual(score.outcome(.81-.80),'tie')

    def test_decision(self):
        make = lambda n,**kwargs: score.summarize([row(i,**kwargs) for i in range(n)])
        self.assertIsNone(make(5)['switch'])
        self.assertTrue(make(6)['switch'])
        self.assertFalse(make(6,first=.01)['switch'])
        self.assertFalse(make(6,may12=0.)['consistent'])
        rows = [row(i) for i in range(8)]
        rows[-1] = row(7,first=-.11)
        self.assertEqual(score.summarize(rows),score.summarize(rows[::-1]))
        self.assertFalse(score.summarize(rows)['consistent'])
        with self.assertRaises(ValueError):
            score.summarize(rows+rows)

    def test_field_omission(self):
        q = trial.choose('D',dict(early='20240501',middle='20240511',late='20240601'),
                         dict(heat='20240514',fixed='20240419'))
        gen = np.random.default_rng(556)
        a = [dict(zip(trial.NAMES,gen.integers(0,5,len(trial.NAMES)),strict=True)) for _ in range(15)]
        winter = np.arange(len(a))%2==0
        gaps = [score.score_site(a[:i]+a[i+1:],np.delete(winter,i),q)['heat_regret']
                for i in range(len(a))]
        check = score.omissions(a,winter,q)
        self.assertEqual(check['omit_exact'],gaps.count(0))
        self.assertEqual(check['omit_max_gap'],max(gaps))
        self.assertEqual(check['omit_min_gap'],min(gaps))

    def test_fixed_schedule_resolution(self):
        # Post-score diagnostic using only availability at the 17 eligible sites.
        with (trial.OUT/'scores.csv').open() as handle:
            table = list(csv.DictReader(handle))
        matching = []
        for offset in model.DAYS:
            if all(model.nearest(model.calendar(int(r['year']),offset),
                                 [r[s] for s in trial.DATES if r[s]])==r['may12'] for r in table):
                matching.append(model.calendar(2024,offset)[4:])
        self.assertEqual(matching,[f'05{d}' for d in range(10,16)])

    def test_held_out_sites(self):
        roster = trial.roster()['sites']
        us,qc = fields.previous()
        others = fields.qc_grids()
        self.assertEqual(len(roster),18)
        for s in roster.values():
            pt = (s['lon'],s['lat'])
            self.assertGreaterEqual(fields.wf.distance(pt,us),45)
            self.assertGreaterEqual(fields.wf.distance(pt,qc),22)
            self.assertTrue(all(fields.clear_of(pt,s['crs'],s['bounds'],t) for t in others))
            others.append(s)
            qc.append(pt)

    def test_replay(self):
        import xml.etree.ElementTree as ET
        import plot_wheat_timing as plot
        groups,table,summary = score.compute()
        self.assertEqual(len(groups),18)
        self.assertEqual(len(table),17)
        self.assertEqual(summary['complete']['n'],9)
        self.assertEqual([summary[k]['exact'] for k in score.POLICIES],[9,8,12])
        self.assertFalse(summary['switch'])
        self.assertEqual(summary,json.loads((trial.OUT/'summary.json').read_text()))
        self.assertEqual(sum(f['start_winter']+f['start_spring'] for f in groups),1166)
        self.assertTrue(all(f['first']==f['fixed'] for f in groups))
        for name,values in [('fields',groups),('scores',table)]:
            with (trial.OUT/(name+'.csv')).open() as handle:
                self.assertEqual(list(csv.DictReader(handle)),
                                 [{k:'' if v is None else str(v) for k,v in r.items()} for r in values])
        svg = plot.render(groups,table)
        self.assertEqual(svg,(trial.OUT/'dates.svg').read_text())
        xml = ET.fromstring(svg)
        self.assertEqual(len(xml.findall(".//*[@class='gap']")),len(table))
        self.assertEqual(len(xml.findall(".//*[@class='image']")),sum(r['n_dates'] for r in groups))

    def test_tamper(self):
        real = trial.w.sha
        for file in ('scenes.json','choices.csv','predictions.csv','answers.json'):
            with self.subTest(file=file):
                with patch.object(trial.w,'sha',side_effect=lambda p:'x' if p.name==file else real(p)):
                    with self.assertRaises(ValueError):
                        score.compute()

    def test_locked_forecasts(self):
        f = model.forecast()
        self.assertEqual(f['heat_units']['parameter'],230)
        self.assertEqual(f['calendar_offset']['parameter'],18)
        self.assertEqual(sorted(r['heat'][4:] for r in f['targets'].values())[8],'0512')
        self.assertEqual(f,json.loads((trial.OUT/'forecast.json').read_text()))
        with patch.object(trial,'forecast',return_value={}):
            with self.assertRaisesRegex(ValueError,'Target dates'):
                trial.roster()
