"""Frozen geographic test of simplified CCTTI, SAVI, MSAVI2 and NDVI."""
from __future__ import annotations

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

import numpy as np

import cctti_cdl_mirror as mirror
import cctti_conditions as prior
import cctti_transfer as transfer
import score_reference_maps as ref

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/evidence/cctti-rivals'
DATA = ROOT / 'evidence/cctti-rivals'
PROTOCOL = 'ad6b8ad34637d587abf4df5d344100c37afd8ad9daa8da8b64dc566ca7d255f7'
YEARS = (2020, 2021)
RIVALS = ('savi', 'msavi2', 'ndvi')


def practical_result(delta: float) -> str:
    """The two endpoints are ties, allowing for roundoff in AUC subtraction."""
    if abs(delta) <= .01 + np.finfo(float).eps:
        return 'ties'
    return 'wins' if delta > 0 else 'losses'


def frames() -> dict[str, dict]:
    p = OUT / 'protocol.md'
    if prior.digest(p) != PROTOCOL:
        raise ValueError('Frozen trial plan changed')
    plans = {}
    for line in p.read_text().splitlines():
        if not line.startswith('| ') or line.startswith('| Key'):
            continue
        key, name, lat, lon, start, end = [v.strip() for v in line.strip('|').split('|')]
        for y in YEARS:
            plans[f'{y}-{key}'] = dict(site=name, code=key, lat=float(lat), lon=float(lon), year=y,
                                      window=[f'{y}-{start}', f'{y}-{end}'])
    if len(plans) != 48:
        raise ValueError('Incomplete site list')
    return dict(sorted(plans.items()))


def download(cache: Path, layer: str) -> None:
    specs = frames()
    if layer == 'cdl':
        # Use the same Planetary Computer source at every site. Verify the
        # coastal chip against an independent delivery of the same USDA map.
        for year in YEARS:
            key = f'{year}-CAM'
            if not prior.fetch_one((key, specs[key], cache, 'cdl'), protocol=PROTOCOL):
                raise RuntimeError(f'{key}: missing CropScape layer')
            direct, = (cache / key).glob('cdl_*.tif')
            mirror.fetch(cache, year, specs, PROTOCOL, {key: direct})
        return
    from cctti_ranges import open_band
    transfer.configure_remote()
    with ThreadPoolExecutor(max_workers=6) as pool:
        done = list(pool.map(partial(prior.fetch_one, protocol=PROTOCOL, opener=open_band),
                             [(key, spec, cache, 'scene') for key, spec in specs.items()]))
    if not all(done):
        raise RuntimeError(f'{done.count(False)} unresolved retrievals. Resume with the same cache.')


def formulas(b: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Use unitless surface reflectance. Constants 0.5 and 1 are not DN units."""
    if set(b) != set(transfer.BANDS) or len({v.shape for v in b.values()}) != 1:
        raise ValueError('Expected four aligned bands')
    if any(not np.isfinite(v).all() or (v <= 0).any() or v.dtype != np.float32 for v in b.values()):
        raise ValueError('Expected finite positive float32 reflectances')
    blue, red, nir, swir = (b[k] for k in ('B02', 'B04', 'B08', 'B11'))
    variants = dict(transfer.variants('cctti', b))
    savi = 1.5 * (nir - red) / (nir + red + .5)
    u = 2 * nir + 1
    msavi2 = (u - np.sqrt(u * u - 8 * (nir - red))) / 2
    ndvi0 = (nir - red) / (nir + red)
    a, c = swir + red, nir + blue
    simple0 = ndvi0 * (1 - np.maximum(0, (a - c) / (a + c)))
    return dict(simple=variants['soil adjustment alone'], savi=savi, msavi2=msavi2,
                ndvi=variants['baseline'], simple0=simple0, ndvi0=ndvi0)


def mask_for(b: dict) -> np.ndarray:
    valid = np.isin(b['SCL'], ref.KEEP_SCL)
    for key in ref.ASSETS:
        if key != 'SCL':
            valid &= b[key] > 0
    return valid


def check_passes(key: str, record: dict) -> None:
    """Only the first qualifying pass may supply the pixels for a frame."""
    history = record['passes']
    if not history:
        raise ValueError(f'{key}: missing scene search history')
    seen = set()
    for p in history:
        if not p['ids'] or not 0 <= p['kept'] <= p['coverage'] <= 1:
            raise ValueError(f'{key}: invalid scene audit')
        group, = {ref.pass_of(i) for i in p['ids']}
        date = group[1]
        start, end = record['window']
        if group in seen or not start.replace('-', '') <= date <= end.replace('-', ''):
            raise ValueError(f'{key}: repeated or out-of-window pass')
        seen.add(group)
    passed = [p for p in history if p['coverage'] >= .99 and p['kept'] >= .80]
    if 'ids' not in record:
        if passed or record.get('reason') != 'No qualifying scene':
            raise ValueError(f'{key}: invalid scene exclusion')
    elif (not record['ids'] or passed != history[-1:] or
          not set(record['ids']) <= set(passed[0]['ids'])):
        raise ValueError(f'{key}: invalid scene selection')


def prepare(cache: Path) -> None:
    """Extract lossless observations, preserving the scene screen and the crop sources."""
    DATA.mkdir(exist_ok=True, parents=True)
    manifest = {}
    for key, spec in frames().items():
        folder = cache / key
        crs, bounds, _ = ref.frame_for(None, (spec['lat'], spec['lon']))
        info = dict(**spec, crs=crs, bounds=bounds)
        manifest[key] = info
        with np.load(folder / 'native.npz') as z:
            if str(z['protocol']) != PROTOCOL or str(z['key']) != key:
                raise ValueError(f'{key}: unexpected crop grid')
            crop = z['cdl'].astype('<i2')
            info['crop_source'] = z['ids'].tolist()
            info['crop_sha256'] = hashlib.sha256(crop.tobytes()).hexdigest()
        if spec['code'] == 'CAM':
            with np.load(folder / 'cdl.npz') as direct:
                if str(direct['key']) != key or not np.array_equal(crop, direct['cdl']):
                    raise ValueError(f'{key}: annual crop map mismatch')
            info['checked_against'] = next(folder.glob('cdl_*.tif')).name
        with np.load(folder / 'scene.npz') as z:
            if str(z['protocol']) != PROTOCOL or str(z['key']) != key:
                raise ValueError(f'{key}: unexpected image')
            info['passes'] = json.loads(str(z['audit']))
            if not info['passes']:
                raise ValueError(f'{key}: missing scene search history')
            if 'exclusion' in z:
                info['reason'] = str(z['exclusion'])
                print(key, info['reason'], flush=True)
                continue
            bands = {k: z[k] for k in ref.ASSETS}
            info.update(ids=z['ids'].tolist(), bands_sha256=ref.bands_hash(bands))
        valid = mask_for(bands)
        target, background = ref.crop_classes(crop, valid, 3)
        keep = target | background
        ref.preview(folder / 'classes.png', bands, target, background)
        packed = {k: prior.pack(bands[k][keep]) for k in transfer.BANDS}
        sample = valid[2::5, 2::5] & (bands['SCL'][2::5, 2::5] != 6)
        blue = prior.pack(bands['B02'][2::5, 2::5][sample])
        dest = DATA / f'{key}.npz'
        np.savez_compressed(dest, **packed, crop=crop, valid=valid, blue_land=blue)
        info.update(sha256=prior.digest(dest), masks_sha256=ref.masks_hash(target, background),
                    target=int(target.sum()), background=int(background.sum()), land=int(blue.size),
                    bright=int((blue > 2000).sum()))
        if min(info['target'], info['background']) < 500:
            info['reason'] = 'Too few class pixels'
        print(key, info['target'], info['background'], info.get('reason', 'OK'), flush=True)
    prior.write_json(OUT / 'scenes.json', manifest)


def score_rows() -> list[dict]:
    inventory = prior.read_json(OUT / 'scenes.json')
    if set(inventory) != set(frames()):
        raise ValueError('Incomplete inventory')
    rows = []
    for key, spec in frames().items():
        m = inventory[key]
        if any(m[k] != v for k, v in spec.items()):
            raise ValueError(f'{key}: site changed')
        row = dict(code=spec['code'], site=spec['site'], year=spec['year'], date=None, target=None,
                   background=None, bright_share=None, exclusion=m.get('reason'),
                   simple=None, savi=None, msavi2=None, ndvi=None, simple0=None, ndvi0=None)
        for rival in RIVALS:
            row['vs_' + rival] = row['result_' + rival] = None
        rows.append(row)
        check_passes(key, m)
        if 'ids' not in m:
            continue
        (_, date), = {ref.pass_of(i) for i in m['ids']}
        path = DATA / f'{key}.npz'
        if prior.digest(path) != m['sha256']:
            raise ValueError(f'{key}: observations changed')
        with np.load(path) as z:
            crop = z['crop']
            if hashlib.sha256(crop.tobytes()).hexdigest() != m['crop_sha256']:
                raise ValueError(f'{key}: crop grid changed')
            t, bg = ref.crop_classes(crop, z['valid'], 3)
            if (ref.masks_hash(t, bg) != m['masks_sha256'] or t.sum() != m['target']
                    or bg.sum() != m['background'] or (t & bg).any()):
                raise ValueError(f'{key}: class mismatch')
            blue = z['blue_land']
            if not blue.size or blue.size != m['land'] or (blue > 2000).sum() != m['bright']:
                raise ValueError(f'{key}: wrong brightness sample')
            row.update(date=date, target=m['target'], background=m['background'],
                       bright_share=m['bright'] / m['land'])
            if min(m['target'], m['background']) < 500:
                if row['exclusion'] != 'Too few class pixels':
                    raise ValueError(f'{key}: missing pixel exclusion')
                continue
            if row['exclusion']:
                raise ValueError(f'{key}: unsupported exclusion')
            b = {k: z[k].astype('float32') / 10000 for k in transfer.BANDS}
        labels = t[t | bg]
        for name, values in formulas(b).items():
            if values.shape != labels.shape or not np.isfinite(values).all():
                raise ValueError(f'{key}: mismatched sample')
            row[name] = ref.auc(values[labels], values[~labels])
        for rival in RIVALS:
            row['vs_' + rival] = row['simple'] - row[rival]
            row['result_' + rival] = practical_result(row['vs_' + rival])
    return rows


def compare(rows: list[dict], rival: str, stabilized: bool = True) -> dict:
    """Paired site differences, with the same location draw in each spring."""
    candidate = 'simple' if stabilized else 'simple0'
    standard = 'ndvi0' if rival == 'ndvi' and not stabilized else rival
    codes = sorted({r['code'] for r in rows})
    n = len(codes)
    annual = {}
    differences = np.full((len(YEARS), n), np.nan)
    for i, year in enumerate(YEARS):
        yr = [r for r in rows if r['year'] == year]
        if not yr:
            return {'direction': 'insufficient', 'practical': 'insufficient'}
        for r in yr:
            j = codes.index(r['code'])
            if np.isfinite(differences[i, j]):
                raise ValueError('Repeated location in one year')
            differences[i, j] = r[candidate] - r[standard]
        delta = differences[i, np.isfinite(differences[i])]
        outcomes = [practical_result(x) for x in delta]
        stats = dict(n=len(yr), mean=float(delta.mean()), median=float(np.median(delta)),
                     positive=int((delta > 0).sum()), negative=int((delta < 0).sum()),
                     wins=outcomes.count('wins'), losses=outcomes.count('losses'), ties=outcomes.count('ties'))
        stats['candidate_auc'] = float(np.mean([r[candidate] for r in yr]))
        stats['rival_auc'] = float(np.mean([r[standard] for r in yr]))
        annual[str(year)] = stats
    annual_values = list(annual.values())
    enough = min(a['n'] for a in annual_values) >= 12

    def statistic(indices: np.ndarray) -> np.ndarray:
        draws = differences[:, indices]
        counts = np.isfinite(draws).sum(axis=-1)
        means = np.divide(np.nansum(draws, axis=-1), counts,
                          out=np.full(counts.shape, np.nan), where=counts > 0)
        return np.mean(means, axis=0)

    ids = np.arange(n)
    base = float(statistic(ids[None, :])[0])
    samples = statistic(np.random.default_rng(20261220).integers(0, n, (20000, n)))
    samples = samples[np.isfinite(samples)]
    tail = 2.5 if rival == 'ndvi' else 1.25
    lo, hi = np.percentile(samples, [tail, 100 - tail])
    loo = statistic(np.array([np.delete(ids, i) for i in ids]))
    left = {code: float(effect) for code, effect in zip(codes, loo) if np.isfinite(effect)}
    direction = 'unresolved'
    practical = 'neither'
    if not enough:
        direction = practical = 'insufficient'
    else:
        if lo > 0 and all(a['mean'] > 0 for a in annual_values):
            direction = candidate
        elif hi < 0 and all(a['mean'] < 0 for a in annual_values):
            direction = standard
        if all(a['wins'] * 3 >= a['n'] * 2 for a in annual_values):
            practical = candidate
        elif all(a['losses'] * 3 >= a['n'] * 2 for a in annual_values):
            practical = standard
    return dict(annual=annual, locations=n, paired_locations=int(np.isfinite(differences).all(axis=0).sum()),
                candidate_auc=float(np.mean([a['candidate_auc'] for a in annual_values])),
                rival_auc=float(np.mean([a['rival_auc'] for a in annual_values])),
                mean=base, confidence_pct=100 - 2 * tail, interval=[float(lo), float(hi)],
                replicates=len(samples), leave_one_out=[min(left.values()), max(left.values())] if left else None,
                direction=direction, practical=practical)


def summary(rows: list[dict]) -> dict:
    scored = [r for r in rows if r['exclusion'] is None]
    filtered = [r for r in scored if r['bright_share'] <= .05]
    return dict(eligible=len(scored), locations=len({r['code'] for r in scored}),
                excluded=[f"{r['year']}-{r['code']}" for r in rows if r['exclusion']],
                main={k: compare(scored, k) for k in RIVALS},
                flagged=[f"{r['year']}-{r['code']}" for r in scored if r['bright_share'] > .05],
                brightness_check={k: compare(filtered, k) for k in RIVALS},
                no_epsilon={k: compare(scored, k, False) for k in RIVALS})


def report(out: Path) -> None:
    from plot_cctti_rivals import render

    transfer.controls()
    rows = score_rows()
    stats = summary(rows)
    out.mkdir(exist_ok=True, parents=True)
    prior.csv_table(out / 'scores.csv', rows)
    prior.write_json(out / 'summary.json', stats)
    if all('interval' in v for v in stats['main'].values()):
        (out / 'differences.svg').write_text(render(rows, frames(), stats))
    print(stats['eligible'], 'scored;', stats['excluded'], 'excluded;', stats['flagged'], 'bright')
    for name, result in stats['main'].items():
        print(name, result)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['scene', 'cdl', 'prepare', 'score'])
    parser.add_argument('--cache', type=Path)
    parser.add_argument('--out', type=Path, default=OUT)
    args = parser.parse_args()
    if args.action == 'score':
        report(args.out)
    elif not args.cache:
        parser.error('Set --cache for acquisition or preparation')
    elif args.action == 'prepare':
        prepare(args.cache)
    else:
        download(args.cache, args.action)


if __name__ == '__main__':
    main()
