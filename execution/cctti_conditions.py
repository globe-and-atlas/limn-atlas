"""Judge a frozen, label-free CCTTI scene decision on two unseen springs."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import numpy as np

import cctti_transfer as transfer
import score_reference_maps as ref
from render_rival_comparisons import bsi, nd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/evidence/cctti-conditions'
DATA = ROOT / 'evidence/cctti-conditions'
PROTOCOL = '088eabfb9e7c1c6dbdc95194e6716a999f0b579a98fa6546b3876d5e7d60e292'
CUTOFF = 0.7098001154189182
YEARS = (2020, 2021)
BANDS = transfer.BANDS


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sites() -> dict[str, dict]:
    source = OUT / 'protocol.md'
    if digest(source) != PROTOCOL:
        raise ValueError('Study protocol has changed')
    result = {}
    for line in source.read_text().splitlines():
        if not line.startswith('| ') or line.startswith('| Key'):
            continue
        code, site, lat, lon, start, end = [s.strip() for s in line.strip('|').split('|')]
        for year in YEARS:
            result[f'{year}-{code}'] = dict(code=code, site=site, year=year,
                                            lat=float(lat), lon=float(lon),
                                            window=[f'{year}-{start}', f'{year}-{end}'])
    if len(result) != 48:
        raise ValueError('Unexpected number of frames')
    return dict(sorted(result.items()))


def fetch_one(task: tuple, *, protocol: str = PROTOCOL, opener=None) -> bool:
    key, spec, cache, layer = task
    folder = cache / key
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / f'{layer}.npz'
    failures = folder / f'{layer}-retry.txt'
    if path.exists():
        with np.load(path) as z:
            if str(z['protocol']) != protocol or str(z['key']) != key:
                raise ValueError(f'{key}: stale cache')
        return True
    crs, bounds, box = ref.frame_for(None, (spec['lat'], spec['lon']))
    for attempt in range(4):
        try:
            if layer == 'cdl':
                values = dict(cdl=ref.crop_map(crs, bounds, spec['year'], folder))
            else:
                audit = []
                try:
                    b, ids, _ = ref.pick_scene(tuple(spec['window']), crs, bounds, box, audit=audit, opener=opener)
                    values = dict(**b, ids=ids, audit=json.dumps(audit))
                except RuntimeError as exc:
                    if 'no scene in' not in str(exc) or not audit:
                        raise
                    values = dict(exclusion='No qualifying scene', audit=json.dumps(audit))
            temp = path.with_suffix('.part.npz')
            np.savez_compressed(temp, **values, protocol=protocol, key=key)
            temp.replace(path)
            print(key, layer, values.get('exclusion', 'OK'), flush=True)
            return True
        except Exception as exc:
            detail = f"{key} {layer} {type(exc).__name__} {str(exc).split('?')[0][:160]}"
            with failures.open('a') as handle:
                handle.write(detail + '\n')
            print(detail, flush=True)
            if attempt < 3:
                time.sleep(4 * (attempt + 1))
    return False


def fetch(cache: Path, layer: str, workers: int) -> None:
    transfer.configure_remote()
    work = [(key, spec, cache, layer) for key, spec in sites().items()]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        finished = list(pool.map(fetch_one, work))
    if not all(finished):
        raise RuntimeError(f'{finished.count(False)} unfinished frames, retry to resume.')


def write_json(path: Path, values: dict) -> None:
    path.write_text(json.dumps(values, indent=2, allow_nan=False) + '\n')


def read_json(path: Path) -> dict:
    return json.loads(path.read_text())


def csv_table(path: Path, rows: list[dict]) -> None:
    with path.open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def pack(values: np.ndarray) -> np.ndarray:
    """Preserve Sentinel-2 reflectance at its original integer precision."""
    ints = np.rint(values * 10000).astype('<i4')
    if not np.array_equal(ints.astype('float32') / 10000, values):
        raise ValueError('Lossy reflectance packing')
    return ints.astype('<i2') if ints.min(initial=0) >= -32768 and ints.max(initial=0) <= 32767 else ints


def decide(bands: dict[str, np.ndarray]) -> dict:
    """Decision inputs are the six optical bands and scene classification only."""
    if set(bands) != set(ref.ASSETS):
        raise ValueError('Unexpected decision input')
    good = np.isin(bands['SCL'], (4, 5))
    for k in ref.ASSETS:
        if k != 'SCL':
            good &= bands[k] > 0
    n = int(good.sum())
    if n < 500:
        return dict(sample=n, reason='Too few sampled land pixels')
    green = nd(bands['B08'][good], bands['B04'][good])
    exposed = bsi({k: bands[k][good] for k in BANDS}) > 0
    joint = int((exposed & (green >= .10) & (green < .40)).sum())
    return dict(sample=n, joint=joint, fraction=joint / n, positive_bsi=float(exposed.mean()),
                green_share=float((green >= .40).mean()), high=joint / n >= CUTOFF)


def store_sample(key: str, bands: dict) -> dict:
    small = {k: bands[k][2::5, 2::5] for k in ref.ASSETS}
    dest = DATA / 'land' / f'{key}.npz'
    packed = {k: v.astype('uint8') if k == 'SCL' else pack(v) for k, v in small.items()}
    np.savez_compressed(dest, **packed)
    return dict(sample_sha256=digest(dest), **decide(small))


def check_sample(key: str, record: dict) -> None:
    path = DATA / 'land' / f'{key}.npz'
    if digest(path) != record['sample_sha256']:
        raise ValueError(f'{key}: sample has changed')
    with np.load(path) as z:
        b = {k: z[k] if k == 'SCL' else z[k].astype('float32') / 10000 for k in z.files}
    if any(record[k] != v for k, v in decide(b).items()):
        raise ValueError(f'{key}: cannot reproduce decision')


def predict(cache: Path) -> None:
    """Freeze decisions without opening a new crop layer or calculating an AUC."""
    if (OUT / 'predictions.json').exists():
        raise FileExistsError('Already frozen. Use score to replay.')
    (DATA / 'land').mkdir(exist_ok=True, parents=True)
    training, predictions = {}, {}
    for key, meta in read_json(transfer.OUT / 'scenes.json').items():
        if 'reason' in meta:
            continue
        original = ROOT / 'evidence/originals-cctti-20261220' / key / 'scene.npz'
        with np.load(original) as z:
            b = {k: z[k] for k in ref.ASSETS}
        if ref.bands_hash(b) != meta['bands_sha256']:
            raise ValueError(f'{key}: historical input mismatch')
        training[key] = store_sample(key, b)
    if len(training) != 23 or np.median([m['fraction'] for m in training.values()]) != CUTOFF:
        raise ValueError('Development median differs from frozen cutoff')
    for key, spec in sites().items():
        crs, bounds, _ = ref.frame_for(None, (spec['lat'], spec['lon']))
        with np.load(cache / key / 'scene.npz') as z:
            if str(z['protocol']) != PROTOCOL or str(z['key']) != key:
                raise ValueError(f'{key}: unexpected scene')
            row = dict(**spec, crs=crs, bounds=bounds, passes=json.loads(str(z['audit'])))
            predictions[key] = row
            if 'exclusion' in z:
                row.update(reason=str(z['exclusion']))
                continue
            b = {k: z[k] for k in ref.ASSETS}
            row.update(ids=z['ids'].tolist(), bands_sha256=ref.bands_hash(b), **store_sample(key, b))
        print(key, row.get('high', row.get('reason')), flush=True)
    write_json(OUT / 'predictions.json', dict(frozen_at=datetime.now().astimezone().isoformat(),
                                             protocol=PROTOCOL, cutoff=CUTOFF, development=training,
                                             test=predictions))


def decisions() -> dict:
    frozen = read_json(OUT / 'predictions.json')
    train, test = frozen['development'], frozen['test']
    specs = sites()
    if frozen['protocol'] != PROTOCOL or frozen['cutoff'] != CUTOFF or set(test) != set(specs):
        raise ValueError('Unexpected prediction set')
    for key, row in train.items():
        check_sample(key, row)
    if len(train) != 23 or np.median([r['fraction'] for r in train.values()]) != CUTOFF:
        raise ValueError('Wrong training cutoff')
    for key, row in test.items():
        if any(row[k] != v for k, v in specs[key].items()):
            raise ValueError('Unexpected location')
        passes = row['passes']
        passed = [p for p in passes if p['coverage'] >= .99 and p['kept'] >= .80]
        if 'ids' not in row:
            if passed or row.get('reason') != 'No qualifying scene':
                raise ValueError(f'{key}: invalid exclusion')
            continue
        if passed != passes[-1:] or not passed or not set(row['ids']) <= set(passed[0]['ids']):
            raise ValueError(f'{key}: pass mismatch')
        (_, date), = {ref.pass_of(i) for i in row['ids']}
        start, end = row['window']
        if not start.replace('-', '') <= date <= end.replace('-', ''):
            raise ValueError(f'{key}: acquisition outside study')
        check_sample(key, row)
    return test


def prepare(cache: Path, wait_seconds: int = 0) -> None:
    """Create offline input files only after predictions exist, retaining even small classes."""
    frames = decisions()
    until = time.monotonic() + wait_seconds
    (DATA / 'fields').mkdir(exist_ok=True, parents=True)
    manifest = {}
    for key, prediction in frames.items():
        folder = cache / key
        info = dict(retries=[line.split()[2] for log in sorted(folder.glob('*-retry.txt'))
                             for line in log.read_text().splitlines()])
        manifest[key] = info
        if 'reason' in prediction:
            info['reason'] = prediction['reason']
            continue
        source = folder / 'cdl.npz'
        if prediction['year'] == 2021 and (folder / 'native.npz').exists():
            source = folder / 'native.npz'
        while not source.exists():
            if time.monotonic() >= until:
                raise FileNotFoundError(f'Missing crop input for {key}')
            time.sleep(2)
        with np.load(folder / 'scene.npz') as z:
            bands = {k: z[k] for k in ref.ASSETS}
        if ref.bands_hash(bands) != prediction['bands_sha256']:
            raise ValueError(f'{key}: raw image mismatch')
        with np.load(source) as z:
            if str(z['protocol']) != PROTOCOL or str(z['key']) != key:
                raise ValueError(f'{key}: unexpected crop layer')
            crop = z['cdl']
        valid = np.isin(bands['SCL'], ref.KEEP_SCL)
        for k in ref.ASSETS:
            if k != 'SCL':
                valid &= bands[k] > 0
        target, bg = ref.crop_classes(crop, valid, 3)
        ref.preview(folder / 'classes.png', bands, target, bg)
        selected = target | bg
        dest = DATA / 'fields' / f'{key}.npz'
        np.savez_compressed(dest, crop=crop, valid=valid, target=target, background=bg,
                            **{k: pack(bands[k][selected]) for k in BANDS})
        info.update(sha256=digest(dest), target=int(target.sum()), background=int(bg.sum()),
                    valid=int(valid.sum()), masks_sha256=ref.masks_hash(target, bg))
        if min(info['target'], info['background']) < 500:
            info['reason'] = 'Too few class pixels'
        print(key, info['target'], info['background'], info.get('reason', 'OK'), flush=True)
    write_json(OUT / 'inputs.json', dict(predictions_sha256=digest(OUT / 'predictions.json'), frames=manifest))


def score_rows() -> list[dict]:
    from cctti_clay import clay_sites
    predictions = decisions()
    inputs = read_json(OUT / 'inputs.json')
    sources = read_json(OUT / 'crop-sources.json')
    if (inputs['predictions_sha256'] != digest(OUT / 'predictions.json')
            or set(predictions) != set(inputs['frames'])):
        raise ValueError('Frozen decisions differ from those used in preparation')
    clay = clay_sites()
    rows = []
    for key, m in predictions.items():
        meta = inputs['frames'][key]
        row = {k: m.get(k) for k in ('code', 'site', 'year', 'sample', 'fraction',
                                      'positive_bsi', 'green_share', 'high')}
        soil = clay[m['code']]
        row.update(clay_pct=soil['clay_pct'], clay_coverage=soil['coverage'],
                   date=ref.pass_of(m['ids'][0])[1] if 'ids' in m else None,
                   target=None, background=None, ndvi=None, adjusted=None, delta=None,
                   chosen=None, vs_ndvi=None, vs_adjusted=None, result=meta.get('reason'))
        rows.append(row)
        if 'reason' in m:
            if m['reason'] != row['result']:
                raise ValueError(f'{key}: changed exclusion')
            continue
        path = DATA / 'fields' / f'{key}.npz'
        if digest(path) != meta['sha256']:
            raise ValueError(f'{key}: field checksum mismatch')
        with np.load(path) as z:
            crop = z['crop']
            if hashlib.sha256(crop.astype('<i2').tobytes()).hexdigest() != sources[key]['grid_sha256']:
                raise ValueError(f'{key}: annual crop grid changed')
            target, bg = ref.crop_classes(crop, z['valid'], 3)
            if (not np.array_equal(target, z['target']) or not np.array_equal(bg, z['background'])
                    or ref.masks_hash(target, bg) != meta['masks_sha256']
                    or z['valid'].sum() != meta['valid']):
                raise ValueError(f'{key}: class mismatch')
            b = {k: z[k].astype('float32') / 10000 for k in BANDS}
        row.update(target=int(target.sum()), background=int(bg.sum()))
        if row['target'] != meta['target'] or row['background'] != meta['background']:
            raise ValueError(f'{key}: wrong class sizes')
        if min(row['target'], row['background']) < 500:
            if row['result'] != 'Too few class pixels':
                raise ValueError(f'{key}: missing size exclusion')
            continue
        if row['result']:
            raise ValueError(f'{key}: spurious exclusion')
        a, b_score = transfer.paired(b, target[target | bg])
        chosen = b_score if row['high'] else a
        row.update(ndvi=a, adjusted=b_score, delta=b_score - a, chosen=chosen,
                   vs_ndvi=chosen - a, vs_adjusted=chosen - b_score, result=ref.result(b_score, a))
    return rows


def correlation(x, y) -> float | None:
    from scipy.stats import spearmanr
    if len(set(x)) < 2 or len(set(y)) < 2:
        return None
    return float(spearmanr(x, y).statistic)


def group(rows: list[dict]) -> dict:
    if not rows:
        return dict(n=0)
    delta = np.array([r['delta'] for r in rows])
    wins, losses = int((delta > .01).sum()), int((delta < -.01).sum())
    return dict(n=len(rows), mean=float(delta.mean()), median=float(np.median(delta)),
                positive=int((delta > 0).sum()), negative=int((delta < 0).sum()),
                wins=wins, ties=len(rows) - wins - losses, losses=losses)


def annual(rows: list[dict]) -> dict:
    gain = [r['delta'] for r in rows]
    high = group([r for r in rows if r['high']])
    low = group([r for r in rows if not r['high']])
    associations = {name: correlation([r[name] for r in rows], gain)
                    for name in ('fraction', 'positive_bsi', 'green_share')}
    metrics = {k: float(np.mean([r[k] for r in rows])) for k in
               ('ndvi', 'adjusted', 'chosen', 'vs_ndvi', 'vs_adjusted')}
    best = float(np.mean([max(r['ndvi'], r['adjusted']) for r in rows]))
    return dict(n=len(rows), high=high, low=low, spearman=associations,
                contrast=high['mean'] - low['mean'] if high['n'] and low['n'] else None,
                hindsight_best=best, **metrics)


def pooled(rows: list[dict]) -> dict:
    """Resample locations once per draw, keeping their two observations together."""
    codes = sorted({r['code'] for r in rows})
    n = len(codes)
    delta = np.full((2, n), np.nan)
    high = np.zeros((2, n), dtype=bool)
    for r in rows:
        idx = YEARS.index(r['year']), codes.index(r['code'])
        if np.isfinite(delta[idx]):
            raise ValueError('Repeated site within a year')
        delta[idx], high[idx] = r['delta'], r['high']

    def effects(draws):
        d, h = delta[:, draws], high[:, draws]
        valid = np.isfinite(d)
        def avg(mask, values=d):
            num = np.where(mask, values, 0.).sum(axis=-1)
            den = mask.sum(axis=-1)
            return np.divide(num, den, out=np.full_like(num, np.nan), where=den > 0)
        hi, lo = avg(valid & h), avg(valid & ~h)
        chosen = np.where(h, d, 0.)
        return dict(high=hi.mean(axis=0), low=lo.mean(axis=0), contrast=(hi - lo).mean(axis=0),
                    always_adjusted_vs_ndvi=avg(valid).mean(axis=0),
                    vs_ndvi=avg(valid, chosen).mean(axis=0),
                    vs_adjusted=avg(valid, chosen - d).mean(axis=0))

    ids = np.arange(n)
    point = effects(ids[None, :])
    boot = effects(np.random.default_rng(20261220).integers(0, n, (20000, n)))
    loo = effects(np.array([np.delete(ids, i) for i in ids]))
    result = dict(locations=n)
    for k, v in point.items():
        values = boot[k][np.isfinite(boot[k])]
        omit = loo[k][np.isfinite(loo[k])]
        result[k] = dict(mean=float(v[0]) if np.isfinite(v[0]) else None, replicates=len(values),
                         interval=np.percentile(values, [2.5, 97.5]).tolist() if len(values) else None,
                         leave_one_out=[float(omit.min()), float(omit.max())] if len(omit) else None)
    return result


def soil_diagnostic(rows: list[dict], clay: dict) -> dict:
    mapped = {k: v['clay_pct'] for k, v in clay.items() if v['clay_pct'] is not None and v['coverage'] >= .5}
    if not mapped:
        return dict(locations=0)
    cutoff = float(np.median(list(mapped.values())))
    used = sorted({r['code'] for r in rows} & set(mapped))
    sites_mean = [float(np.mean([r['delta'] for r in rows if r['code'] == code])) for code in used]
    strata = {}
    for upper in (False, True):
        subset = [r for r in rows if r['code'] in mapped and (mapped[r['code']] >= cutoff) == upper]
        strata['higher_clay' if upper else 'lower_clay'] = {
            'high' if high else 'low': group([r for r in subset if r['high'] == high]) for high in (True, False)}
    return dict(locations=len(used), split_pct=cutoff, spearman=correlation([mapped[k] for k in used], sites_mean),
                strata=strata)


def within_site(rows: list[dict]) -> dict:
    """Post-protocol check for confounding by persistent differences between locations."""
    index = {(r['year'], r['code']): r for r in rows}
    sites_both = sorted(set.intersection(*[{r['code'] for r in rows if r['year'] == y} for y in YEARS]))
    change, gain_change, flips = [], [], []
    for code in sites_both:
        a, b = [index[y, code] for y in YEARS]
        change.append(b['fraction'] - a['fraction'])
        gain_change.append(b['delta'] - a['delta'])
        if a['high'] != b['high']:
            flips.append(gain_change[-1] if b['high'] else -gain_change[-1])
    return dict(sites=len(change), spearman=correlation(change, gain_change),
                same_direction=sum(x * y > 0 for x, y in zip(change, gain_change)),
                switched=len(flips), switched_high_gain_larger=sum(d > 0 for d in flips))


def summarize(rows: list[dict], clay: dict) -> dict:
    keep = [r for r in rows if r['delta'] is not None]
    if any(sum(r['year'] == y for r in keep) < 2 for y in YEARS):
        return dict(verdict='insufficient observations')
    yearly = {str(y): annual([r for r in keep if r['year'] == y]) for y in YEARS}
    joint = pooled(keep)
    enough = all(min(a['high']['n'], a['low']['n']) >= 5 for a in yearly.values())
    def supported(effect):
        return joint[effect]['interval'][0] > 0 and all(a[effect] > 0 for a in yearly.values())
    verdict = dict(adequate_samples=enough,
                   predictive_enrichment=supported('contrast') if enough else None,
                   practical_high=all(3 * a['high']['wins'] >= 2 * a['high']['n']
                                      for a in yearly.values()) if enough else None,
                   recommend_switch=all(supported(k) for k in ('vs_ndvi', 'vs_adjusted')) if enough else None)
    return dict(annual=yearly, pooled=joint, verdict=verdict, clay=soil_diagnostic(keep, clay),
                exploratory_within_site=within_site(keep))


def report(out: Path) -> None:
    from cctti_clay import clay_sites
    from plot_cctti_conditions import render
    transfer.controls()
    rows = score_rows()
    stats = summarize(rows, clay_sites())
    if 'annual' in stats:
        clean = [r for r in rows if r['delta'] is not None and (r['year'], r['code']) != (2020, 'FIN')]
        stats['exploratory_without_bucyrus_2020'] = pooled(clean)
    out.mkdir(exist_ok=True, parents=True)
    csv_table(out / 'scores.csv', rows)
    write_json(out / 'summary.json', stats)
    if 'annual' in stats:
        (out / 'conditions.svg').write_text(render(rows, CUTOFF))
    print(json.dumps(stats, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['scene', 'cdl', 'predict', 'prepare', 'score'])
    parser.add_argument('--cache', type=Path)
    parser.add_argument('--out', type=Path, default=OUT)
    parser.add_argument('--workers', type=int, default=4)
    parser.add_argument('--wait-seconds', type=int, default=0, help='Wait for pending crop downloads in prepare')
    args = parser.parse_args()
    if args.action != 'score' and not args.cache:
        parser.error('Set --cache for data preparation')
    if args.action in ('scene', 'cdl'):
        fetch(args.cache, args.action, args.workers)
    elif args.action == 'predict':
        predict(args.cache)
    elif args.action == 'prepare':
        prepare(args.cache, args.wait_seconds)
    else:
        report(args.out)


if __name__ == '__main__':
    main()
