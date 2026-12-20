"""Choose held-out Québec fields using only annual declarations and prior study locations."""
from __future__ import annotations

import argparse
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from pyproj import Transformer

import wheat_fields as wf
from q06_fields import YEARS, OUT as Q06

DATA = wf.DATA.parent / 'two-date'
OUT = wf.OUT.parent / 'two-date'
SOURCE = wf.prior.read_json(Q06/'fields.json')
CAP = 16


def previous():
    us = wf.earlier()
    qc = [(r['lon'], r['lat']) for r in wf.prior.read_json(wf.OUT/'sites.json')['sites'].values()]
    if len(us) != 63 or len(qc) != 11:
        raise ValueError('Prior locations changed')
    return us,qc


def center(cell):
    zone,x,y = cell
    return Transformer.from_crs(32600+zone,4326,always_xy=True).transform(x+wf.SIDE/2,y+wf.SIDE/2)


def candidates(year):
    meta = SOURCE[str(year)]
    prefix = 'originals-wheat-20261220' if year == 2021 else 'originals-q06-20261220'
    source = DATA.parent/prefix/Path(meta['source']).name
    cells,counts = wf.gather(source, year=year, expected_sha=meta['raw_sha256'])
    result = []
    for cell, members in cells.items():
        sizes = Counter(wf.CODES[r[1]] for r in members)
        smaller = min(sizes['spring'],sizes['winter'])
        if smaller < 12:
            continue
        pix = np.concatenate([r[2] for r in members])
        if len(np.unique(pix))!=len(pix):
            continue
        result.append(((-smaller,-len(members),year,cell),sorted(members)))
    print(year, counts['records'], len(result), 'candidate cells',flush=True)
    return result


def choose(records):
    us,qc = previous()
    selected = []
    for rank,fields in sorted(records,key=lambda x:x[0]):
        _,_,year,cell = rank
        pt = center(cell)
        if (wf.distance(pt,us) < 45 or wf.distance(pt,qc) < 24 or
                (selected and wf.distance(pt,selected) < 24)):
            continue
        selected.append(pt)
        yield f'T{len(selected):02d}',year,cell,fields,pt
        if len(selected) == CAP:
            break


def prepare(cache):
    if (OUT/'sites.json').exists():
        raise FileExistsError('Use a separate unsealed checkout to repeat site selection')
    DATA.mkdir(exist_ok=True,parents=True)
    OUT.mkdir(exist_ok=True,parents=True)
    cache.mkdir(exist_ok=True,parents=True)
    with ProcessPoolExecutor(max_workers=2) as pool:
        records = [item for group in pool.map(candidates,YEARS) for item in group]
    answers, sites = {},{}
    us,qc = previous()
    for site,year,cell,rows,pt in choose(records):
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
    sources = {y:{k:v[k] for k in ('source','raw_sha256')} for y,v in SOURCE.items()}
    wf.prior.write_json(OUT/'sites.json',dict(sources=sources,sites=sites,answers_sha256=wf.sha(key)))
    print(len(sites),'sites',len(answers),'fields',sum(r['pixels'] for r in sites.values()),'centers')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,required=True)
    prepare(parser.parse_args().cache)
