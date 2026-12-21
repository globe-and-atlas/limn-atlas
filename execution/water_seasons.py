"""Collect and replay the 2021 seasonal water benchmark."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import time

import numpy as np
from pyproj import Transformer

import wheat_blind as w
import build_water as guide

OUT = guide.DOCS/'water-seasons'
DATA = guide.ROOT/'evidence/water-seasons'
WEB = guide.OUT/'seasons'
SITES = [
    ('Lake Mead, USA',36.06,-114.77),
    ('Lake Geneva, Switzerland',46.51,6.62),
    ('Lake Nasser, Egypt',23.94,32.88),
    ('Kisumu, Kenya',-.12,34.72),
    ('Lake Paranoá, Brazil',-15.81,-47.84),
    ('Puno Bay, Peru',-15.83,-69.99),
    ('Lake Biwa, Japan',35.12,135.93),
    ('Sydney Harbour, Australia',-33.84,151.24),
    ('Lake Taupō, New Zealand',-38.71,176.06),
    ('Hyderabad, India',17.425,78.47)]
WINDOWS = {f'Q{i+1}':('2021-'+a,'2021-'+b) for i,(a,b) in enumerate([
    ('01-01','03-31'),('04-01','06-30'),('07-01','09-30'),('10-01','12-31')])}


def roster(sites=SITES):
    out = {}
    for i,(site,lat,lon) in enumerate(sites):
        crs = w.ref.utm_for(lat,lon)
        x,y = [int(v//20)*20 for v in Transformer.from_crs(4326,crs,always_xy=True).transform(lon,lat)]
        out[f'W{i+1:02}'] = dict(site=site,crs=crs,bounds=[x-5000,y-5000,x+5000,y+5000])
    return out


def plan():
    return hashlib.sha256((OUT/'protocol.md').read_bytes()+json.dumps([roster(),WINDOWS]).encode()).hexdigest()


def reference(job):
    k,s,cache,lock = job
    path = cache/(k+'.npz')
    if path.exists():
        return True
    box = Transformer.from_crs(s['crs'],4326,always_xy=True).transform_bounds(*s['bounds'])
    for attempt in range(3):
        try:
            grid = w.ref.water_map(s['crs'],s['bounds'],list(box))
            if grid.shape!=(500,500) or not (grid<=100).any():
                raise ValueError('Empty reference')
            np.savez_compressed(path,grid=grid,plan=lock,key=k)
            print(k,'JRC',flush=True)
            return True
        except Exception as exc:
            print(k,type(exc).__name__,str(exc).split('?')[0][:80],flush=True)
            time.sleep(3)
    return False


def acquire(cache, sites=SITES, lock=None):
    cache.mkdir(exist_ok=True,parents=True)
    w.transfer.configure_remote()
    lock=lock or plan()
    with ThreadPoolExecutor(3) as maps, ThreadPoolExecutor(8) as images:
        refs = list(maps.submit(reference,(k,s,cache,lock)) for k,s in roster(sites).items())
        jobs = [images.submit(w.fetch,(k,s,q,cache),plan=lock,windows=WINDOWS)
                for q in WINDOWS for k,s in roster(sites).items()]
        if not all([j.result() for j in jobs+refs]):
            raise RuntimeError('Resume in same cache')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--cache',type=Path,required=True)
    acquire(p.parse_args().cache)
