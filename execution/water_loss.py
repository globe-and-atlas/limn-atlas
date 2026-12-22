"""Seal image-only predictions of harm from removing disputed SCL water."""
import argparse
import json
from functools import partial
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt

import water_date as prior
from water_date import guide, seasons, w, HALVES, remote, gap
from water_choice import plan as hash_plan
from water_warning import forecast

OUT = guide.DOCS/'water-loss'
DATA = guide.ROOT/'evidence/water-loss'
SITES = [
    ('Port Davey',-43.34,145.97),
    ('Macquarie Harbour',-42.25,145.32),
    ('Lake Gordon',-42.76,146.04),
    ('Lake Pedder',-43.00,146.18),
    ('Great Lake',-41.95,146.69),
    ('Lake St Clair',-42.08,146.18),
    ('Tamar estuary',-41.16,146.89),
    ('Georges Bay',-41.31,148.29),
    ('Great Oyster Bay',-42.14,148.25),
    ('Norfolk Bay',-42.96,147.81),
    ('Huon estuary',-43.21,147.01),
    ('D’Entrecasteaux Channel',-43.30,147.18),
    ('Corner Inlet',-38.78,146.34),
    ('Mallacoota Inlet',-37.53,149.76),
    ('Corio Bay',-38.11,144.40),
    ('Port Phillip',-38.04,145.10),
    ('Lake Purrumbete',-38.28,143.23),
    ('Lake Dartmouth',-36.58,147.53),
    ('Lake Eucumbene',-36.11,148.65),
    ('Lake Burrinjuck',-35.00,148.63),
    ('Twofold Bay',-37.085,149.92),
    ('Batemans Bay',-35.73,150.22),
    ('Jervis Bay',-35.02,150.75),
    ('Lake Conjola',-35.26,150.47),
    ('Tuggerah Lake',-33.32,151.49),
    ('Port Stephens',-32.71,152.08),
    ('Lake Glenbawn',-32.08,151.0),
    ('Boston Bay',-34.72,135.90),
    ('King George Sound',-35.01,118.09),
    ('Esperance Bay',-33.88,121.92),
]
ROSTER = seasons.roster(SITES)
RULES = ('dark','anywhere','deep','floor')


def plan(out=OUT):
    return hash_plan(out,ROSTER)


def risks(valid,scl,g,n,m):
    wet = np.zeros_like(valid)
    wet[valid] = scl
    removed = scl & (g<=n) & (g<=m)
    # Within-frame distance. All-water frames have no known nonwater neighbor.
    inside = distance_transform_edt(wet)[valid]>2 if not wet.all() else scl
    deep = removed & inside
    counts = dict(dark=int((deep & (g<=50) & (m<=100)).sum()),anywhere=int(removed.sum()),
                  deep=int(deep.sum()),floor=int((removed & (g==1)).sum()))
    water = int(scl.sum())
    return dict(water=water,counts=counts,flags={k:100*v>=max(water,1) for k,v in counts.items()},
                old_warning=forecast(valid,g>n,g>m,scl)['warning'])


def predict(name,item,data=DATA):
    path = data/(name+'.npz')
    if w.sha(path)!=item['digest']:
        raise ValueError(name)
    with np.load(path) as z:
        return risks(z['valid'],z['scl'],z['B03'],z['B08'],z['B11'])


def freeze(root,out=OUT,data=DATA):
    path = out/'predictions.json'
    if path.exists():
        raise FileExistsError(path)
    data.mkdir(parents=True,exist_ok=True)
    inv = dict(plan=plan(out),sites=ROSTER,scenes={})
    for k in ROSTER:
        for q in HALVES:
            name = k+'-'+q
            src = root/(name+'.npz')
            with np.load(src) as z:
                it = json.loads(str(z['meta']))
                if it['key']!=name or it['plan']!=plan(out):
                    raise ValueError(name)
                inv['scenes'][name] = it
                it['source'] = w.sha(src)
                if not it['found']:
                    continue
                v = np.isin(z['SCL'],w.ref.KEEP_SCL)
                for a in w.ref.ASSETS:
                    v &= z[a]>0
                dest = data/src.name
                np.savez_compressed(dest,valid=v,scl=z['SCL'][v]==6,
                                    **{a:w.prior.pack(z[a][v]) for a in ('B03','B08','B11')})
                it['digest'] = w.sha(dest)
                it['prediction'] = predict(name,it,data)
    w.prior.write_json(path,inv)


def verify(out=OUT,data=DATA,year=2024):
    inv = w.prior.read_json(out/'predictions.json')
    expected = {k+'-'+q for k in ROSTER for q in HALVES}
    if inv['plan']!=plan(out) or inv['sites']!=ROSTER or set(inv['scenes'])!=expected:
        raise ValueError('Study drift')
    for name,item in inv['scenes'].items():
        trials = item['trials']
        ranks = [prior.rank((t['s'],t['l'])) for t in trials]
        months = range(4,7) if name.endswith('H1') else range(7,10)
        if any(int(t['s']['time'][:4])!=year or int(t['s']['time'][5:7]) not in months or gap(t['s'],t['l'])>3600 for t in trials):
            raise ValueError(name)
        hits = [i for i,t in enumerate(trials) if t['cover']>=.99 and t['kept']>=.80]
        if ranks!=sorted(ranks) or hits!=([len(trials)-1] if item['found'] else []):
            raise ValueError(name)
        if item['found'] and predict(name,item,data)!=item['prediction']:
            raise ValueError(name)
        if not item['found'] and len(trials)!=item['candidates']:
            raise ValueError(name)
    return inv


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cache',type=Path,required=True)
    args=p.parse_args()
    remote(args.cache,partial(prior.search,sites=SITES,months=(4,9),lock=plan()),ROSTER)
    freeze(args.cache)
    verify()
