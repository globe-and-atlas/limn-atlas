"""Prospective field comparison of simplified CCTTI on grower-declared wheat types."""
from __future__ import annotations

import argparse
import csv
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from pyproj import Transformer

import cctti_rivals as rivals
from cctti_rivals import prior, ref, transfer
from wheat_fields import DATA, OUT, WIDTH, sha

PLAN = '5ed4211bcfad2f25281b411150c5743b3afe5567eab221a1f7a047ff09c9f40a'
ROSTER = 'c13fedff4f2461136817a1e4a444d6e98a4c8d4fb5f40b1840ac269e6cabeda8'
INVENTORY = 'a736e42dad30e3e9aa082e18df440701060298c4de6a88df9db51bdd4513fd51'
WINDOWS = {'early': ('2021-04-10', '2021-04-30'), 'middle': ('2021-05-01', '2021-05-25'),
           'late': ('2021-05-26', '2021-06-19')}
REFS = ('ndvi', 'savi', 'msavi2')
NAMES = ('simple', *REFS)


def roster():
    if sha(OUT / 'protocol.md') != PLAN or sha(OUT / 'sites.json') != ROSTER:
        raise ValueError('Trial plan or site inventory changed')
    return prior.read_json(OUT / 'sites.json')


def fetch(task, *, plan=PLAN, windows=WINDOWS):
    from cctti_ranges import open_band
    site, spec, stage, cache = task
    key = f'{site}-{stage}'
    path = cache / f'{key}.npz'
    if path.exists():
        with np.load(path) as z:
            if str(z['plan']) != plan or str(z['key']) != key:
                raise ValueError(f'{key}: incorrect cache')
        return True
    crs, bounds = spec['crs'], spec['bounds']
    box = list(Transformer.from_crs(crs, 4326, always_xy=True).transform_bounds(*bounds))
    for attempt in range(4):
        audit = []
        try:
            try:
                b, ids, _ = ref.pick_scene(windows[stage], crs, bounds, box, audit=audit, opener=open_band)
                values = dict(**b, ids=ids)
            except RuntimeError as exc:
                if 'no scene in' not in str(exc) or not audit:
                    raise
                values = dict(reason='No qualifying scene')
            tmp = cache / f'{key}.part.npz'
            np.savez_compressed(tmp, key=key, plan=plan, passes=json.dumps(audit), **values)
            tmp.replace(path)
            print(key, len(audit), values.get('reason', 'OK'), flush=True)
            return True
        except Exception as exc:
            print(key, attempt, type(exc).__name__, str(exc).split('?')[0][:120], flush=True)
            time.sleep(3 * (attempt + 1))
    return False


def acquire(cache, workers):
    transfer.configure_remote()
    cache.mkdir(exist_ok=True, parents=True)
    work = [(k, spec, stage, cache) for k, spec in roster()['sites'].items() for stage in WINDOWS]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        done = list(pool.map(fetch, work))
    if not all(done):
        raise RuntimeError(f'{done.count(False)} outstanding catalog reads. Resume in the same cache.')


def points(site: str, spec: dict, *, data=DATA):
    path = data / f'{site}-points.npz'
    if sha(path) != spec['sha256']:
        raise ValueError(f'{site}: point roster changed')
    with np.load(path) as z:
        ids, pix, field = z['ids'].tolist(), z['pix'], z['field']
    if (len(ids) != len(set(ids)) or len(ids) != spec['fields'] or pix.size != spec['pixels']
            or np.unique(pix).size != pix.size or pix.min() < 0 or pix.max() >= WIDTH**2
            or field.shape != pix.shape or field.max() != len(ids)-1 or np.bincount(field).min() < 5):
        raise ValueError('Bad field membership')
    return ids, pix, field


def pack_scene(cache, site, stage, pix, *, plan=PLAN, windows=WINDOWS, data=DATA):
    key = f'{site}-{stage}'
    src = cache / f'{key}.npz'
    with np.load(src) as z:
        if str(z['key']) != key or str(z['plan']) != plan:
            raise ValueError(f'{key}: wrong source')
        m = dict(window=list(windows[stage]), passes=json.loads(str(z['passes'])), raw_sha256=sha(src))
        if 'reason' in z:
            m['reason'] = str(z['reason'])
        else:
            m['ids'] = z['ids'].tolist()
            bands = {k: z[k] for k in ref.ASSETS}
    rivals.check_passes(key, m)
    if 'ids' in m:
        if any(b.shape != (WIDTH, WIDTH) for b in bands.values()):
            raise ValueError(f'{key}: wrong raster dimensions')
        path = data / f'{key}.npz'
        sample = {k: b.ravel()[pix] for k, b in bands.items()}
        np.savez_compressed(path, **{k: v.astype('uint8') if k == 'SCL' else prior.pack(v)
                                     for k, v in sample.items()})
        m.update(sha256=sha(path), bands_sha256=ref.bands_hash(bands))
        mask = np.zeros((WIDTH, WIDTH), bool)
        mask.ravel()[pix] = True
        ref.preview(cache / f'{key}.png', bands, mask, np.zeros_like(mask))
    return m


def load_samples(site, metadata, size, *, windows=WINDOWS, data=DATA):
    if set(metadata) != set(windows):
        raise ValueError(f'{site}: missing window')
    samples = {}
    for stage, window in windows.items():
        m = metadata[stage]
        if m['window'] != list(window):
            raise ValueError('Date protocol changed')
        rivals.check_passes(f'{site}-{stage}', m)
        if 'ids' not in m:
            continue
        path = data / f'{site}-{stage}.npz'
        if sha(path) != m['sha256']:
            raise ValueError(f'{path.name}: changed sample')
        with np.load(path) as z:
            b = {k: z[k] if k == 'SCL' else z[k].astype('float32') / 10000 for k in z.files}
        if set(b) != set(ref.ASSETS) or any(v.shape != (size,) for v in b.values()):
            raise ValueError('Band mismatch')
        samples[stage] = b
    return samples


def predict(site, ids, field, dates, samples):
    """Common valid centers first. Aggregate each formula within parcel, never across dates."""
    good = np.full(len(field), bool(samples))
    for b in samples.values():
        good &= rivals.mask_for(b) & (b['SCL'] != 6)
    total = np.bincount(field, minlength=len(ids))
    retained = np.bincount(field[good], minlength=len(ids))
    keep = (retained >= 5) & (retained * 2 >= total)
    chosen = good & keep[field]
    rows = []
    for stage, b in samples.items():
        scores = rivals.formulas({k: b[k][chosen] for k in transfer.BANDS})
        groups = field[chosen]
        for i, token in enumerate(ids):
            row = dict(site=site, stage=stage, date=dates[stage], parcel=token,
                       interior=int(total[i]), common=int(retained[i]), eligible=bool(keep[i]))
            for name in NAMES:
                row[name] = float(np.median(scores[name][groups == i])) if keep[i] else None
            rows.append(row)
    return rows


def rebuild(inventory):
    if inventory['plan'] != PLAN or inventory['roster'] != ROSTER:
        raise ValueError('Mismatched lock')
    sites = roster()['sites']
    if set(inventory['sites']) != set(sites):
        raise ValueError('Incomplete site list')
    rows = []
    seen = set()
    for site, spec in sites.items():
        ids, pix, field = points(site, spec)
        if seen.intersection(ids):
            raise ValueError('Repeated field')
        seen.update(ids)
        m = inventory['sites'][site]
        samples = load_samples(site, m, len(pix))
        dates = {s: ref.pass_of(m[s]['ids'][0])[1] for s in samples}
        rows.extend(predict(site, ids, field, dates, samples))
    return rows


def freeze(cache):
    lock = OUT / 'scenes.json'
    if lock.exists():
        raise FileExistsError('Predictions already sealed. Use replay.')
    scenes = {}
    for site, spec in roster()['sites'].items():
        _, pix, _ = points(site, spec)
        scenes[site] = {s: pack_scene(cache, site, s, pix) for s in WINDOWS}
    inv = dict(plan=PLAN, roster=ROSTER, sites=scenes)
    rows = rebuild(inv)
    path = OUT / 'predictions.csv'
    prior.csv_table(path, rows)
    prior.write_json(lock, dict(inv, predictions_sha256=sha(path)))
    print('Prediction rows:', len(rows), 'eligible:', sum(r['eligible'] for r in rows))
    print('Missing scenes:', [k+'-'+s for k, stages in scenes.items() for s, m in stages.items()
                              if 'reason' in m])


def replay():
    if sha(OUT / 'scenes.json') != INVENTORY:
        raise ValueError('The masked acquisition inventory changed')
    inv = prior.read_json(OUT / 'scenes.json')
    path = OUT / 'predictions.csv'
    if sha(path) != inv['predictions_sha256']:
        raise ValueError('Frozen predictions changed')
    rows = rebuild(inv)
    with path.open() as handle:
        for actual, saved in zip(rows, csv.DictReader(handle), strict=True):
            for key, value in actual.items():
                if isinstance(value, float):
                    if float(saved[key]) != value:
                        raise ValueError(f'Forecast mismatch for {key}')
                elif saved[key] != ('' if value is None else str(value)):
                    raise ValueError(f'Eligibility or identity changed for {key}')
    return rows, inv


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['acquire', 'freeze', 'replay'])
    p.add_argument('--cache', type=Path)
    p.add_argument('--workers', type=int, default=6)
    args = p.parse_args()
    if args.action == 'replay':
        rows, _ = replay()
        print(len(rows), 'prediction records reproduced')
    elif args.cache is None:
        p.error('Specify --cache for acquisition or freezing')
    elif args.action == 'freeze':
        freeze(args.cache)
    else:
        acquire(args.cache, args.workers)


if __name__ == '__main__':
    main()
