"""Guard date matching, class flags and removal accounting."""
from pathlib import Path
import sys
import unittest
import json

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'execution'))
from water_date import gap, matches, OUT
from score_water_date import masks,classes


class MatchedWater(unittest.TestCase):
    def test_utc_rollover_and_cloud_priority(self):
        s=dict(time='2024-03-01T00:05:00Z',cloud=5,id='s')
        a=dict(time='2024-02-29T23:05:00Z',cloud=1,id='a')
        b=dict(time='2024-03-01T00:00:00Z',cloud=7,id='b')
        c=dict(time='2024-02-29T23:04:59Z',cloud=0,id='c')
        self.assertEqual(gap(s,a),3600)
        self.assertEqual(matches([s],[c,b,a],'H1'),[(s,a),(s,b)])
        self.assertEqual(matches([s],[a],'H2'),[])

    def test_dea_flags_and_edges(self):
        grid=np.array([[128,128,128,0,0,0,1,192,64]],dtype='uint8')
        valid=np.ones_like(grid,dtype=bool)
        areas=classes(grid,valid)
        self.assertEqual([a.sum() for a in areas['full']],[3,3])
        self.assertEqual([a.sum() for a in areas['interior']],[1,1])
        valid[0,0]=False
        self.assertEqual(0,classes(grid,valid)['interior'][0].sum())

    def test_no_water_added(self):
        scl=np.array([True,True,True,False])
        n=np.array([True,False,False,True])
        m=np.array([False,True,False,True])
        for warning in [True,False]:
            result=masks(scl,n,m,warning)
            np.testing.assert_array_equal(result['always'],[True,True,False,False])
            np.testing.assert_array_equal(result['conditional'],result['always'] if warning else scl)

    def test_sealed_totals(self):
        r=json.loads((OUT/'summary.json').read_text())
        self.assertEqual(r['scenes']+len(r['excluded']),48)
        self.assertLessEqual(r['gap_minutes'][2],60)
        for region in ['full','interior']:
            methods=r[region]['methods']
            for m in ['conditional','always']:
                t=r[region]['contrasts'][m+'_vs_scl']
                self.assertEqual(len(t['saved'])-len(t['lost']),methods[m]['passes']-methods['scl']['passes'])
                for k in ['wet_removed','dry_removed']:
                    self.assertLessEqual(methods['conditional'][k],methods['always'][k])
