"""Pick held-out wheat areas for timing. No imagery or outcome scores as inputs."""
from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import two_date_fields as old
from two_date_fields import wf

DATA = wf.DATA.parent/'wheat-timing'
OUT = wf.OUT.parent/'wheat-timing'
LIMIT = 18
DISTANCE = 22


def previous():
    us,qc = old.previous()
    qc.extend((m['lon'],m['lat']) for m in wf.prior.read_json(old.OUT/'sites.json')['sites'].values())
    if len(us)!=63 or len(qc)!=27:
        raise ValueError('Previous study roster changed')
    return us,qc


def qc_grids():
    return [m for folder in (wf.OUT,old.OUT)
            for m in wf.prior.read_json(folder/'sites.json')['sites'].values()]


def clear_of(pt,crs,bounds,other):
    """Allow diagonally adjacent squares on a single grid, with no shared area."""
    if crs != other['crs']:
        return wf.distance(pt,[(other['lon'],other['lat'])])>=24
    a,b,c,d = other['bounds']
    x,y,r,t = bounds
    return c<=x or r<=a or d<=y or t<=b


def choose(records, km=DISTANCE):
    us,qc = previous()
    selected = []
    grids = qc_grids()
    for rank,members in sorted(records,key=lambda r:r[0]):
        _,_,year,cell = rank
        pt = old.center(cell)
        if wf.distance(pt,us)<45 or wf.distance(pt,qc+selected)<km:
            continue
        z,x,y = cell
        crs = f'EPSG:{32600+z}'
        bounds = [x,y,x+wf.SIDE,y+wf.SIDE]
        if not all(clear_of(pt,crs,bounds,m) for m in grids):
            continue
        grids.append(dict(crs=crs,bounds=bounds,lon=pt[0],lat=pt[1]))
        selected.append(pt)
        yield f'D{len(selected):02d}',year,cell,members,pt


def prepare(cache: Path, preview=False):
    if (OUT/'sites.json').exists() and not preview:
        raise FileExistsError('Sealed site roster')
    with ProcessPoolExecutor(max_workers=2) as pool:
        records = [item for group in pool.map(old.candidates,old.YEARS) for item in group]
    if preview:
        for km in (32,24,22,16.5,15.9):
            print('Minimum km', km, 'candidate sites', len(list(choose(records,km))))
        return
    DATA.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    cache.mkdir(exist_ok=True,parents=True)
    us,qc = previous()
    sites, answers = {},{}
    for site,year,cell,rows,pt in choose(records):
        if len(sites)>=LIMIT:
            break
        zone,x,y = cell
        ids = [r[0] for r in rows]
        if len(ids)!=len(set(ids)) or set(ids).intersection(answers):
            raise ValueError('Repeated field')
        answers.update({r[0]:r[1] for r in rows})
        pix = np.concatenate([r[2] for r in rows])
        field = np.repeat(np.arange(len(ids),dtype='int32'),[len(r[2]) for r in rows])
        path = DATA/f'{site}-points.npz'
        np.savez_compressed(path,ids=ids,pix=pix,field=field)
        sites[site] = dict(year=year,lon=pt[0],lat=pt[1],crs=f'EPSG:{32600+zone}',
                           bounds=[x,y,x+wf.SIDE,y+wf.SIDE],fields=len(ids),pixels=len(pix),
                           us_km=wf.distance(pt,us),qc_km=wf.distance(pt,qc),sha256=wf.sha(path))
        print(site,year,cell,len(ids),len(pix),flush=True)
    if not sites:
        raise ValueError('No new locations')
    key = cache/'answers.json'
    wf.prior.write_json(key,dict(sorted(answers.items())))
    sources = {y:{k:v[k] for k in ('source','raw_sha256')} for y,v in old.SOURCE.items()}
    wf.prior.write_json(OUT/'sites.json',dict(sources=sources,sites=sites,answers_sha256=wf.sha(key)))
    print(len(sites),'sites',len(answers),'fields',sum(r['pixels'] for r in sites.values()),'centers')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--preview',action='store_true')
    args = parser.parse_args()
    prepare(args.cache,args.preview)
