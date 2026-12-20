"""Exploratory influence check developed after the Québec answers were opened."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from wheat_blind import DATA, OUT, NAMES, REFS, prior, replay, roster, sha
from wheat_fields import CODES
from wheat_score import join, outcome


def pair_credit(winter: np.ndarray, spring: np.ndarray) -> np.ndarray:
    """Each entry is one cross-season pair, counted once with half credit for a tie."""
    return (1 + np.sign(winter[:, None] - spring[None, :])) / 2


def omit_one(matrix: np.ndarray) -> np.ndarray:
    """Mean after removing one winter parcel, then one spring parcel in turn."""
    if min(matrix.shape) < 2:
        raise ValueError('Need multiple parcels in both groups')
    return np.concatenate([(matrix.sum() - matrix.sum(axis=axis)) / (matrix.size - matrix.shape[axis])
                           for axis in (1, 0)])


def influence() -> list[dict]:
    rows, manifest = replay()
    path = DATA / 'labels.json'
    if sha(path) != roster()['label_sha256']:
        raise ValueError('Unrecognized crop key')
    key = prior.read_json(path)
    table, _ = join(rows, manifest, key)
    results = []
    for score in table:
        if score['status'] != 'primary':
            continue
        site, stage = score['site'], score['stage']
        block = [r for r in rows if r['site'] == site and r['stage'] == stage and r['eligible']]
        winter = np.array([CODES[key[r['parcel']]] == 'winter' for r in block])
        pairs = {}
        for name in NAMES:
            values = np.array([r[name] for r in block])
            pairs[name] = pair_credit(values[winter], values[~winter])
            if pairs[name].mean() != score[name]:
                raise ValueError('Pair enumeration differs from rank AUC')
        delta = pairs['simple'] - pairs['ndvi']
        gains = {r: omit_one(pairs['simple'] - pairs[r]) for r in REFS}
        wins = [all(outcome(d) == 'win' for d in gaps) for gaps in zip(*gains.values(), strict=True)]
        results.append(dict(site=site, stage=stage, date=score['date'], fields=len(block), pairs=delta.size,
                            improved_vs_ndvi=int((delta > 0).sum()), worsened_vs_ndvi=int((delta < 0).sum()),
                            net_credit_vs_ndvi=float(delta.sum()), min_gain_vs_ndvi=float(gains['ndvi'].min()),
                            max_gain_vs_ndvi=float(gains['ndvi'].max()), deletions_beating_three=sum(wins),
                            critical_winter=sum(not w for w in wins[:score['winter']]) if score['beats_three'] else '',
                            critical_spring=sum(not w for w in wins[score['winter']:]) if score['beats_three'] else ''))
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, default=OUT)
    folder = parser.parse_args().out
    folder.mkdir(parents=True, exist_ok=True)
    prior.csv_table(folder / 'sensitivity.csv', influence())
