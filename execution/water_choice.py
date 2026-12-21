"""Freeze water predictions from imagery alone, then acquire reference grids separately."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path

import numpy as np

import water_seasons as seasons
from water_seasons import WINDOWS, guide, w

OUT = guide.DOCS/'water-choice'
DATA = guide.ROOT/'evidence/water-choice'
SITES = [
    ('Lake Erie, USA',41.51,-82.72),
    ('Salton Sea, USA',33.5,-115.91),
    ('Lake Winnipeg, Canada',50.63,-96.97),
    ('Lake Managua, Nicaragua',12.18,-86.27),
    ('Lake Maracaibo, Venezuela',10.64,-71.59),
    ('Laguna de Bay, Philippines',14.43,121.09),
    ('Lake Tai, China',31.42,120.2),
    ('Dal Lake, India',34.11,74.87),
    ('Lake Balkhash, Kazakhstan',46.81,74.98),
    ('Lake Burullus, Egypt',31.49,30.85),
    ('Lake Naivasha, Kenya',-.76,36.37),
    ('Lake Malawi, Malawi',-14.07,34.91),
    ('Lake Balaton, Hungary',46.91,18.04),
    ('Lake IJssel, Netherlands',52.73,5.31),
    ('Lake Alexandrina, Australia',-35.36,139.09),
    ('Lake Rotorua, New Zealand',-38.1,176.26),
]
ROSTER = seasons.roster(SITES)
N, M = 'NDWI', 'MNDWI'


def plan(out=OUT, roster=ROSTER):
    return hashlib.sha256((out/'protocol.md').read_bytes() +
                          json.dumps([roster,WINDOWS]).encode()).hexdigest()


def predict(n, m, scl):
    """Arguments are Boolean arrays on the optical validity mask only."""
    union, different = int((n|m).sum()), int((n^m).sum())
    flag = union > 0 and 10*different >= union
    nd, md = int((n^scl).sum()), int((m^scl).sum())
    def favor(a,b):
        return N if a>b else M if b>a else None
    return dict(valid=n.size, ndwi=int(n.sum()), mndwi=int(m.sum()), scl=int(scl.sum()),
                union=union, different=different, flag=flag, ndwi_errors=nd, mndwi_errors=md,
                closer=favor(md,nd), larger=favor(n.sum(),m.sum()))


def fetch(cache, labels=False, *, out=OUT, data=DATA, roster=ROSTER):
    cache.mkdir(exist_ok=True,parents=True)
    w.transfer.configure_remote()
    lock = plan(out,roster)
    with ThreadPoolExecutor(4 if labels else 10) as pool:
        if labels:
            verify(out,data,roster)
            jobs = [pool.submit(seasons.reference,(k,s,cache,lock)) for k,s in roster.items()]
        else:
            jobs = [pool.submit(w.fetch,(k,s,q,cache),plan=lock,windows=WINDOWS)
                    for q in WINDOWS for k,s in roster.items()]
        if not all([j.result() for j in jobs]):
            raise RuntimeError('Resume in same cache')


def freeze(cache, *, out=OUT, data=DATA, roster=ROSTER):
    if (out/'predictions.json').exists():
        raise FileExistsError('Predictions sealed')
    data.mkdir(exist_ok=True,parents=True)
    inv = dict(plan=plan(out,roster),sites=roster,scenes={})
    for k in roster:
        for q,window in WINDOWS.items():
            name = k+'-'+q
            path = cache/(name+'.npz')
            with np.load(path) as z:
                if str(z['key'])!=name or str(z['plan'])!=inv['plan']:
                    raise ValueError(name)
                item = dict(window=list(window),passes=json.loads(str(z['passes'])),source=w.sha(path))
                inv['scenes'][name] = item
                if 'reason' in z:
                    item['reason'] = str(z['reason'])
                    w.rivals.check_passes(name,item)
                    continue
                item['ids'] = z['ids'].tolist()
                w.rivals.check_passes(name,item)
                scl = z['SCL']
                valid = np.isin(scl,w.ref.KEEP_SCL)
                for a in w.ref.ASSETS:
                    valid &= z[a]>0
                dest = data/(name+'.npz')
                np.savez_compressed(dest,valid=valid,scl=scl[valid]==6,
                                    **{a:w.prior.pack(z[a][valid]) for a in ('B03','B08','B11')})
                item['digest'] = w.sha(dest)
                item['prediction'] = inspect(name,item,data)[-1]
    w.prior.write_json(out/'predictions.json',inv)


def inspect(name,item,data=DATA):
    path = data/(name+'.npz')
    if w.sha(path)!=item['digest']:
        raise ValueError(name)
    with np.load(path) as z:
        valid = z['valid']
        g = z['B03']
        n,m = g>z['B08'],g>z['B11']
        return valid,n,m,predict(n,m,z['scl'])


def verify(out=OUT,data=DATA,roster=ROSTER):
    inv = w.prior.read_json(out/'predictions.json')
    if inv['plan']!=plan(out,roster) or inv['sites']!=roster or set(inv['scenes'])!={k+'-'+q for k in roster for q in WINDOWS}:
        raise ValueError('Changed plan')
    for name,item in inv['scenes'].items():
        if item['window']!=list(WINDOWS[name.split('-')[1]]):
            raise ValueError(name)
        w.rivals.check_passes(name,item)
        if 'reason' not in item and inspect(name,item,data)[-1]!=item['prediction']:
            raise ValueError(name)
    return inv


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['imagery','labels'])
    p.add_argument('--cache',type=Path,required=True)
    args=p.parse_args()
    fetch(args.cache,args.stage=='labels')
    if args.stage=='imagery':
        freeze(args.cache)
