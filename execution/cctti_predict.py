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
NAMES = ('simple', 'ndvi', 'savi', 'msavi2')
ARCHIVE = '225812b19f401162dba6b59908cf25133e16719f64cf87ec8e98068bb3cf9e17'
RETURNS = '0f659ef53cb99c7d8559e6588bd9552a801a8f11da76a4dd48b056ccd85c3269'
HISTORY = '9e25025dab41927c2e323ed564f04e44c7189612fc72ba47048923c38dd016e4'
PAIRS = (('ALT', 'VER'), ('DOV', 'FIN'), ('SAL', 'CAM'), ('WIN', 'PIR'))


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


def history_visits():
    if prior.digest(OUT / 'history-plan.md') != HISTORY:
        raise ValueError('History plan changed')
    sources = {**prior.sites(), **rivals.frames()}
    frames = {}
    for year in (2022, 2023):
        for pair in PAIRS:
            for code in pair:
                s = sources[f'2021-{code}']
                frames[f'{year}-{code}'] = dict(s, year=year, flag=code == pair[0],
                    window=[str(year) + d[4:] for d in s['window']])
    return frames


def download(cache: Path, layer: str, history=False) -> None:
    from cctti_ranges import open_band
    transfer.configure_remote()
    with ThreadPoolExecutor(max_workers=6 if layer == 'scene' else 2) as pool:
        work = [(k, s, cache, layer) for k, s in (history_visits() if history else visits()).items()]
        done = list(pool.map(partial(prior.fetch_one, protocol=HISTORY if history else PLAN,
                                     opener=open_band), work))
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


def load_fields(path, meta):
    if prior.digest(path) != meta['sha256']:
        raise ValueError(f'{path}: field data changed')
    with np.load(path) as z:
        crop, valid = z['crop'], z['valid']
        target, bg = ref.crop_classes(crop, valid, 3)
        if (ref.masks_hash(target, bg) != meta['masks_sha256'] or target.sum() != meta['target']
                or bg.sum() != meta['background'] or (target & bg).any()):
            raise ValueError('Class membership changed')
        values = {k: z[k].astype('float32') / 10000 for k in transfer.BANDS}
    selection = target | bg
    if any(v.shape != (int(selection.sum()),) for v in values.values()):
        raise ValueError('Sample lengths differ')
    return values, target[selection], crop, valid, selection


def aucs(scores, t, bg):
    return {k: ref.auc(scores[k][t], scores[k][bg]) for k in NAMES}


def close_pairs(nd, power, target):
    """Count all pairs within 0.01 NDVI in O(n log n) without a pair matrix."""
    j = np.argsort(nd[~target])
    x = nd[~target][j].astype('float64')
    y = nd[target].astype('float64')
    start = np.searchsorted(x, y - .01)
    stop = np.searchsorted(x, y + .01, side='right')
    prefix = np.r_[0., np.cumsum(power[~target][j], dtype='float64')]
    n = int((stop - start).sum())
    gap = ((stop - start) * power[target] - (prefix[stop] - prefix[start])).sum()
    return dict(close_share=n / (len(x) * len(y)), close_brightness=float(gap / n) if n else None)


def diagnose():
    """Post hoc checks on development and return scenes, separate from prediction."""
    inventory = prior.read_json(rivals.OUT / 'scenes.json')
    returns = locked('return')
    fields = prior.read_json(OUT / 'inputs.json')['frames']
    out = []
    for key, spec in visits((2020, 2021, 2022, 2023)).items():
        if key in returns:
            m = dict(returns[key], **fields[key])
            folder = DATA / 'fields'
        else:
            m, folder = inventory[key], rivals.DATA
        if m.get('reason'):
            continue
        b, t, crop, valid, keep = load_fields(folder / f'{key}.npz', m)
        c = crop[keep]
        scores = rivals.formulas(b)
        a = aucs(scores, t, ~t)
        p = b['B08'] + b['B04']
        row = dict(key=key, site=spec['site'], date=ref.pass_of(m['ids'][0])[1],
                   target=int(t.sum()), background=int((~t).sum()), **a,
                   soil_gain=a['simple']-a['ndvi'], ndvi_vs_savi=a['ndvi']-a['savi'],
                   ndvi_vs_msavi2=a['ndvi']-a['msavi2'],
                   brightness_auc=ref.auc(p[t], p[~t]), **close_pairs(scores['ndvi'], p, t))
        for name, mask in [('winter', t), ('other', ~t)]:
            row[name + '_ndvi'] = float(np.median(scores['ndvi'][mask]))
            row[name + '_brightness'] = float(np.median(p[mask]))
        row['winter_wheat_share'] = float((c[t] == 24).mean())
        for code in (23, 61):
            label = f'vs_{code}'
            row[label + '_n'] = int((c == code).sum())
            row[label + '_share'] = float((c[~t] == code).mean())
            row[label + '_savi'] = row[label + '_msavi2'] = row[label + '_ndvi'] = None
            if min((c == code).sum(), (c == 24).sum()) >= 500:
                sub = aucs(scores, c == 24, c == code)
                for rival in ('savi', 'msavi2', 'ndvi'):
                    row[label + '_' + rival] = sub['simple'] - sub[rival]
        x, y = ref.crop_classes(crop, valid, 5)
        if ((x | y) & ~keep).any() or min(x.sum(), y.sum()) < 500:
            raise ValueError('Unexpected 100 m buffer sample')
        wide = aucs(scores, x[keep], y[keep])
        for rival in ('savi', 'msavi2'):
            row['wide_' + rival] = wide['simple'] - wide[rival]
        out.append(row)
    return out


def wheat_diagnostic():
    """Exploratory screen of winter wheat versus spring wheat, never used to choose a formula."""
    sources = [
        ('conditions', prior.DATA / 'fields', prior.read_json(prior.OUT / 'inputs.json')['frames'],
         prior.sites()),
        ('transfer', transfer.DATA, prior.read_json(transfer.OUT / 'scenes.json'), transfer.sites()),
        ('rivals', rivals.DATA, prior.read_json(rivals.OUT / 'scenes.json'), rivals.frames()),
        ('return', DATA / 'fields', prior.read_json(OUT / 'inputs.json')['frames'], visits()),
        ('history', DATA / 'fields', prior.read_json(OUT / 'history-inputs.json')['frames'], history_visits()),
    ]
    rows = []
    for group, folder, inventory, sites in sources:
        for key, m in sorted(inventory.items()):
            if m.get('reason'):
                continue
            path = folder / (key + '.npz')
            if prior.digest(path) != m['sha256']:
                raise ValueError('Input changed')
            with np.load(path) as z:
                c = z['crop']
                if min((c == 24).sum(), (c == 23).sum()) < 500:
                    continue
            b, _, crop, _, keep = load_fields(path, m)
            t, bg = crop[keep] == 24, crop[keep] == 23
            if min(t.sum(), bg.sum()) < 500:
                continue
            a = aucs(rivals.formulas(b), t, bg)
            diffs = {'vs_' + k: a['simple'] - a[k] for k in ('ndvi', 'savi', 'msavi2')}
            rows.append(dict(group=group, key=key, site=sites[key]['site'], winter=int(t.sum()),
                             spring=int(bg.sum()), **a, **diffs,
                             clears_three=rivals.practical_result(min(diffs.values())) == 'wins'))
    return rows


def locked(group):
    path = OUT / f'{group}-predictions.json'
    data = prior.read_json(path)
    if data['protocol'] != PLAN or (group == 'return' and prior.digest(path) != RETURNS):
        raise ValueError('Prediction protocol mismatch')
    records = data['frames']
    if group == 'archive':
        if prior.digest(path) != ARCHIVE or records != archived_decisions():
            raise ValueError('Archive predictions changed')
    else:
        if set(records) != set(visits()):
            raise ValueError('Incomplete return visits')
        for key, spec in visits().items():
            r = records[key]
            if any(r[k] != val for k, val in spec.items()):
                raise ValueError(f'{key}: site changed')
            rivals.check_passes(key, r)
            if 'ids' in r:
                result = sample_decision(DATA / 'land' / f'{key}.npz', r['sample_sha256'])
                if any(r[k] != val for k, val in result.items()):
                    raise ValueError(f'{key}: changed prediction')
    return records


def prepare(cache, history=False):
    frames = history_visits() if history else locked('return')
    protocol = HISTORY if history else PLAN
    fields = {}
    (DATA / 'fields').mkdir(parents=True, exist_ok=True)
    for key, m in frames.items():
        folder = cache / key
        crs, bounds, _ = ref.frame_for(None, (m['lat'], m['lon']))
        item = dict(crs=crs, bounds=bounds, crop_source=next(folder.glob('cdl_*.tif')).name)
        if history:
            with np.load(folder / 'scene.npz') as obs:
                if str(obs['protocol']) != HISTORY or str(obs['key']) != key:
                    raise ValueError('Wrong history source')
                item.update(passes=json.loads(str(obs['audit'])))
                if 'exclusion' in obs:
                    item['reason'] = str(obs['exclusion'])
                else:
                    item.update(ids=obs['ids'].tolist(),
                                bands_sha256=ref.bands_hash({k: obs[k] for k in ref.ASSETS}))
            m = {**m, **item}
            rivals.check_passes(key, m)
        fields[key] = item
        if m.get('reason'):
            item['reason'] = m['reason']
            continue
        with np.load(folder / 'scene.npz') as obs, np.load(folder / 'cdl.npz') as labels:
            if any(str(z['protocol']) != protocol or str(z['key']) != key for z in (obs, labels)):
                raise ValueError(f'{key}: inconsistent sources')
            b = {k: obs[k] for k in ref.ASSETS}
            crop = labels['cdl']
        if ref.bands_hash(b) != m['bands_sha256']:
            raise ValueError(f'{key}: different scene')
        valid = rivals.mask_for(b)
        t, bg = ref.crop_classes(crop, valid, 3)
        ref.preview(folder / 'classes.png', b, t, bg)
        dest = DATA / 'fields' / f'{key}.npz'
        np.savez_compressed(dest, crop=crop, valid=valid,
                            **{k: prior.pack(b[k][t | bg]) for k in transfer.BANDS})
        item.update(sha256=prior.digest(dest), target=int(t.sum()), background=int(bg.sum()),
                    masks_sha256=ref.masks_hash(t, bg))
        if min(t.sum(), bg.sum()) < 500:
            item['reason'] = 'Too few class pixels'
    name = 'history-inputs.json' if history else 'inputs.json'
    prior.write_json(OUT / name, dict(frames=fields, predictions_sha256=HISTORY if history else RETURNS))


def one_score(key, group, meta, decision, path, old=None):
    year, code = key.split('-')
    row = dict(key=key, cohort=group, site=decision['site'], code=code, year=int(year),
               date=ref.pass_of(meta['ids'][0])[1] if 'ids' in meta else None,
               flag=decision.get('flag'), q75=decision.get('q75'), rho=decision.get('rho'),
               target=meta.get('target'), background=meta.get('background'), exclusion=meta.get('reason'),
               simple=None, ndvi=None, savi=None, msavi2=None, vs_savi=None, vs_msavi2=None,
               vs_ndvi=None, gain=None, win=None)
    if row['exclusion'] == 'No qualifying scene':
        if group != 'history' and row['flag'] is not None:
            raise ValueError('No scene should have no prediction')
        return row
    b, t, *_ = load_fields(path, meta)
    if min(t.sum(), (~t).sum()) < 500:
        if row['exclusion'] != 'Too few class pixels':
            raise ValueError('Missing exclusion')
        return row
    if row['exclusion'] or not isinstance(row['flag'], bool):
        raise ValueError('Unexpected eligibility')
    scores = aucs(rivals.formulas(b), t, ~t)
    if old and (row['date'] != old['date'] or abs(scores['simple'] - float(old['adjusted'])) > 1e-12
                or abs(scores['ndvi'] - float(old['ndvi'])) > 1e-12):
        raise ValueError(f'{key}: original scores did not reproduce')
    row.update(scores)
    for refname in ('savi', 'msavi2', 'ndvi'):
        row['vs_' + refname] = row['simple'] - row[refname]
    row['gain'] = min(row['vs_savi'], row['vs_msavi2'])
    row['win'] = rivals.practical_result(row['gain']) == 'wins'
    return row


def archive_rows():
    records = locked('archive')
    rows = []
    first = prior.read_json(prior.OUT / 'inputs.json')['frames']
    ids = prior.read_json(prior.OUT / 'predictions.json')['test']
    second = prior.read_json(transfer.OUT / 'scenes.json')
    for study, frames, folder, group in ((prior, first, prior.DATA / 'fields', 'conditions'),
                                         (transfer, second, transfer.DATA, 'transfer')):
        with (study.OUT / 'scores.csv').open() as f:
            original = {(r['site'], r['year']): r for r in csv.DictReader(f)}
        if set(frames) != set(study.sites()):
            raise ValueError('Roster mismatch')
        for key, m in sorted(frames.items()):
            if key in ids:
                m = dict(m, ids=ids[key]['ids'])
            decision = records.get(key, study.sites()[key])
            old = original[decision['site'], key[:4]]
            rows.append(one_score(key, group, m, decision, folder / f'{key}.npz', old))
    return rows


def return_rows():
    records = locked('return')
    inputs = prior.read_json(OUT / 'inputs.json')
    if (inputs['predictions_sha256'] != prior.digest(OUT / 'return-predictions.json') or
            set(inputs['frames']) != set(records)):
        raise ValueError('Unmatched return fields')
    return [one_score(key, 'return', {**r, **inputs['frames'][key]}, r,
                      DATA / 'fields' / f'{key}.npz') for key, r in records.items()]


def history_rows():
    frames = history_visits()
    inputs = prior.read_json(OUT / 'history-inputs.json')
    if inputs['predictions_sha256'] != HISTORY or set(inputs['frames']) != set(frames):
        raise ValueError('History input roster mismatch')
    rows = []
    for key, spec in frames.items():
        m = {**spec, **inputs['frames'][key]}
        rivals.check_passes(key, m)
        rows.append(one_score(key, 'history', m, spec, DATA / 'fields' / f'{key}.npz'))
    return rows


def check_history(archive):
    """Rebuild the prior-year comparison pool and verify the paired assignments."""
    from pyproj import Geod
    from scipy.optimize import linear_sum_assignment

    baseline = {r['code']: r['win'] for r in archive if r['year'] == 2021}
    with (rivals.OUT / 'scores.csv').open() as f:
        for r in csv.DictReader(f):
            if r['year'] != '2021' or r['code'] in CASES:
                continue
            if r['code'] in baseline:
                raise ValueError('Code collision')
            baseline[r['code']] = r['result_savi'] == r['result_msavi2'] == 'wins'
    yes = sorted(k for k, win in baseline.items() if win)
    no = sorted(k for k, win in baseline.items() if not win)
    sources = {**prior.sites(), **rivals.frames()}
    geod = Geod(ellps='WGS84')

    def km(a, b):
        x, y = sources['2021-' + a], sources['2021-' + b]
        if x['window'] != y['window']:
            return np.inf
        return geod.inv(x['lon'], x['lat'], y['lon'], y['lat'])[2] / 1000

    distances = np.array([[km(a, b) for b in no] for a in yes])
    i, j = linear_sum_assignment(distances)
    if tuple((yes[x], no[y]) for x, y in zip(i, j)) != PAIRS:
        raise ValueError('Frozen history assignment differs from the earlier results')
    return {a + '-' + b: km(a, b) for a, b in PAIRS}


def compute():
    import cctti_prediction_stats as stats

    transfer.controls()
    archive = archive_rows()
    first = [r for r in archive if not r['exclusion']]
    returns = return_rows()
    pilot = history_rows()
    summary = dict(archive=stats.evaluate(first),
                   without_bucyrus=stats.evaluate([r for r in first if r['key'] != '2020-FIN']),
                   returns=stats.counts([r for r in returns if not r['exclusion']]),
                   history=stats.history(pilot, PAIRS), distances_km=check_history(first))
    return archive + returns + pilot, summary, diagnose()


def report(folder: Path):
    from plot_cctti_prediction import render

    rows, summary, cases = compute()
    folder.mkdir(parents=True, exist_ok=True)
    prior.csv_table(folder / 'scores.csv', rows)
    prior.csv_table(folder / 'cases.csv', cases)
    prior.csv_table(folder / 'wheat.csv', wheat_diagnostic())
    prior.write_json(folder / 'summary.json', summary)
    (folder / 'cases.svg').write_text(render(cases))
    for key in ('archive', 'returns'):
        d = summary[key]
        print(key, 'n', d['n'], 'hits', d['hits'], 'misses', d['misses'], 'false alarms', d['false_alarms'])
    print('History:', summary['history']['result'], summary['history']['pairs'])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('action', choices=['scene', 'cdl', 'lock-archive', 'lock-return', 'prepare',
                                       'history-scene', 'history-cdl', 'history-prepare', 'score'])
    ap.add_argument('--cache', type=Path)
    ap.add_argument('--out', type=Path, default=OUT)
    args = ap.parse_args()
    if args.action == 'score':
        report(args.out)
        return
    if args.action != 'lock-archive' and not args.cache:
        ap.error('Specify --cache')
    if args.action in ('prepare', 'history-prepare'):
        prepare(args.cache, args.action.startswith('history-'))
    elif args.action.startswith('lock-'):
        freeze(args.action[5:], args.cache)
    else:
        download(args.cache, args.action.removeprefix('history-'), args.action.startswith('history-'))


if __name__ == '__main__':
    main()
