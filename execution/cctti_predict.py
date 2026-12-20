"""A geographic test and a return visit for the simple CCTTI brightness rule."""
from __future__ import annotations

import argparse
import csv
import json
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np
from scipy.stats import spearmanr

import cctti_rivals as rivals
from cctti_rivals import ROOT, prior, transfer, ref

OUT = ROOT / 'docs/evidence/cctti-predict'
DATA = ROOT / 'evidence/cctti-predict'
PLAN = 'b0ea63ae23a929e91f9173e1cc2c995eddea85f49d9109b7555be0b69f63afdd'
CASES = ('CON', 'LEW', 'LIM')


def visits(years=(2022, 2023)) -> dict:
    if prior.digest(OUT / 'protocol.md') != PLAN:
        raise ValueError('Study design changed')
    sources = rivals.frames()
    frames = {}
    for year in years:
        for code in CASES:
            s = sources[f'2020-{code}']
            frames[f'{year}-{code}'] = dict(s, year=year, window=[str(year) + d[4:] for d in s['window']])
    return frames


def download(cache: Path, layer: str) -> None:
    from cctti_ranges import open_band
    transfer.configure_remote()
    with ThreadPoolExecutor(max_workers=6 if layer == 'scene' else 2) as pool:
        work = [(k, s, cache, layer) for k, s in visits().items()]
        done = list(pool.map(partial(prior.fetch_one, protocol=PLAN, opener=open_band), work))
    if not all(done):
        raise RuntimeError(f'{done.count(False)} unresolved retrievals. Resume in the same cache.')


def decide(b: dict) -> dict:
    """Operate on an unlabelled, regularly spaced sample of the entire scene."""
    if set(b) != set(ref.ASSETS) or len({v.shape for v in b.values()}) != 1:
        raise ValueError('Expected aligned scene bands only')
    land = rivals.mask_for(b) & (b['SCL'] != 6)
    n, r = b['B08'][land], b['B04'][land]
    power = n + r
    d = (n - r) / (power + .001)
    subset = (d > .05) & (d < .35)
    record = dict(land=len(d), subset=int(subset.sum()), q75=None, rho=None, flag=False)
    if len(d) >= 500:
        record['q75'] = float(np.quantile(d, .75))
    if subset.sum() >= 500 and np.ptp(d[subset]) > 0 and np.ptp(power[subset]) > 0:
        rho = float(spearmanr(d[subset], power[subset]).statistic)
        record.update(rho=rho, flag=record['q75'] < .30 and rho < -.25)
    return record


def sample_decision(path: Path, sha: str) -> dict:
    if prior.digest(path) != sha:
        raise ValueError(f'{path.name}: land input changed')
    with np.load(path) as z:
        b = {k: z[k] if k == 'SCL' else z[k].astype('float32') / 10000 for k in z.files}
    return dict(sample_sha256=sha, **decide(b))


def archived_decisions() -> dict:
    """Make a decision even for a scene that will later lack enough field pixels."""
    visits()
    raw = prior.read_json(prior.OUT / 'predictions.json')
    items = {**raw['test'], **raw['development']}
    frame = {**prior.sites(), **transfer.sites()}
    if set(items) != set(frame) - {'2022-OR'}:
        raise ValueError('Archived image roster changed')
    return {k: dict(site=frame[k]['site'], **sample_decision(
        prior.DATA / 'land' / f'{k}.npz', m['sample_sha256'])) for k, m in sorted(items.items())}


def store_land(path: Path, bands: dict) -> dict:
    sampled = {k: v[2::5, 2::5] for k, v in bands.items()}
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, **{k: v.astype('uint8') if k == 'SCL' else prior.pack(v)
                                 for k, v in sampled.items()})
    return sample_decision(path, prior.digest(path))


def return_decisions(cache: Path) -> dict:
    inventory = {}
    for key, spec in visits().items():
        with np.load(cache / key / 'scene.npz') as z:
            if str(z['protocol']) != PLAN or str(z['key']) != key:
                raise ValueError(f'{key}: stale image cache')
            m = dict(spec, passes=json.loads(str(z['audit'])))
            if 'exclusion' in z:
                m['reason'] = str(z['exclusion'])
            else:
                b = {k: z[k] for k in ref.ASSETS}
                m.update(ids=z['ids'].tolist(), bands_sha256=ref.bands_hash(b),
                         **store_land(DATA / 'land' / f'{key}.npz', b))
            rivals.check_passes(key, m)
            inventory[key] = m
    return inventory


def freeze(group: str, cache: Path | None) -> None:
    dest = OUT / f'{group}-predictions.json'
    if dest.exists():
        raise FileExistsError('Predictions already frozen')
    records = archived_decisions() if group == 'archive' else return_decisions(cache)
    prior.write_json(dest, dict(protocol=PLAN, frames=records))
    print(len(records), 'frames. Flagged:', [k for k, v in records.items() if v.get('flag')])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=['scene', 'cdl', 'lock-archive', 'lock-return'])
    ap.add_argument('--cache', type=Path)
    args = ap.parse_args()
    if args.action != 'lock-archive' and not args.cache:
        ap.error('Specify --cache')
    if args.action.startswith('lock-'):
        freeze(args.action[5:], args.cache)
    else:
        download(args.cache, args.action)


if __name__ == '__main__':
    main()
