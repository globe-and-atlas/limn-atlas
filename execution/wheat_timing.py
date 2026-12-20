"""Acquire representative passes and seal choices before any crop-code join."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path

import numpy as np

import wheat_blind as w
from wheat_timing_model import DATA, OUT, ROSTER, forecast, nearest

PLAN = '875ccf93d9f404bebc0d7fedb6a63c65cced8dd39f442eb99983c88426385dfd'
FORECAST = '4a5017ebd534f5faf4e359f00390469fa546cd973723570da590cd4d9389a6a5'
DATES = ('early','middle','late')


def roster():
    if w.sha(OUT/'protocol.md')!=PLAN or w.sha(OUT/'sites.json')!=ROSTER:
        raise ValueError('Study plan or roster changed')
    if w.sha(OUT/'forecast.json')!=FORECAST or w.prior.read_json(OUT/'forecast.json')!=forecast():
        raise ValueError('Target dates changed')
    return w.prior.read_json(OUT/'sites.json')


def windows(spec):
    y = spec['year']
    return dict(early=(f'{y}-04-10',f'{y}-05-05'),middle=(f'{y}-05-06',f'{y}-05-25'),
                late=(f'{y}-05-26',f'{y}-06-19'))


def fetch(task):
    return w.fetch(task,plan=PLAN,windows=windows(task[1]))


def acquire(cache,workers):
    w.transfer.configure_remote()
    cache.mkdir(parents=True,exist_ok=True)
    jobs = [(k,s,t,cache) for k,s in roster()['sites'].items() for t in DATES]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        done = list(pool.map(fetch,jobs))
    if not all(done):
        raise RuntimeError(f'{done.count(False)} outstanding reads. Resume in the same cache.')


NAMES = tuple(s+'_'+k for s in DATES for k in ('simple','ndvi'))
INVENTORY = '02cbbbf0312da85004d5cfa4696d5c28d1982c1dd2cf27d88869c825a9dcd846'


def choose(site, dates, targets):
    """Select solely by day, allowing for unavailable windows."""
    available = sorted(dates.values())
    mid = targets['heat'][:4]+'0512'
    row = dict(site=site,**{s:dates.get(s) for s in DATES},n_dates=len(available),
               target=targets['heat'],calendar=targets['fixed'],midpoint=mid,
               heat=None,first=None,fixed=None,may12=None)
    if available:
        row.update(heat=nearest(targets['heat'],available),first=available[0],
                   fixed=nearest(targets['fixed'],available),may12=nearest(mid,available))
        if row['first']!=row['fixed']:
            raise ValueError('Calendar and earliest must match in this design')
    return row


def predict(site,ids,field,samples):
    good = np.full(len(field),len(samples)>=2,dtype=bool)
    for b in samples.values():
        good &= w.rivals.mask_for(b) & (b['SCL']!=6)
    total = np.bincount(field,minlength=len(ids))
    common = np.bincount(field[good],minlength=len(ids))
    eligible = (common>=5) & (2*common>=total)
    chosen = good & eligible[field]
    values = {}
    if chosen.any():
        for stage,b in samples.items():
            scores = w.rivals.formulas({k:b[k][chosen] for k in w.transfer.BANDS})
            for name in ('simple','ndvi'):
                v = scores[name]
                if v.dtype!=np.float32 or not np.isfinite(v).all():
                    raise ValueError('Invalid pixel scores')
                values[stage+'_'+name] = v
    group = field[chosen]
    rows = []
    for i,token in enumerate(ids):
        row = dict(site=site,parcel=token,interior=int(total[i]),common=int(common[i]),
                   eligible=bool(eligible[i]),**dict.fromkeys(NAMES))
        if eligible[i]:
            mask = group==i
            row.update({k:float(np.median(v[mask])) for k,v in values.items()})
        rows.append(row)
    return rows


def rebuild(inv):
    sites = roster()['sites']
    targets = w.prior.read_json(OUT/'forecast.json')['targets']
    if (inv['plan']!=PLAN or inv['roster']!=ROSTER or inv['forecast']!=FORECAST
            or list(inv['sites'])!=list(sites)):
        raise ValueError('Inventory mismatch')
    seen = set()
    rows,choices = [],[]
    for site,spec in sites.items():
        ids,pix,field = w.points(site,spec,data=DATA)
        if seen.intersection(ids):
            raise ValueError('Field appears at two sites')
        seen.update(ids)
        m = inv['sites'][site]
        samples = w.load_samples(site,m,len(pix),windows=windows(spec),data=DATA)
        dates = {s:w.ref.pass_of(m[s]['ids'][0])[1] for s in samples}
        choices.append(choose(site,dates,targets[site]))
        rows.extend(predict(site,ids,field,samples))
    return rows,choices


def freeze(cache):
    lock = OUT/'scenes.json'
    if lock.exists() or (DATA/'answers.json').exists():
        raise FileExistsError('Use replay for a sealed study')
    sites = {}
    for site,spec in roster()['sites'].items():
        _,pix,_ = w.points(site,spec,data=DATA)
        sites[site] = {s:w.pack_scene(cache,site,s,pix,plan=PLAN,windows=windows(spec),data=DATA)
                       for s in DATES}
    inv = dict(plan=PLAN,roster=ROSTER,forecast=FORECAST,sites=sites)
    rows,choices = rebuild(inv)
    for name,table in [('predictions',rows),('choices',choices)]:
        path = OUT/(name+'.csv')
        w.prior.csv_table(path,table)
        inv[name+'_sha256'] = w.sha(path)
    w.prior.write_json(lock,inv)
    print('Masked fields',len(rows),'eligible',sum(r['eligible'] for r in rows))


def replay():
    if w.sha(OUT/'scenes.json') != INVENTORY:
        raise ValueError('Sealed inventory changed')
    inv = w.prior.read_json(OUT/'scenes.json')
    rows,choices = rebuild(inv)
    for name,table in [('predictions',rows),('choices',choices)]:
        path = OUT/(name+'.csv')
        if w.sha(path)!=inv[name+'_sha256']:
            raise ValueError('Sealed table changed')
        with path.open() as handle:
            for actual,saved in zip(table,csv.DictReader(handle),strict=True):
                if saved!={k:'' if v is None else str(v) for k,v in actual.items()}:
                    raise ValueError('Rebuild differs for '+name)
    return rows,choices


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
