"""Make masked Q06 predictions for all years, attached only to pseudonymous field IDs."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from q06_fields import DATA, OUT, YEARS, BASE
from q06_images import PLAN, path_for, window
from render_rival_comparisons import bsi, pos
import wheat_blind as w

PAIRED = 'cf9998ee3a55c02b1fa9bba00b29565bbdb2b4b585789685da4c138ad55856e7'


def rosters():
    if w.sha(OUT / 'protocol.md') != PLAN or w.sha(OUT / 'paired.md') != PAIRED:
        raise ValueError('Protocol mismatch')
    specs = w.prior.read_json(OUT / 'fields.json')
    if list(specs) != list(map(str, YEARS)):
        raise ValueError('Missing year')
    return specs


def geometry(year, spec):
    path = DATA / f'{year}-points.npz'
    if w.sha(path) != spec['sha256']:
        raise ValueError('Changed parcel membership')
    with np.load(path) as z:
        ids, pix, f, series = z['ids'].tolist(), z['pix'], z['field'], z['series'].tolist()
    if (len(set(ids)) != len(ids) or len(ids) != spec['fields'] or len(series) != len(ids)
            or pix.shape != (spec['pixels'],) or np.unique(pix).size != pix.size
            or pix.min() < 0 or pix.max() >= 800**2 or f.shape != pix.shape
            or f.max() != len(ids)-1 or np.bincount(f).min() < 5):
        raise ValueError('Malformed parcel roster')
    return ids, pix, f, series


def validate(year, stage, meta):
    if meta['window'] != window(int(year), stage):
        raise ValueError('Different acquisition window')
    if not meta['passes'] and meta.get('reason') == 'No catalog passes' and 'ids' not in meta:
        return
    w.rivals.check_passes(f'{year}-{stage}', meta)


def sample(cache, year, stage, pix):
    path = path_for(cache, year, stage)
    meta = dict(window=window(year, stage), raw_sha256=w.sha(path))
    if year == 2021:
        old = w.prior.read_json(w.OUT / 'scenes.json')['sites']['Q06'][stage]
        if meta['raw_sha256'] != old['raw_sha256']:
            raise ValueError('2021 capture changed')
    with np.load(path) as z:
        if str(z['key']) != path.stem or str(z['plan']) != (w.PLAN if year == 2021 else PLAN):
            raise ValueError('Wrong scene cache')
        meta['passes'] = json.loads(str(z['passes']))
        if 'reason' in z:
            meta['reason'] = str(z['reason'])
        else:
            meta['ids'] = z['ids'].tolist()
            bands = {k: z[k] for k in w.ref.ASSETS}
    validate(year, stage, meta)
    if 'ids' in meta:
        if any(x.shape != (800,800) for x in bands.values()):
            raise ValueError('Unexpected image size')
        packed = {}
        for k, v in bands.items():
            raw = v.ravel()[pix]
            packed[k] = raw.astype('uint8') if k == 'SCL' else w.prior.pack(raw)
        dest = DATA / f'{year}-{stage}.npz'
        np.savez_compressed(dest, **packed)
        meta.update(sha256=w.sha(dest), bands_sha256=w.ref.bands_hash(bands))
        mask = np.zeros((800,800), dtype=bool)
        mask.ravel()[pix] = True
        w.ref.preview(cache/'scenes'/f'{year}-{stage}.png', bands, mask, np.zeros_like(mask))
    return meta


def load(year, stages, n):
    if list(stages) != list(w.WINDOWS):
        raise ValueError('Incomplete inventory')
    samples, dates = {}, {}
    for s, m in stages.items():
        validate(year, s, m)
        if 'ids' not in m:
            continue
        path = DATA / f'{year}-{s}.npz'
        if w.sha(path) != m['sha256']:
            raise ValueError('Sample changed')
        with np.load(path) as z:
            b = {k: z[k] if k == 'SCL' else z[k].astype('float32')/10000 for k in z.files}
        if set(b) != set(w.ref.ASSETS) or any(x.shape != (n,) for x in b.values()):
            raise ValueError('Malformed sample')
        samples[s] = b
        dates[s] = w.ref.pass_of(m['ids'][0])[1]
    return samples, dates


def predict(year, ids, field, series, samples, dates):
    """Same winter and spring blind scores as in the original study. No labels as input."""
    rows = w.predict(str(year), ids, field, dates, samples)
    good = np.ones(len(field), dtype=bool)
    for b in samples.values():
        good &= w.rivals.mask_for(b) & (b['SCL'] != 6)
    idx = {k: i for i, k in enumerate(ids)}
    groups = field[good]
    penalty = {s: pos(bsi({k: b[k][good] for k in w.transfer.BANDS})) for s, b in samples.items()}
    green = {s: b['SCL'][good] == 4 for s, b in samples.items()}
    fixed = {}
    for stage, b in samples.items():
        ndvi = w.rivals.formulas({k: b[k][good] for k in w.transfer.BANDS})['ndvi']
        for source in ('early', 'middle'):
            if source in samples and dates[source] <= dates[stage]:
                fixed[source, stage] = ndvi * (1 - penalty[source])
    for r in rows:
        i, s = idx[r['parcel']], r['stage']
        r['year'] = r.pop('site')
        r.update(series=series[i], vegetation=None, penalty=None, fixed_early=None, fixed_middle=None)
        mask = groups == i
        if mask.sum() != r['common']:
            raise ValueError('Pixel count mismatch')
        if r['eligible']:
            r.update(vegetation=float(green[s][mask].mean()), penalty=float(penalty[s][mask].mean()))
            for source in ('early', 'middle'):
                if (source, s) in fixed:
                    r['fixed_'+source] = float(np.median(fixed[source, s][mask]))
                    if source == s and r['fixed_'+source] != r['simple']:
                        raise ValueError('Same-date adjustment must match')
    return rows


def control(rows):
    with (w.OUT/'predictions.csv').open() as stream:
        expected = [r for r in csv.DictReader(stream) if r['site'] == 'Q06']
    got = [r for r in rows if r['year'] == '2021']
    for r, saved in zip(got, expected, strict=True):
        if any(str(r[k]) != saved[k] for k in saved if k != 'site'):
            raise ValueError('2021 predictions do not match')


def rebuild(inv):
    specs = rosters()
    if (inv['plan'] != PLAN or inv['fields_sha256'] != w.sha(OUT/'fields.json')
            or list(inv['years']) != list(specs) or inv['base'] != BASE):
        raise ValueError('Study inventory changed')
    rows = []
    for year, spec in specs.items():
        ids, pix, f, series = geometry(year, spec)
        samples, dates = load(year, inv['years'][year], len(pix))
        rows.extend(predict(year, ids, f, series, samples, dates))
    control(rows)
    return rows


def freeze(cache: Path):
    path = OUT/'scenes.json'
    if path.exists():
        raise FileExistsError('Predictions already frozen')
    years = {}
    for year, spec in rosters().items():
        _, pix, _, _ = geometry(year, spec)
        years[year] = {s: sample(cache, int(year), s, pix) for s in w.WINDOWS}
    inv = dict(plan=PLAN, base=BASE, fields_sha256=w.sha(OUT/'fields.json'), years=years)
    rows = rebuild(inv)
    w.prior.csv_table(OUT/'predictions.csv', rows)
    inv['predictions_sha256'] = w.sha(OUT/'predictions.csv')
    w.prior.write_json(path, inv)
    print('Masked field-date rows', len(rows), 'eligible', sum(r['eligible'] for r in rows))


def replay():
    if w.sha(OUT/'scenes.json') != '693825f4abe56a2eb37c2a3b2199bda168e18ea8d0168ea05a7f4f4848da62f1':
        raise ValueError('Sealed acquisition inventory changed')
    inv = w.prior.read_json(OUT/'scenes.json')
    path = OUT/'predictions.csv'
    if w.sha(path) != inv['predictions_sha256']:
        raise ValueError('Masked predictions changed')
    rows = rebuild(inv)
    with path.open() as stream:
        for r, saved in zip(rows, csv.DictReader(stream), strict=True):
            if {k: '' if v is None else str(v) for k,v in r.items()} != saved:
                raise ValueError('Field prediction mismatch')
    return rows, inv


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['freeze','replay'])
    p.add_argument('--cache', type=Path)
    args = p.parse_args()
    if args.action == 'replay':
        print('Reproduced', len(replay()[0]), 'field dates')
    elif args.cache is None:
        p.error('Need --cache')
    else:
        freeze(args.cache)
