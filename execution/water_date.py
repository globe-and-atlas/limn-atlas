"""Pair Sentinel images with same-day Landsat metadata before reading water labels."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime,timedelta
import hashlib
import json
from pathlib import Path
import time
from urllib.request import urlopen

import numpy as np
from water_warning import forecast, guide, seasons, w
from water_choice import inspect

OUT = guide.DOCS/'water-date'
DATA = guide.ROOT/'evidence/water-date'
SITES = [
    ('Shark Bay',-25.93,113.54),
    ('Swan estuary',-32.008,115.82),
    ('Princess Royal Harbour',-35.046,117.87),
    ('Coffin Bay',-34.61,135.47),
    ('Port Adelaide',-34.79,138.51),
    ('Western Port',-38.34,145.25),
    ('Gippsland Lakes',-37.91,147.72),
    ('Derwent estuary',-42.89,147.35),
    ('St Georges Basin',-35.11,150.60),
    ('Wallis Lake',-32.22,152.48),
    ('Moreton Bay',-27.43,153.20),
    ('Darwin Harbour',-12.48,130.84),
    ('Lake Argyle',-16.16,128.74),
    ('Lake Kununurra',-15.80,128.74),
    ('Lake Dumbleyung',-33.32,117.67),
    ('Lake Bonney',-34.22,140.43),
    ('Lake Victoria',-34.06,141.27),
    ('Lake Hume',-36.10,147.06),
    ('Lake Eildon',-37.18,145.96),
    ('Lake Jindabyne',-36.39,148.63),
    ('Lake Burragorang',-33.98,150.40),
    ('Lake Keepit',-30.89,150.53),
    ('Lake Wivenhoe',-27.31,152.60),
    ('Lake Tinaroo',-17.17,145.57),
]
ROSTER = seasons.roster(SITES)
DEA = 'https://explorer.dea.ga.gov.au/stac/search'
PREFIX = 's3://dea-public-data/derivative/ga_ls_wo_3/'
HALVES = ('H1','H2')


def plan():
    return hashlib.sha256((OUT/'protocol.md').read_bytes()+json.dumps(ROSTER).encode()).hexdigest()


def catalog(box, year=2024):
    url = DEA+'?collections=ga_ls_wo_3&bbox='+','.join(map(str,box))+f'&datetime={year-1}-12-31/{year+1}-01-02&limit=100'
    seen = set()
    records = {}
    while url:
        if url in seen or not url.startswith(DEA+'?'):
            raise ValueError('Invalid catalog pagination')
        seen.add(url)
        with urlopen(url,timeout=60) as response:
            page = json.load(response)
        for item in page['features']:
            p = item['properties']
            if p['platform'] not in ('landsat-8','landsat-9') or not p['title'].endswith('_final'):
                continue
            href = item['assets']['water']['href']
            if not href.startswith(PREFIX) or not href.endswith('_water.tif') or '..' in href:
                raise ValueError('Unexpected DEA path')
            records[item['id']] = dict(id=item['id'],time=p['datetime'],platform=p['platform'],
                title=p['title'],cloud=p.get('fmask:cloud'),href=href)
        url = next((a['href'] for a in page['links'] if a['rel']=='next'),None)
    if not records:
        raise ValueError('No Landsat metadata')
    return list(records.values())


def gap(a,b):
    x,y = (datetime.fromisoformat(r['time']) for r in (a,b))
    # At Australian daytime satellite overpasses UTC+8 and UTC+11 must agree.
    for hours in (8,11):
        offset = timedelta(hours=hours)
        if (x+offset).date()!=(y+offset).date():
            return float('inf')
    return abs((x-y).total_seconds())


def rank(pair):
    s,l = pair
    a,b = [float(i['cloud']) if i['cloud'] is not None else 100. for i in pair]
    return max(a,b),a+b,gap(s,l),datetime.fromisoformat(s['time']),s['id'],l['id']


def matches(sent,landsat,half):
    return sorted(((s,l) for s in sent for l in landsat
                   if (int(s['time'][5:7])<=6)==(half=='H1') and gap(s,l)<=3600),key=rank)


def search(k,spec,root,*,sites=SITES,months=(1,12),lock=None,year=2024):
    from pystac_client import Client
    from cctti_ranges import open_band
    if all((root/f'{k}-{q}.npz').exists() for q in HALVES):
        return
    _,lat,lon = sites[int(k[1:])-1]
    box = [round(x,5) for x in (lon-.001,lat-.001,lon+.001,lat+.001)]
    landsat = catalog(box,year)
    items = {i.id:i for i in Client.open(w.ref.STAC).search(collections=['sentinel-2-l2a'],
             bbox=box,datetime=f'{year}-01-01T00:00:00Z/{year}-12-31T23:59:59Z').items()}
    if not items:
        raise ValueError('No Sentinel metadata')
    sent = [dict(id=i.id,time=i.properties['datetime'],cloud=i.properties.get('eo:cloud_cover'))
            for i in items.values() if months[0]<=int(i.properties["datetime"][5:7])<=months[1]]
    for q in HALVES:
        key = k+'-'+q
        dest = root/(key+'.npz')
        if dest.exists():
            continue
        trials = []
        candidates = matches(sent,landsat,q)
        arrays = {}
        for s,l in candidates:
            tile = items[s['id']]
            scl = w.ref.warp(tile.assets['scl'].href,spec['crs'],spec['bounds'],True,opener=open_band)
            keep = float(np.isin(scl,w.ref.KEEP_SCL).mean())
            cover = float((scl>0).mean())
            trials.append(dict(s=s,l=l,kept=keep,cover=cover))
            if cover>=.99 and keep>=.80:
                arrays,used = w.ref.read_scene([tile],spec['crs'],spec['bounds'],opener=open_band)
                if used!=[tile.id]:
                    raise ValueError('Band mismatch')
                break
        meta = dict(plan=lock or plan(),key=key,trials=trials,candidates=len(candidates),found=bool(arrays))
        temp = root/(key+'.part.npz')
        np.savez_compressed(temp,meta=json.dumps(meta),**arrays)
        temp.replace(dest)
        print(key,len(candidates),len(trials),bool(arrays),flush=True)


def remote(root,fn,roster=ROSTER):
    root.mkdir(parents=True,exist_ok=True)
    w.transfer.configure_remote()
    def job(jobinfo):
        key,spec = jobinfo
        for i in range(4):
            try:
                fn(key,spec,root)
                return True
            except Exception as e:
                print(key,type(e).__name__,str(e).split('?')[0][:130],flush=True)
                time.sleep(2*(i+1))
        return False
    with ThreadPoolExecutor(8) as pool:
        if not all(list(pool.map(job,roster.items()))):
            raise RuntimeError('Resume with the same archive')


def predict(name,item):
    valid,n,m,_ = inspect(name,item,DATA)
    with np.load(DATA/(name+'.npz')) as z:
        return forecast(valid,n,m,z['scl'])


def freeze(root):
    path = OUT/'predictions.json'
    if path.exists():
        raise FileExistsError(path)
    DATA.mkdir(parents=True,exist_ok=True)
    inv = dict(plan=plan(),sites=ROSTER,scenes={})
    for k in ROSTER:
        for q in HALVES:
            name = k+'-'+q
            src = root/(name+'.npz')
            with np.load(src) as z:
                it = json.loads(str(z['meta']))
                if it['key']!=name or it['plan']!=plan():
                    raise ValueError(name)
                inv['scenes'][name] = it
                it['source'] = w.sha(src)
                if not it['found']:
                    continue
                v = np.isin(z['SCL'],w.ref.KEEP_SCL)
                for a in w.ref.ASSETS:
                    v &= z[a]>0
                dest = DATA/src.name
                np.savez_compressed(dest,valid=v,scl=z['SCL'][v]==6,
                                    **{a:w.prior.pack(z[a][v]) for a in ('B03','B08','B11')})
                it['digest'] = w.sha(dest)
                it['prediction'] = predict(name,it)
    w.prior.write_json(path,inv)


def verify():
    inv = w.prior.read_json(OUT/'predictions.json')
    expected = {k+'-'+q for k in ROSTER for q in HALVES}
    if inv['plan']!=plan() or inv['sites']!=ROSTER or set(inv['scenes'])!=expected:
        raise ValueError('Changed trial')
    for name,it in inv['scenes'].items():
        trials = it['trials']
        ranks = [rank((t['s'],t['l'])) for t in trials]
        passed = [i for i,t in enumerate(trials) if t['cover']>=.99 and t['kept']>=.8]
        if it['key']!=name or it['plan']!=plan() or ranks!=sorted(ranks) or any(r[2]>3600 for r in ranks):
            raise ValueError(name)
        if passed!=([len(trials)-1] if it['found'] else []) or len(trials)>it['candidates']:
            raise ValueError(name)
        if not it['found'] and len(trials)!=it['candidates']:
            raise ValueError(name)
        if it['found'] and predict(name,it)!=it['prediction']:
            raise ValueError(name)
    return inv


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cache',type=Path,required=True)
    args=p.parse_args()
    remote(args.cache,search)
    freeze(args.cache)
    verify()
