"""Separate check of wheat interior coverage for April gaps. Does not replace primary data."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time

import numpy as np
from pyproj import Transformer

import q06_predict as q
from q06_fields import DATA, OUT, BASE, YEARS
from q06_images import path_for, window
import wheat_blind as w

APRIL = 'ff1db22371707c7fc57b7897715462ea697293c521aa0fed02baa2aba6a498ac'


def gaps(cache):
    if w.sha(OUT/'april.md') != APRIL:
        raise ValueError('Changed field coverage plan')
    for y in YEARS:
        path = path_for(cache,y,'early')
        if path.exists():
            with np.load(path) as z:
                if 'reason' in z:
                    yield y, json.loads(str(z['passes']))


def items(year, passes):
    from pystac_client import Client
    box = list(Transformer.from_crs(BASE['crs'],4326,always_xy=True).transform_bounds(*BASE['bounds']))
    catalog = Client.open(w.ref.STAC)
    found = {i.id:i for i in catalog.search(collections=['sentinel-2-l2a'],bbox=box,
                                           datetime='/'.join(window(year,'early'))).items()}
    return [[found[k] for k in p['ids']] for p in passes]


def retrieve_masks(cache, year, passes):
    from cctti_ranges import open_band
    path = cache / 'april' / f'{year}-masks.npz'
    if path.exists() or not passes:
        return
    layers = []
    for group,p in zip(items(year,passes),passes,strict=True):
        scl = np.zeros((800,800),dtype='uint8')
        for item in group:
            a = w.ref.warp(item.assets['scl'].href,BASE['crs'],BASE['bounds'],nearest=True,opener=open_band)
            scl = np.where(scl==0,a.astype('uint8'),scl)
        if (float((scl>0).mean()) != p['coverage'] or
                float(np.isin(scl,w.ref.KEEP_SCL).mean()) != p['kept']):
            raise ValueError('Frame QA differs from original pass')
        layers.append(scl)
    np.savez_compressed(path,layers=np.stack(layers),passes=json.dumps(passes))
    print(year,len(layers),'classification layers checked',flush=True)


def select(passes, masks):
    shares = [float(np.isin(row,(4,5)).mean()) for row in masks]
    eligible = [i for i,(p,x) in enumerate(zip(passes,shares,strict=True)) if p['coverage']>=.99 and x>=.8]
    return (eligible[0] if eligible else None),shares


def harvest(cache, year, passes):
    from cctti_ranges import open_band
    path = cache/'april'/f'{year}-extra.npz'
    roster = DATA/f'{year}-points.npz'
    if path.exists() or not passes or not roster.exists():
        return
    with np.load(cache/'april'/f'{year}-masks.npz') as z, np.load(roster) as f:
        if json.loads(str(z['passes']))!=passes:
            raise ValueError('Mask order mismatch')
        masks = z['layers'].reshape(len(passes),-1)[:,f['pix']]
    i,shares = select(passes,masks)
    result = dict(plan=APRIL, masks=masks, shares=shares, roster=w.sha(roster))
    if i is not None:
        group = items(year,passes)[i]
        bands,ids = w.ref.read_scene(group,BASE['crs'],BASE['bounds'],opener=open_band)
        result.update(**bands,ids=ids,index=i)
    np.savez_compressed(path,**result)
    print(year,'max',max(shares),'selected',i,flush=True)


def retrieve(task):
    cache,year,passes = task
    for attempt in range(4):
        try:
            retrieve_masks(cache,year,passes)
            harvest(cache,year,passes)
            return
        except Exception as exc:
            print(year,type(exc).__name__,str(exc)[:90],flush=True)
            if attempt==3:
                raise
            time.sleep(3*(attempt+1))


def acquire(cache):
    w.transfer.configure_remote()
    (cache/'april').mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(retrieve,[(cache,y,p) for y,p in gaps(cache)]))


def predictions(inventory):
    rows = []
    specs = q.rosters()
    for year,meta in inventory.items():
        if not meta['passes']:
            continue
        ids,pix,field,series = q.geometry(year,specs[year])
        path = DATA / f'{year}-april.npz'
        if w.sha(path)!=meta['sha256']:
            raise ValueError('April samples changed')
        with np.load(path) as z:
            masks = z['masks']
            if masks.shape != (len(meta['passes']),len(pix)):
                raise ValueError('Mask shape mismatch')
            i,shares = select(meta['passes'],masks)
            if i!=meta['index'] or shares!=meta['shares']:
                raise ValueError('April decision changed')
            if i is None:
                continue
            if not meta['ids'] or not set(meta['ids']) <= set(meta['passes'][i]['ids']):
                raise ValueError('April pass mismatch')
            bands = {k:z[k] if k=='SCL' else z[k].astype('float32')/10000 for k in w.ref.ASSETS}
        date = w.ref.pass_of(meta['ids'][0])[1]
        rows.extend(q.predict(year,ids,field,series,{'early':bands},{'early':date}))
    return rows


def freeze(cache):
    lock = OUT/'april.json'
    if lock.exists():
        raise FileExistsError('April check already sealed')
    specs = q.rosters()
    inventory = {}
    for year, passes in gaps(cache):
        meta = inventory[str(year)] = dict(passes=passes)
        if not passes:
            continue
        path = cache/'april'/f'{year}-extra.npz'
        _,pix,_,_ = q.geometry(str(year),specs[str(year)])
        with np.load(path) as z:
            if str(z['roster']) != specs[str(year)]['sha256'] or str(z['plan'])!=APRIL:
                raise ValueError('April roster mismatch')
            arrays = dict(masks=z['masks'])
            i,shares = select(passes,arrays['masks'])
            meta.update(index=i, shares=shares, raw_sha256=w.sha(path),
                        mask_sha256=w.sha(cache/'april'/f'{year}-masks.npz'))
            if i is not None:
                if int(z['index'])!=i:
                    raise ValueError('April index mismatch')
                meta.update(ids=z['ids'].tolist())
                bands = {k:z[k] for k in w.ref.ASSETS}
                for k,b in bands.items():
                    vals = b.ravel()[pix]
                    arrays[k] = vals.astype('uint8') if k=='SCL' else w.prior.pack(vals)
                mask = np.zeros((800,800),dtype=bool)
                mask.ravel()[pix] = True
                w.ref.preview(cache/'april'/f'{year}-extra.png',bands,mask,np.zeros_like(mask))
        dest = DATA/f'{year}-april.npz'
        np.savez_compressed(dest,**arrays)
        meta['sha256'] = w.sha(dest)
    rows = predictions(inventory)
    csv_path = OUT/'april-predictions.csv'
    if rows:
        w.prior.csv_table(csv_path,rows)
    w.prior.write_json(lock,dict(plan=APRIL,years=inventory,sha256=w.sha(csv_path) if rows else None))
    print('Extra blinded April predictions:',len(rows))


def replay(main):
    import csv
    if w.sha(OUT/'april.json') != 'b6cb726237401a6d7ecfcb958254ab57e41184a2f881ef5697658201a7f1281e':
        raise ValueError('Sealed April inventory changed')
    lock = w.prior.read_json(OUT/'april.json')
    inventory = lock['years']
    if (lock['plan']!=APRIL or w.sha(OUT/'april.md')!=APRIL or
            {y:m['passes'] for y,m in inventory.items()} !=
            {y:d['early']['passes'] for y,d in main['years'].items() if 'ids' not in d['early']}):
        raise ValueError('April coverage list changed')
    rows = predictions(inventory)
    path = OUT/'april-predictions.csv'
    if (w.sha(path) if rows else None)!=lock['sha256']:
        raise ValueError('April predictions changed')
    if rows:
        with path.open() as stream:
            for r,saved in zip(rows,csv.DictReader(stream),strict=True):
                if {k:'' if v is None else str(v) for k,v in r.items()}!=saved:
                    raise ValueError('April replay differs')
    return rows,inventory


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--freeze',action='store_true')
    args = parser.parse_args()
    if args.freeze:
        freeze(args.cache)
    else:
        acquire(args.cache)
