"""Acquire the fixed Q06 observations independently of the crop files."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time

import numpy as np
from pyproj import Transformer

import wheat_blind as w
from q06_fields import BASE, OUT, YEARS

PLAN = '0ffec601390aa11269a4d93036bf4db7ec43d8ffff1abf4e7b324e25e75d6a13'


def window(year, stage):
    return [v.replace('2021', str(year)) for v in w.WINDOWS[stage]]


def path_for(cache, year, stage):
    if year == 2021:
        return w.DATA.parent / 'originals-wheat-20261220/scenes' / f'Q06-{stage}.npz'
    return cache / 'scenes' / f'{year}-{stage}.npz'


def fetch(task):
    from cctti_ranges import open_band
    cache, year, stage = task
    path = path_for(cache, year, stage)
    if path.exists():
        with np.load(path) as z:
            expected = w.PLAN if year == 2021 else PLAN
            if str(z['plan']) != expected or str(z['key']) != path.stem:
                raise ValueError('Invalid cached scene')
        return True
    if year == 2021:
        raise FileNotFoundError(path)
    crs, bounds = BASE['crs'], BASE['bounds']
    box = list(Transformer.from_crs(crs, 4326, always_xy=True).transform_bounds(*bounds))
    for attempt in range(4):
        audit = []
        try:
            try:
                bands, ids, _ = w.ref.pick_scene(window(year, stage), crs, bounds, box,
                                                 audit=audit, opener=open_band)
                values = dict(**bands, ids=ids)
            except RuntimeError as exc:
                if 'no scene in' not in str(exc):
                    raise
                values = dict(reason='No qualifying scene' if audit else 'No catalog passes')
            tmp = path.with_suffix('.part.npz')
            np.savez_compressed(tmp, key=path.stem, plan=PLAN, passes=json.dumps(audit), **values)
            tmp.replace(path)
            print(path.stem, len(audit), values.get('reason', 'OK'), flush=True)
            return True
        except Exception as exc:
            print(path.stem, attempt, type(exc).__name__, str(exc).split('?')[0][:120], flush=True)
            time.sleep(3 * (attempt + 1))
    return False


def acquire(cache: Path, workers=5):
    if w.sha(OUT / 'protocol.md') != PLAN:
        raise ValueError('Study plan changed')
    w.transfer.configure_remote()
    (cache/'scenes').mkdir(exist_ok=True, parents=True)
    jobs = [(cache, y, s) for y in YEARS for s in w.WINDOWS]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        done = list(pool.map(fetch, jobs))
    if not all(done):
        raise RuntimeError(f'{done.count(False)} outstanding reads. Resume in same cache.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--workers', type=int, default=5)
    args = parser.parse_args()
    acquire(args.cache, args.workers)
