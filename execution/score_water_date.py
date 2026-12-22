"""Replay the same-day Landsat comparison against locked Sentinel classifications."""
import argparse
import csv
from pathlib import Path

import numpy as np

from water_date import OUT, DATA, ROSTER, PREFIX, HALVES, gap, remote, verify, inspect, w
from score_water_choice import measure

METHODS = ('scl','conditional','always')
METRICS = ('passed','balanced','recall','fpr')


def acquire(cache, *, out=OUT, data=DATA, roster=ROSTER, check=verify):
    inv = check()
    dest = out/'references.json'
    if dest.exists():
        raise FileExistsError('References sealed')

    def fetch(k,spec,root):
        for q in HALVES:
            name = k+'-'+q
            item = inv['scenes'][name]
            if not item['found']:
                continue
            source = item['trials'][-1]['l']
            path = root/(name+'-dea.npz')
            if path.exists():
                with np.load(path) as z:
                    if str(z['id'])!=source['id'] or str(z['href'])!=source['href']:
                        raise ValueError('Changed reference')
                continue
            href = source['href']
            if not href.startswith(PREFIX) or '..' in href or not href.endswith('_water.tif'):
                raise ValueError('Invalid DEA path')
            url = '/vsicurl/https://dea-public-data.s3.ap-southeast-2.amazonaws.com/'+href.split('/',3)[3]
            grid = w.ref.warp(url,spec['crs'],spec['bounds'],True,nodata=1)
            if grid.shape!=(500,500) or grid.dtype!=np.uint8:
                raise ValueError('Grid format')
            tmp = path.with_suffix('.part.npz')
            np.savez_compressed(tmp,grid=grid,id=source['id'],href=href)
            tmp.replace(path)
            print(name,'DEA',flush=True)

    remote(cache,fetch,roster)
    refs = dict(lock=w.sha(out/'predictions.json'),files={})
    for name,item in inv['scenes'].items():
        if item['found']:
            src = cache/(name+'-dea.npz')
            path = data/src.name
            with np.load(src) as z:
                np.savez_compressed(path,grid=z['grid'])
            refs['files'][name] = dict(digest=w.sha(path),source=w.sha(src))
    w.prior.write_json(dest,refs)


def classes(grid,valid):
    wet,dry = (grid==128)&valid,(grid==0)&valid
    return {'full':(wet,dry),'interior':(wet & ~w.ref.near(dry,2),dry & ~w.ref.near(wet,2))}


def masks(scl,n,m,warning):
    always = scl & (n|m)
    return dict(scl=scl,conditional=always if warning else scl,always=always)


def replay():
    inv = verify()
    refs = w.prior.read_json(OUT/'references.json')
    if refs['lock']!=w.sha(OUT/'predictions.json'):
        raise ValueError('Forecast drift')
    rows,excluded = [],{}
    for name,item in inv['scenes'].items():
        if not item['found']:
            excluded[name] = 'No qualifying pair'
            continue
        path = DATA/(name+'-dea.npz')
        if w.sha(path)!=refs['files'][name]['digest']:
            raise ValueError(name)
        v,n,m,_ = inspect(name,item,DATA)
        with np.load(path) as z:
            regions = classes(z['grid'],v)
        coverage = sum(int(a.sum()) for a in regions['full'])/v.size
        wet,dry = [int(a.sum()) for a in regions['interior']]
        if coverage<.5 or min(wet,dry)<500:
            excluded[name] = dict(coverage=coverage,water=wet,land=dry)
            continue
        t = item['trials'][-1]
        warning = item['prediction']['warning']
        with np.load(DATA/(name+'.npz')) as z:
            maps = masks(z['scl'],n,m,warning)
        for region,(a,b) in regions.items():
            row = dict(scene=name,site=ROSTER[name[:3]]['site'],region=region,
                       sentinel=t['s']['time'],landsat=t['l']['time'],seconds=gap(t['s'],t['l']),
                       warning=warning,coverage=coverage,wet=int(a.sum()),dry=int(b.sum()))
            for method,mask in maps.items():
                row.update({method+'_'+k:x for k,x in measure(mask,a[v],b[v]).items()})
            rows.append(row)
    return rows,excluded


def compare(rows,sites,draws):
    matrices,methods,contrasts = {},{},{}
    for method in METHODS:
        a = np.array([[np.mean([r[method+'_'+m] for r in rows if r['site']==site])
                       for m in METRICS] for site in sites])
        matrices[method] = a
        methods[method] = dict(passes=sum(r[method+'_passed'] for r in rows),
            means=dict(zip(METRICS,a.mean(axis=0).tolist())),
            wet_removed=sum(r['scl_hits']-r[method+'_hits'] for r in rows),
            dry_removed=sum(r['scl_alarms']-r[method+'_alarms'] for r in rows))
    for method,base in [('always','scl'),('conditional','scl'),('always','conditional')]:
        d = matrices[method]-matrices[base]
        change = d.mean(axis=0)
        intervals = np.percentile(d[draws].mean(axis=1),[2.5,97.5],axis=0).T
        worst = float((d[:,0].sum()-d[:,0]).min()/(len(sites)-1))
        contrasts[method+'_vs_'+base] = dict(
            change=dict(zip(METRICS,change.tolist())),intervals=dict(zip(METRICS,intervals.tolist())),
            worst_omission=worst,
            saved=[r['scene'] for r in rows if r[method+'_passed'] and not r[base+'_passed']],
            lost=[r['scene'] for r in rows if not r[method+'_passed'] and r[base+'_passed']],
            supported=bool(len(sites)>=12 and intervals[0,0]>0 and change[1]>=0 and change[2]>=-.005 and worst>0))
    return dict(methods=methods,contrasts=contrasts,
                warning=dict(hits=sum(r['warning'] and not r['scl_passed'] for r in rows),
                             false=sum(r['warning'] and r['scl_passed'] for r in rows),
                             missed=sum(not r['warning'] and not r['scl_passed'] for r in rows)))


def summarize(rows,excluded):
    sites = [s['site'] for s in ROSTER.values() if any(r['site']==s['site'] for r in rows)]
    if len(sites)<2:
        raise ValueError('Too few sites')
    draws = np.random.default_rng(20261221).integers(len(sites),size=(20000,len(sites)))
    full = [r for r in rows if r['region']=='full']
    interior = [r for r in rows if r['region']=='interior']
    if [r['scene'] for r in full]!=[r['scene'] for r in interior]:
        raise ValueError('Unpaired observations')
    result = dict(sites=sites,scenes=len(full),excluded=excluded,
                  gap_minutes=(np.percentile([r['seconds'] for r in full],[0,50,100])/60).tolist(),
                  full=compare(full,sites,draws),interior=compare(interior,sites,draws))
    result['edge'] = {k:{m:result['full']['methods'][k][m]-result['interior']['methods'][k][m]
                         for m in ('wet_removed','dry_removed')} for k in ('always','conditional')}
    return result


def write(folder):
    rows,excluded = replay()
    result = summarize(rows,excluded)
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'scores.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    w.prior.write_json(folder/'summary.json',result)


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--acquire',type=Path)
    p.add_argument('--out',type=Path,default=OUT)
    args=p.parse_args()
    if args.acquire:
        acquire(args.acquire)
    write(args.out)
