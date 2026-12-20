"""Prospective CCTTI transfer study. Fetch once, then score from retained observations offline."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor
from html import escape
from pathlib import Path

import numpy as np

import score_reference_maps as ref
from replay_atlas import variants

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/evidence/cctti-transfer'
DATA = ROOT / 'evidence/cctti-transfer'
PROTOCOL = 'cc6e865e79320915d8ead9b400f0bee7f101f5f54e49fd3168c1b786ab764207'
YEARS = (2022, 2023)
BANDS = ('B02', 'B04', 'B08', 'B11')


def sites() -> dict[str, dict]:
    p = OUT / 'protocol.md'
    if hashlib.sha256(p.read_bytes()).hexdigest() != PROTOCOL:
        raise ValueError('Frozen protocol changed')
    specs = {}
    for line in p.read_text().splitlines():
        if not line.startswith('| ') or line.startswith('| Region'):
            continue
        region, lat, lon, start, end = [v.strip() for v in line.strip('|').split('|')]
        for year in YEARS:
            specs[f'{year}-{region[-2:]}'] = dict(site=region, year=year, lat=float(lat), lon=float(lon),
                                                 window=[f'{year}-{start}', f'{year}-{end}'])
    if len(specs) != 24:
        raise ValueError('Expected 24 site-years')
    return specs


def fetch_one(task: tuple) -> bool:
    name, spec, cache, layer = task
    folder = cache / name
    folder.mkdir(exist_ok=True, parents=True)
    crs, bounds, box = ref.frame_for(None, (spec['lat'], spec['lon']))
    path = folder / f'{layer}.npz'
    if path.exists():
        return True
    started = time.monotonic()
    for attempt in range(3):
        try:
            if layer == 'cdl':
                values = dict(cdl=ref.crop_map(crs, bounds, spec['year'], folder))
            else:
                try:
                    bands, ids, rejected = ref.pick_scene(tuple(spec['window']), crs, bounds, box)
                    values = dict(**bands, ids=ids, rejected=rejected)
                except RuntimeError as exc:
                    if 'no scene in' not in str(exc):
                        raise
                    values = dict(exclusion='No qualifying scene')
            tmp = path.with_suffix('.part.npz')
            np.savez_compressed(tmp, **values, protocol=PROTOCOL)
            tmp.replace(path)
            print(name, layer, values.get('ids', values.get('exclusion', 'OK')), round(time.monotonic() - started), flush=True)
            return True
        except Exception as exc:
            print(name, layer, type(exc).__name__, str(exc).split('?')[0][:220], flush=True)
            if attempt < 2:
                time.sleep(3 * (attempt + 1))
    return False


def configure_remote() -> None:
    os.environ.update(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', AWS_NO_SIGN_REQUEST='YES',
                      GDAL_HTTP_MAX_RETRY='2', GDAL_HTTP_TIMEOUT='45', CPL_VSIL_CURL_USE_HEAD='NO')


def recheck_exclusions() -> None:
    """Repeat only the scene screen for absent frames. Never substitute a later result."""
    configure_remote()
    manifest = json.loads((OUT / 'scenes.json').read_text())
    checks = {}
    for name, spec in sites().items():
        if manifest[name].get('reason') != 'No qualifying scene':
            continue
        passes = []
        frame = ref.frame_for(None, (spec['lat'], spec['lon']))
        try:
            ref.pick_scene(tuple(spec['window']), *frame, audit=passes)
        except RuntimeError as exc:
            if 'no scene in' not in str(exc) or not passes:
                raise
        else:
            raise ValueError(f'{name}: exclusion did not reproduce')
        checks[name] = passes
    (OUT / 'exclusions.json').write_text(json.dumps(checks, indent=2) + '\n')


def fetch(cache: Path, layer: str, workers: int) -> None:
    configure_remote()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        results = list(pool.map(fetch_one, [(n, s, cache, layer) for n, s in sorted(sites().items())]))
    if not all(results):
        raise RuntimeError(f'{results.count(False)} downloads failed. Retry to resume.')


def paired(bands: dict[str, np.ndarray], labels: np.ndarray) -> tuple[float, float]:
    """Original diagnostic intervention. Suppression or a negative score never removes a row."""
    if labels.dtype != bool or labels.ndim != 1 or not 0 < labels.sum() < len(labels):
        raise ValueError('Expected two paired classes')
    if any(a.shape != labels.shape or not np.isfinite(a).all() for a in bands.values()):
        raise ValueError('Missing or misaligned observation')
    scores = dict(variants('cctti', bands))

    def measure(key: str) -> float:
        return ref.auc(scores[key][labels], scores[key][~labels])

    return measure('baseline'), measure('soil adjustment alone')


def controls() -> None:
    source = ROOT / 'evidence/replay'
    with (ROOT / 'docs/evidence/experiment-2.csv').open() as f:
        rows = [r for r in csv.DictReader(f) if r['record'] == 'CCTTI']
    for n, (site, _, _) in enumerate(ref.SITES['cctti']):
        name = f'cctti-{n}.npz'
        with np.load(source / 'bands' / name) as d, np.load(source / 'masks' / name) as m:
            data = {k: d[k].astype('float32') / 10000 for k in BANDS}
            y = m['target'][m['target'] | m['background']]
        scores = paired(data, y)
        for key, actual in zip(('baseline', 'soil adjustment alone'), scores):
            expected, = [float(r['value']) for r in rows if r['site'] == site and r['stage'] == key]
            if abs(actual - expected) > 5.01e-10:
                raise ValueError(f'{site}: failed historical {key} control')


def materialize(cache: Path) -> None:
    DATA.mkdir(exist_ok=True, parents=True)
    manifest = {}
    for name, spec in sorted(sites().items()):
        folder = cache / name
        crs, bounds, _ = ref.frame_for(None, (spec['lat'], spec['lon']))
        info = dict(**spec, crs=crs, bounds=bounds)
        manifest[name] = info
        with np.load(folder / 'scene.npz') as z:
            if str(z['protocol']) != PROTOCOL:
                raise ValueError('Stale scene')
            if 'exclusion' in z:
                info['reason'] = str(z['exclusion'])
                continue
            info.update(ids=z['ids'].tolist(), rejected=z['rejected'].tolist())
            b = {k: z[k] for k in ref.ASSETS}
        with np.load(folder / 'cdl.npz') as z:
            if str(z['protocol']) != PROTOCOL:
                raise ValueError('Stale crop layer')
            cdl = z['cdl']
        valid = np.isin(b['SCL'], ref.KEEP_SCL) & np.all([v > 0 for k, v in b.items() if k != 'SCL'], axis=0)
        target, bg = ref.crop_classes(cdl, valid, 3)
        keep = target | bg
        ref.preview(folder / 'classes.png', b, target, bg)
        info.update(target=int(target.sum()), background=int(bg.sum()), valid=int(valid.sum()),
                    bands_sha256=ref.bands_hash(b), cdl_sha256=hashlib.sha256(cdl.tobytes()).hexdigest(),
                    masks_sha256=ref.masks_hash(target, bg))
        data = {}
        for k in BANDS:
            values = b[k][keep]
            packed = np.rint(values * 10000).astype('<u2')
            if not np.array_equal(packed.astype('float32') / 10000, values):
                raise ValueError(f'Lossy conversion: {name} {k}')
            data[k] = packed
        dest = DATA / f'{name}.npz'
        np.savez_compressed(dest, **data, target=target, background=bg, crop=cdl.astype('uint16'), valid=valid)
        info['sha256'] = hashlib.sha256(dest.read_bytes()).hexdigest()
    (OUT / 'scenes.json').write_text(json.dumps(manifest, indent=2) + '\n')


def summary(delta: list[float]) -> dict:
    n = len(delta)
    if n < 2:
        return dict(n=n, verdict='insufficient')
    d = np.array(delta)
    rng = np.random.default_rng(20261220)
    means = rng.choice(d, size=(20000, n)).mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    loo = (d.sum() - d) / (n - 1)
    wins, losses = int((d > .01).sum()), int((d < -.01).sum())
    return dict(n=n, mean=float(d.mean()), median=float(np.median(d)), positive=int((d > 0).sum()),
                negative=int((d < 0).sum()), interval=[float(lo), float(hi)],
                leave_one_out=[float(loo.min()), float(loo.max())], wins=wins, losses=losses,
                ties=n - wins - losses, clear_advantage=bool(lo > 0) if n >= 6 else None,
                practical_gain=(3 * wins >= 2 * n) if n >= 6 else None)


def score_rows() -> list[dict]:
    manifest = json.loads((OUT / 'scenes.json').read_text())
    excluded = json.loads((OUT / 'exclusions.json').read_text())
    specs = sites()
    if set(manifest) != set(specs) or set(excluded) != {k for k, m in manifest.items() if 'reason' in m}:
        raise ValueError('Incomplete trial')
    rows = []
    for name, spec in sorted(specs.items()):
        meta = manifest[name]
        if any(meta[k] != v for k, v in spec.items()):
            raise ValueError('Study site mismatch')
        row = dict(site=spec['site'], year=spec['year'], date='', target='', background='',
                   ndvi='', adjusted='', delta='', result=meta.get('reason', ''))
        rows.append(row)
        if row['result']:
            if not excluded[name] or any(p['coverage'] >= .99 and p['kept'] >= .80 for p in excluded[name]):
                raise ValueError(f'{name}: unverified exclusion')
            continue
        path = DATA / f'{name}.npz'
        if hashlib.sha256(path.read_bytes()).hexdigest() != meta['sha256']:
            raise ValueError(f'{name}: input mismatch')
        with np.load(path) as z:
            bands = {k: z[k].astype('float32') / 10000 for k in BANDS}
            crop, valid = z['crop'], z['valid']
            if hashlib.sha256(crop.astype('<i2').tobytes()).hexdigest() != meta['cdl_sha256']:
                raise ValueError(f'{name}: crop layer mismatch')
            target, bg = ref.crop_classes(crop, valid, 3)
            if not np.array_equal(target, z['target']) or not np.array_equal(bg, z['background']):
                raise ValueError('Class mask mismatch')
        if (ref.masks_hash(target, bg) != meta['masks_sha256'] or valid.sum() != meta['valid']
                or target.sum() != meta['target'] or bg.sum() != meta['background']):
            raise ValueError(f'{name}: membership mismatch')
        (_, date), = {ref.pass_of(i) for i in meta['ids']}
        if not spec['window'][0].replace('-', '') <= date <= spec['window'][1].replace('-', ''):
            raise ValueError(f'{name}: date outside protocol')
        row.update(date=date, target=int(target.sum()), background=int(bg.sum()))
        if min(row['target'], row['background']) < 500:
            row['result'] = 'too few pixels'
        else:
            a, b = paired(bands, target[target | bg])
            row.update(ndvi=a, adjusted=b, delta=b - a, result=ref.result(b, a))
    return rows


def comparison_plot(rows: list[dict]) -> str:
    """Display the same sites on a shared scale. Missing observations stay blank."""
    data = {(r['site'], r['year']): r['delta'] for r in rows}
    names = sorted({r['site'] for r in rows}, key=lambda k: data[k, YEARS[0]] or -1, reverse=True)
    colors = ('#005c67', '#9d4817')
    p = ['<svg xmlns="http://www.w3.org/2000/svg" width="990" height="624" viewBox="0 0 990 624"',
         ' font-family="Arial, sans-serif" font-size="15" fill="#193142" role="img" aria-labelledby="title desc">',
         '<title id="title">Change in AUC after adding the soil adjustment to NDVI</title>',
         '<desc id="desc">Differences by site for spring 2022 and spring 2023. The shaded region marks ties.</desc>',
         '<rect width="990" height="624" fill="#fff"/>',
         '<text x="24" y="37" font-size="23" font-weight="bold">How much did the soil adjustment change the ranking?</text>',
         '<text x="24" y="65">AUC difference from NDVI   ·   Positive values favor the adjustment. The shaded band marks practical ties.</text>',
         '<rect x="255" y="112" width="244" height="456" fill="#e9eef1"/>']
    for tick in range(-1, 4):
        x = 377 + tick * 122
        color = '#566e7c' if tick == 0 else '#c7d1d7'
        label = f'{tick / 100:+.2f}' if tick else '0'
        p.append(f'<path d="M{x} 112v456" stroke="{color}"/><text x="{x}" y="101" text-anchor="middle">{label}</text>')
    for i, year in enumerate(YEARS):
        p.append(f'<text x="{860 + 100*i}" y="101" text-anchor="end" font-weight="bold" fill="{colors[i]}">{year}</text>')
    for n, site in enumerate(names):
        y = 131 + 38 * n
        p.append(f'<text x="24" y="{y + 5}">{escape(site)}</text><path d="M24 {y + 19}H966" stroke="#dae3e7"/>')
        for i, year in enumerate(YEARS):
            delta = data[site, year]
            label = '—'
            if delta != '':
                x = 377 + 12200 * delta
                yy = y - 5 + 10 * i
                label = f'{delta:+.5f}'
                p.append(f'<path d="M377 {yy}H{x:.2f}" stroke="{colors[i]}" stroke-width="2"/>')
                p.append(f'<circle cx="{x:.2f}" cy="{yy}" r="4" fill="{colors[i]}"/>')
            p.append(f'<text x="{860 + 100*i}" y="{y + 5}" fill="{colors[i]}" text-anchor="end">{label}</text>')
    p.append('<text x="24" y="603">Pendleton had no qualifying 2022 scene. Labels come from annual crop maps, with one image per eligible site and year.</text></svg>')
    return '\n'.join(p) + '\n'


def report(out: Path) -> None:
    rows = score_rows()
    out.mkdir(exist_ok=True, parents=True)
    with (out / 'scores.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    results = {}
    for y in YEARS:
        eligible = [r for r in rows if r['year'] == y and r['delta'] != '']
        results[y] = summary([r['delta'] for r in eligible])
        if eligible:
            for k in ('ndvi', 'adjusted'):
                results[y][k] = float(np.mean([r[k] for r in eligible]))
    rendered = json.dumps(results, indent=2, allow_nan=False)
    (out / 'summary.json').write_text(rendered + '\n')
    (out / 'differences.svg').write_text(comparison_plot(rows))
    print(rendered)


if __name__ == '__main__':
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument('action', choices=['cdl', 'scene', 'prepare', 'score', 'recheck-exclusions'])
    a.add_argument('--cache', type=Path)
    a.add_argument('--out', type=Path, default=OUT, help='Destination for offline score tables')
    a.add_argument('--workers', type=int, default=4)
    args = a.parse_args()
    if args.action in ('scene', 'cdl', 'prepare') and not args.cache:
        a.error('Set --cache for new data')
    if args.action == 'score':
        controls()
        report(args.out)
    elif args.action == 'recheck-exclusions':
        recheck_exclusions()
    elif args.action == 'prepare':
        materialize(args.cache)
    else:
        fetch(args.cache, args.action, args.workers)
