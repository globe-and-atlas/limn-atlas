"""Acquire and seal masked early-penalty and single-date wheat forecasts."""
from __future__ import annotations

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

import wheat_blind as w
from two_date_fields import DATA, OUT, previous
from wheat_fields import distance
from render_rival_comparisons import bsi, pos

PLAN = 'ea7fc4581e86e88e9636dd053ddc733e0e9c9629aef11e8855ef6ef1a043e4be'
ROSTER = 'cf74555d14b2d3fb557142777cc06c77ff824c7d1d2b43af15c99bc7071c43ae'
DATES = ('early','late')
SINGLES = tuple(s+'_'+k for s in DATES for k in ('ndvi','simple','savi','msavi2'))
NAMES = ('candidate','mean_ndvi',*SINGLES)


def roster():
    if w.sha(OUT/'protocol.md') != PLAN or w.sha(OUT/'sites.json') != ROSTER:
        raise ValueError('Study plan or roster changed')
    info = w.prior.read_json(OUT/'sites.json')
    us,qc = previous()
    chosen = []
    for spec in info['sites'].values():
        pt = spec['lon'],spec['lat']
        if (distance(pt,us)<45 or distance(pt,qc)<24 or (chosen and distance(pt,chosen)<24)):
            raise ValueError('Sites too close')
        chosen.append(pt)
    return info


def windows(spec):
    y = spec['year']
    return dict(early=(f'{y}-04-10',f'{y}-05-10'),late=(f'{y}-05-26',f'{y}-06-19'))


def fetch(task):
    return w.fetch(task, plan=PLAN, windows=windows(task[1]))


def acquire(cache,workers):
    w.transfer.configure_remote()
    cache.mkdir(parents=True,exist_ok=True)
    jobs = [(k,s,t,cache) for k,s in roster()['sites'].items() for t in DATES]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        done = list(pool.map(fetch,jobs))
    if not all(done):
        raise RuntimeError(f'{done.count(False)} outstanding reads. Resume in the same cache.')


def pixel_scores(early: dict, late: dict) -> dict:
    """Combine at a pixel before taking any field median."""
    if early['B08'].shape != late['B08'].shape:
        raise ValueError('Pixel counts must agree')
    first, last = w.rivals.formulas(early), w.rivals.formulas(late)
    result = dict(candidate=last['ndvi']*(1-pos(bsi(early))),
                  mean_ndvi=(first['ndvi']+last['ndvi'])/2)
    for stage, scores in [('early', first),('late', last)]:
        for name in ('ndvi','simple','savi','msavi2'):
            result[stage+'_'+name] = scores[name]
    if any(v.dtype!=np.float32 or not np.isfinite(v).all() for v in result.values()):
        raise ValueError('Nonfinite or unexpected precision')
    return result


def predict(site, ids, field, samples):
    """Every method sees exactly the same pixels and fields, including early-only controls."""
    complete = set(samples) == set(DATES)
    good = np.full(len(field),complete,dtype=bool)
    for b in samples.values():
        good &= w.rivals.mask_for(b) & (b['SCL']!=6)
    total = np.bincount(field,minlength=len(ids))
    common = np.bincount(field[good],minlength=len(ids))
    eligible = (common>=5) & (2*common>=total)
    chosen = good & eligible[field]
    values = {}
    if chosen.any():
        values = pixel_scores(*[{k:samples[s][k][chosen] for k in w.transfer.BANDS} for s in DATES])
    group = field[chosen]
    rows = []
    for i,token in enumerate(ids):
        row = dict(site=site,parcel=token,interior=int(total[i]),common=int(common[i]),
                   eligible=bool(eligible[i]),**dict.fromkeys(NAMES))
        if eligible[i]:
            mask = group==i
            row.update({k:float(np.median(values[k][mask])) for k in NAMES})
        rows.append(row)
    return rows


def rebuild(inv):
    sites = roster()['sites']
    if (inv['plan']!=PLAN or inv['roster']!=ROSTER or list(inv['sites'])!=list(sites)):
        raise ValueError('Inventory mismatch')
    seen = set()
    rows = []
    for site,spec in sites.items():
        ids,pix,field = w.points(site,spec,data=DATA)
        if seen.intersection(ids):
            raise ValueError('Field appears at two sites')
        seen.update(ids)
        samples = w.load_samples(site,inv['sites'][site],len(pix),windows=windows(spec),data=DATA)
        rows.extend(predict(site,ids,field,samples))
    return rows


def freeze(cache):
    lock = OUT/'scenes.json'
    if lock.exists() or (DATA/'answers.json').exists():
        raise FileExistsError('Use replay for a sealed study')
    sites = {}
    for site,spec in roster()['sites'].items():
        _,pix,_ = w.points(site,spec,data=DATA)
        sites[site] = {s:w.pack_scene(cache,site,s,pix,plan=PLAN,windows=windows(spec),data=DATA)
                       for s in DATES}
    inv = dict(plan=PLAN,roster=ROSTER,sites=sites)
    rows = rebuild(inv)
    path = OUT/'predictions.csv'
    w.prior.csv_table(path,rows)
    w.prior.write_json(lock,dict(inv,predictions_sha256=w.sha(path)))
    print('Masked fields',len(rows),'eligible',sum(r['eligible'] for r in rows))


def replay():
    if w.sha(OUT/'scenes.json') != 'f319f5590396c2e7167c730e29a681d7992f03d3fe5ba58c5e03889071ebb214':
        raise ValueError('Sealed inventory changed')
    inv = w.prior.read_json(OUT/'scenes.json')
    path = OUT/'predictions.csv'
    if w.sha(path)!=inv['predictions_sha256']:
        raise ValueError('Forecasts changed')
    rows = rebuild(inv)
    with path.open() as handle:
        for actual,saved in zip(rows,csv.DictReader(handle),strict=True):
            if saved!={k:'' if v is None else str(v) for k,v in actual.items()}:
                raise ValueError('Forecasts do not match the scene data')
    return rows,inv


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['acquire','freeze','replay'])
    p.add_argument('--cache',type=Path)
    p.add_argument('--workers',type=int,default=7)
    args = p.parse_args()
    if args.action=='replay':
        print('Matched',len(replay()[0]),'field rows')
    elif not args.cache:
        p.error('--cache is required')
    elif args.action=='acquire':
        acquire(args.cache,args.workers)
    else:
        freeze(args.cache)


if __name__=='__main__':
    main()
