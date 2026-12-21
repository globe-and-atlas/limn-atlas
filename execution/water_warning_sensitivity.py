"""Post hoc control. Does the warning add value over unconditional removal?"""
import argparse
from pathlib import Path

import numpy as np

from score_water_warning import OUT, DATA, w, replay, measure, choice, METRICS


def sensitivity():
    rows,_ = replay()
    scenes = w.prior.read_json(OUT/'predictions.json')['scenes']
    saved, lost = [], []
    for r in rows:
        name = r['scene']
        valid,n,m,_ = choice.inspect(name,scenes[name],DATA)
        with np.load(DATA/(name+'.npz')) as z, np.load(DATA/(name[:3]+'.npz')) as g:
            water,land = w.ref.water_classes(g['grid'],valid,2)
            stats = measure(z['scl'] & (n|m),water[valid],land[valid])
        if r['warning'] and stats['passed']!=r['remove_passed']:
            raise ValueError(name)
        if stats['passed'] and not r['remove_passed']:
            saved.append(name)
        if not stats['passed'] and r['remove_passed']:
            lost.append(name)
        r.update({'always_'+k:v for k,v in stats.items()})
    sites = list(dict.fromkeys(r['site'] for r in rows))
    def matrix(method):
        return np.array([[np.mean([r[method+'_'+k] for r in rows if r['site']==site])
                          for k in METRICS] for site in sites])
    always = matrix('always')
    shift = always-matrix('remove')
    draws = np.random.default_rng(20261221).integers(len(sites),size=(20000,len(sites)))
    intervals = np.percentile(shift[draws].mean(axis=1),[2.5,97.5],axis=0).T
    return dict(passes=sum(r['always_passed'] for r in rows),saved_vs_warning=saved,
                lost_vs_warning=lost,means=dict(zip(METRICS,always.mean(axis=0).tolist())),
                change_vs_warning=dict(zip(METRICS,shift.mean(axis=0).tolist())),
                intervals=dict(zip(METRICS,intervals.tolist())))


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--folder',type=Path,default=OUT)
    w.prior.write_json(p.parse_args().folder/'sensitivity.json',sensitivity())
