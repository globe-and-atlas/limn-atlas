"""Replay frozen measurements. Experiment 1 verifies the three published tables.
Experiment 2 measures matched intermediate predictions at the same sites.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Iterator

import numpy as np

from render_rival_comparisons import OURS, bsi, nd, pos
from score_reference_maps import MIN_PIXELS, RIVAL, auc, result

ROOT = Path(__file__).resolve().parents[1]
INPUTS = ROOT / 'evidence/replay'
DOCS = ROOT / 'docs/evidence'
FIELDS = ('record', 'site', 'metric', 'stage', 'value', 'target_zero_pct', 'notes')
RECORDS = {'MEPSI': 3, 'CCTTI': 3, 'HSAI': 3, 'TFIDI': 3, 'PCADI': 3, 'PCADI-ASPHALT': 1}


def verify_inputs(root: Path) -> int:
    entries = (root / 'evidence/replay/SHA256SUMS').read_text().splitlines()
    seen = set()
    for line in entries:
        digest, name = line.split('  ', 1)
        path = (root / name).resolve()
        if root.resolve() not in path.parents or path in seen:
            raise ValueError(f'Invalid input path: {name}')
        with path.open('rb') as f:
            if hashlib.file_digest(f, 'sha256').hexdigest() != digest:
                raise ValueError(f'Checksum mismatch: {name}')
        seen.add(path)
    if not seen:
        raise ValueError('Empty checksum file')
    return len(seen)


def variants(key: str, b: dict[str, np.ndarray]) -> Iterator[tuple[str, np.ndarray]]:
    """Alternatives are branches from the named components, not successive cumulative changes."""
    yield 'baseline', RIVAL[key][2](b)
    if key == 'cctti':
        green = nd(b['B08'], b['B04'])
        penalty = 1 - pos(bsi(b))
        yield 'NDVI floor', pos(green - .25)
        yield 'soil adjustment alone', green * penalty
    elif key == 'hsai':
        bare = bsi(b)
        low = -nd(b['B08'], b['B04'])
        yield 'BSI floor', pos(bare + .05)
        yield 'low NDVI (post hoc)', low
        yield 'low NDVI floor', pos(.3 + low)
    elif key in ('mepsi', 'tfidi'):
        water = nd(b['B03'], b['B08'])
        if key == 'mepsi':
            signal = 3 * pos(water)
            gates = {'water': water > .1, 'vegetation': nd(b['B08'], b['B04']) < .15,
                     'red edge': nd(b['B05'], b['B04']) < .05}
        else:
            signal = 2 * pos(water + .15)
            gates = {'lower': water > -.1, 'upper': water < .4, 'SWIR': b['B11'] < .1}
        yield 'scaled, no gates', np.clip(signal, 0, 1)
        for label, gate in gates.items():
            yield f'{label} only', np.clip(signal * gate, 0, 1)
            others = np.logical_and.reduce([v for k, v in gates.items() if k != label])
            yield f'without {label}', np.clip(signal * others, 0, 1)
    elif key == 'pcadi':
        blue, green, red = b['B02'], b['B03'], b['B04']
        signal = 1 - 8 * (blue + green + red) / 3
        dark = np.maximum(np.maximum(blue, green), red) < .15
        sparse = nd(b['B08'], red) < .05
        yield 'brightness floor', np.clip(signal, 0, 1)
        yield 'visible gate + floor', np.clip(signal * dark, 0, 1)
        yield 'NDVI gate + floor', np.clip(signal * sparse, 0, 1)
    else:
        raise ValueError(key)
    raw = OURS[key](b).astype('float64')
    yield 'before final clipping', raw
    yield 'full', np.clip(raw, 0, 1)


def reference_rows(experiment: int) -> list[dict]:
    with (DOCS / 'reference-maps.csv').open() as stream:
        published = {(r['record'], r['site']): r for r in csv.DictReader(stream)}
    scenes = json.loads((DOCS / 'reference-scenes.json').read_text())['scenes']
    rows = []
    checks = set()
    for name, scene in scenes.items():
        record = name.rsplit('-', 1)[0].upper()
        if experiment == 1 and record != 'CCTTI':
            continue
        site = scene['site']
        key = record.split('-')[0].lower()
        expected = published[record, site]
        if (record, site) in checks or scene['ids'][0] != expected['scene'] or len(scene['ids']) != int(expected['tiles']):
            raise ValueError(f'{name}: unexpected scene')
        checks.add((record, site))
        with np.load(INPUTS / 'masks' / f'{name}.npz') as masks:
            target, background = masks['target'], masks['background']
        if target.dtype != bool or background.dtype != bool or target.shape != background.shape or (target & background).any():
            raise ValueError(f'{name}: invalid classes')
        counts = int(target.sum()), int(background.sum())
        if counts != (int(expected['target_px']), int(expected['background_px'])):
            raise ValueError(f'{name}: class counts differ')
        if min(counts) < MIN_PIXELS:
            if expected['result'] != 'too few pixels' or expected['auc_ours'] or expected['auc_rival']:
                raise ValueError(f'{name}: unexpected exclusion')
            continue
        labels = target[target | background]
        with np.load(INPUTS / 'bands' / f'{name}.npz') as pack:
            bands = {k: pack[k].astype('float32') / 10000 for k in pack.files}
        scores = {}
        for stage, values in variants(key, bands):
            if experiment == 1 and stage not in ('baseline', 'full'):
                continue
            if values.shape != labels.shape or not np.isfinite(values).all():
                raise ValueError(f'{name}: invalid {stage} observations')
            inside = values[labels]
            score = auc(inside, values[~labels])
            scores[stage] = score
            rows.append(dict(record=record, site=site, metric='AUC', stage=stage, value=score,
                             target_zero_pct=f'{100 * np.mean(inside == 0):.4f}'))
        ours, baseline = scores['full'], scores['baseline']
        for field, score in [('auc_ours', ours), ('auc_rival', baseline), ('gap', ours - baseline)]:
            if round(score, 3) != float(expected[field]):
                raise ValueError(f'{name}: {field} {score} differs from {expected[field]}')
        if result(ours, baseline) != expected['result']:
            raise ValueError(f'{name}: different verdict')
        print(f'{name}  {baseline:.6f} -> {ours:.6f}', flush=True)
    required = {key for key in published if experiment == 2 or key[0] == 'CCTTI'}
    if checks != required:
        raise ValueError('Reference coverage differs')
    return rows


def run(experiment: int) -> list[dict]:
    from cross_site_replay import run as cross
    print(f'Verified {verify_inputs(ROOT)} input files', flush=True)
    rows = cross(ROOT)
    if experiment == 1:
        rows = [r for r in rows if r['stage'] in ('baseline', 'full', 'dNBR')]
    rows.extend(reference_rows(experiment))
    cases = {'BH-DFSI': 6, 'CD-UAI': 7, **(RECORDS if experiment == 2 else {'CCTTI': 3})}
    if {r['record'] for r in rows} != set(cases):
        raise ValueError('Unexpected records')
    for record, n in cases.items():
        subset = [r for r in rows if r['record'] == record]
        sites = {r['site'] for r in subset}
        if len(sites) != n:
            raise ValueError(f'{record}: incomplete site coverage')
        for site in sites:
            stages = [r['stage'] for r in subset if r['site'] == site]
            if len(stages) != len(set(stages)) or not {'full', 'baseline'} <= set(stages) or (experiment == 2 and len(stages) < 3):
                raise ValueError(f'{record}: invalid stage coverage for {site}')
    for r in rows:
        if not np.isfinite(r['value']):
            raise ValueError(f'Invalid score: {r}')
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment', choices=(1, 2), type=int, required=True)
    parser.add_argument('--out', type=Path, default=ROOT / '.tmp/disposable/atlas-replay')
    args = parser.parse_args()
    rows = run(args.experiment)
    args.out.mkdir(parents=True, exist_ok=True)
    output = args.out / f'experiment-{args.experiment}.csv'
    with output.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator='\n')
        writer.writeheader()
        for r in rows:
            writer.writerow(dict(r, value=f"{r['value']:.9f}"))
    if args.experiment == 2:
        from plot_components import render
        (args.out / 'components.html').write_text(render(rows))
    print(f'{len(rows)} scores verified and written to {output}')


if __name__ == '__main__':
    main()
