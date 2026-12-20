"""Q06 matched-field, paired-window and repeatability checks."""
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'execution'))
import q06_fields as fields
import q06_predict as q
import q06_score as score
import q06_april as april
import wheat_blind as w


def sample(swir):
    b = {k:np.full(20,.1,dtype='float32') for k in w.ref.ASSETS}
    b['B08'] = np.linspace(.2,.4,20,dtype='float32')
    b['B11'][:] = swir
    b['SCL'][:] = 5
    return b


def fake(y, stage, gain, status='complete'):
    d = dict(year=str(y),stage=stage,status=status,simple=.8+gain,ndvi=.8,
             spring_veg=.3,spring_penalty=.1,fixed_early=.8,fixed_middle=.8,
             beats_three=score.outcome(gain)=='win')
    d.update({'vs_'+k:gain for k in w.REFS})
    return d


class Q06Test(unittest.TestCase):
    def test_field_screen_uses_first_qualifying_pass(self):
        passes = [dict(coverage=x) for x in (.98,.99,1.)]
        masks = np.array([[4,5,5,5,4],[6,4,4,5,4],[5,5,5,5,5]])
        i, fractions = april.select(passes,masks)
        self.assertEqual(fractions,[1.,.8,1.])
        self.assertEqual(i,1)
        self.assertIsNone(april.select(passes[:1],masks[:1])[0])

    def test_historical_frame_control(self):
        inv = w.prior.read_json(w.OUT/'scenes.json')['sites']['Q06']
        ids,pix,field = w.points('Q06',fields.BASE)
        b = w.load_samples('Q06',inv,len(pix))
        dates = {k:w.ref.pass_of(data['ids'][0])[1] for k,data in inv.items()}
        rows = q.predict(2021,ids,field,['']*len(ids),b,dates)
        q.control(rows)
        self.assertEqual(len(rows),153)
        rows[0]['eligible'] = False
        with self.assertRaisesRegex(ValueError,'2021 predictions'):
            q.control(rows)

    def test_one_group_retained(self):
        missing = score.measures([{},{}],np.array([True,True]))
        self.assertIsNone(missing['simple'])
        self.assertIsNone(missing['beats_three'])

    def test_study_artifacts(self):
        import csv,json
        import xml.etree.ElementTree as ET
        import plot_q06
        retention,table,soils,pairs,extra,summary = score.compute()
        folder = fields.OUT
        self.assertEqual([r['year'] for r in retention], list(map(str,fields.YEARS)))
        self.assertEqual(len(table),24)
        self.assertEqual(sum(bool(r['date']) for r in table),19)
        self.assertEqual(len(extra),5)
        self.assertEqual(summary,json.loads((folder/'summary.json').read_text()))
        for label,group in [('retention',retention),('series',soils),('scores',table),('pairs',pairs),
                            ('april-coverage',extra)]:
            with (folder/(label+'.csv')).open() as stream:
                stored = list(csv.DictReader(stream))
            self.assertEqual(stored,[{k:'' if v is None else str(v) for k,v in r.items()} for r in group])
        for r in table:
            if r['simple'] is None:
                continue
            groups = [g for g in soils if g['year']==r['year'] and g['stage']==r['stage']
                      and g['group'] in ('same','different','unknown')]
            self.assertEqual(sum(g['pairs'] for g in groups),r['winter']*r['spring'])
            self.assertAlmostEqual(sum(g['pairs']*(g['gain'] or 0) for g in groups)/(r['winter']*r['spring']),
                                   r['vs_ndvi'])
        svg = plot_q06.render(retention,table)
        self.assertEqual(svg,(folder/'timeline.svg').read_text())
        self.assertEqual(len(ET.fromstring(svg).findall(".//*[@class='gain']")),
                         sum(r['simple'] is not None for r in table))

    def test_inputs_locked(self):
        from unittest.mock import patch
        real = w.sha
        with patch.object(w,'sha',side_effect=lambda p:'x' if p.name=='2019-key.json' else real(p)):
            with self.assertRaisesRegex(ValueError,'Crop key'):
                score.compute()

    def test_win_footprints(self):
        import csv
        from q06_wins import diagnose
        headroom, overlap = diagnose()
        for name,rows in [('headroom',headroom), ('overlap',overlap)]:
            with (fields.OUT/(name+'.csv')).open() as stream:
                self.assertEqual(list(csv.DictReader(stream)),[{k:str(v) for k,v in r.items()} for r in rows])
        self.assertEqual(len(headroom),12)
        self.assertEqual(len(overlap),6)
        for row in overlap:
            self.assertLessEqual(row['involved_overlap'],row['interior_overlap'])
        for row in headroom:
            if row['room_pairs']==0:
                self.assertEqual(row['improved'],0)


    def test_source_and_window(self):
        self.assertTrue(fields.source(2022).endswith('BDPPAD_v03_2022.zip'))
        self.assertTrue(fields.source(2021).endswith('BDPPAD_V03_2021.zip'))
        self.assertEqual(q.window(2026,'late'),['2026-05-26','2026-06-19'])
        with self.assertRaisesRegex(ValueError,'window'):
            q.validate(2026,'early',{'window':['2026-04-01','2026-04-30']})

    def test_thresholds_and_date_intersection(self):
        samples = {'early':sample(.55),'middle':sample(.05),'late':sample(.14)}
        samples['early']['SCL'][:4] = 6
        samples['middle']['SCL'][4] = 8
        samples['late']['B02'][10:16] = 0
        samples['late']['SCL'][5:9] = 4
        dates = {s:str(i) for i,s in enumerate(samples)}
        rows = q.predict(2019,['a','b'],np.repeat([0,1],10),['A','B'],samples,dates)
        early,middle,late = rows[::2]
        for a,b in zip(rows[::2],rows[1::2]):
            self.assertEqual((a['common'],b['common']),(5,4))
            self.assertTrue(a['eligible'])
            self.assertFalse(b['eligible'])
            self.assertIsNone(b['fixed_early'])
        self.assertEqual(late['vegetation'],.8)
        self.assertEqual(early['simple'],late['fixed_early'])
        self.assertLess(late['fixed_early'],late['ndvi'])
        self.assertEqual(late['fixed_middle'],late['ndvi'])
        self.assertEqual(early['series'],'A')
        self.assertIsNone(early['fixed_middle'])
        self.assertEqual(middle['fixed_middle'],middle['simple'])

    def test_no_april_substitution(self):
        samples = {'middle':sample(.52),'late':sample(.08)}
        a,b = q.predict(2020,['a'],np.zeros(20,dtype=int),[''],samples,dict(middle='05',late='06'))
        self.assertIsNone(b['fixed_early'])
        self.assertEqual(a['simple'],b['fixed_middle'])
        self.assertIsNone(a['fixed_early'])

    def test_series_membership_and_ties(self):
        rows = [dict(series=s,ndvi=n,simple=v)
                for s,n,v in [('A',.5,.7),('B',.4,.4),('A',.5,.5),('',.45,.45)]]
        groups = {r['group']:r for r in score.soil_rows(rows,np.array([True,True,False,False]),
                  dict(year='demo',stage='late',status='test',vs_ndvi=.125))}
        self.assertEqual([groups[k]['pairs'] for k in ('same','different','unknown')],[1,1,2])
        self.assertEqual(groups['same_A']['gain'],.5)
        self.assertTrue(groups['same']['sparse'])
        self.assertEqual(groups['spring_A']['pairs'],2)

    def test_control_and_partial_exclusions(self):
        table = [fake(y,s,.02) for y in range(2022,2025) for s in score.STAGES]
        extras = [fake(2021,'early',-.03,'control'),fake(2025,'middle',-.01,'partial'),
                  fake(2026,'late',.2,'sparse')]
        result = score.summarize(table+extras,score.paired(table+extras))
        self.assertEqual(result['recurring'],list(score.STAGES))
        self.assertEqual(result['primary']['n'],9)
        self.assertEqual(result['supplementary']['n'],10)
        self.assertIsNone(score.summarize(table[:6],[])['recurring'])
        self.assertIsNone(score.summarize(extras,[])['primary']['ndvi']['mean'])
        self.assertFalse(result['timing'])
        with self.assertRaises(ValueError):
            score.summarize(table[:-1],[])

    def test_annual_effect_and_recurrence(self):
        rows = [fake(y,s,.02 if y != 2019 else -.01) for y in [2019,2020,2022] for s in score.STAGES]
        result = score.summarize(rows,score.paired(rows))
        self.assertEqual(len(result['recurring']),3)
        self.assertAlmostEqual(result['leave_one_out']['ndvi'][0],.005)
        self.assertAlmostEqual(result['leave_one_out']['ndvi'][1],.02)
        rows[0] = fake(2019,'early',-.06)
        self.assertNotIn('early',score.summarize(rows,[])['recurring'])

    def test_paired_mechanism(self):
        a = fake(2020,'middle',.04,'partial')
        b = fake(2020,'late',.01,'partial')
        b.update(spring_veg=.6, spring_penalty=.02, fixed_middle=.83)
        pair, = score.paired([a,b])
        self.assertAlmostEqual(pair['first_minus_second'],.03)
        self.assertAlmostEqual(pair['fixed_gain'],.03)
        self.assertAlmostEqual(pair['changing_penalty'],-.02)
        self.assertAlmostEqual(pair['vegetation_change'],.3)
        self.assertAlmostEqual(pair['penalty_change'],-.08)
        self.assertEqual(score.summarize([a,b],[pair])['pairs']['middle_late']['both'],1)
