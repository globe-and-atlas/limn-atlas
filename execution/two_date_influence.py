"""Exploratory checks specified after scoring. Omit one field or one site at a time."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from two_date_score import compute, DATA, OUT, NAMES, SINGLES, CODES, outcome, replay, w
from wheat_sensitivity import pair_credit, omit_one


def field_omissions(rows, winter):
    """Recompute the leading single for every omission instead of fixing its identity."""
    scores = {}
    for k in NAMES:
        a = np.array([r[k] for r in rows])
        scores[k] = omit_one(pair_credit(a[winter],a[~winter]))
    best = np.maximum.reduce([scores[k] for k in SINGLES])
    singles = scores['candidate']-best
    means = scores['candidate']-scores['mean_ndvi']
    wins = [outcome(s)=='win' and outcome(m)=='win' for s,m in zip(singles,means,strict=True)]
    return dict(omissions=len(wins),simultaneous=sum(wins),min_single=float(singles.min()),
                max_single=float(singles.max()),min_mean=float(means.min()),max_mean=float(means.max()))


def check():
    _,table,_ = compute()
    rows,_ = replay()
    key = w.prior.read_json(DATA/'answers.json')
    results = []
    for score in table:
        site = score['site']
        group = [r for r in rows if r['site']==site and r['eligible']]
        winter = np.array([CODES[key[r['parcel']]]=='winter' for r in group])
        other = [r for r in table if r['site']!=site]
        avg = lambda k:float(np.mean([r[k] for r in other]))
        results.append(dict(site=site,**field_omissions(group,winter),
            remaining_vs_best=avg('vs_best_single'),remaining_vs_mean=avg('vs_mean_ndvi'),
            remaining_vs_late_ndvi=avg('vs_late_ndvi'),remaining_vs_early_simple=avg('vs_early_simple'),
            remaining_vs_best_fixed=avg('candidate')-max(avg(k) for k in SINGLES)))
    return results


def write(folder: Path):
    folder.mkdir(exist_ok=True,parents=True)
    w.prior.csv_table(folder/'influence.csv',check())


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=OUT)
    write(p.parse_args().out)
