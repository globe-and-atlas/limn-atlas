"""Join the frozen anonymous forecasts to the independently sourced wheat key."""
from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path

import numpy as np

from wheat_blind import DATA, OUT, REFS, NAMES, WINDOWS, points, replay, roster, ref, prior, sha
from wheat_fields import CODES


def outcome(delta):
    if abs(delta) <= .01 + np.finfo(float).eps:
        return 'tie'
    return 'win' if delta > 0 else 'loss'


def join(rows, inventory, key):
    """One outcome per parcel, equal weight within class on each acquisition."""
    frame = roster()
    seen = set()
    tables, attrition = [], []
    for site, spec in frame['sites'].items():
        ids, _, _ = points(site, spec)
        if seen.intersection(ids) or any(key.get(i) not in CODES for i in ids):
            raise ValueError('Missing, repeated or ambiguous answer')
        seen.update(ids)
        codes = {i: CODES[key[i]] for i in ids}
        stages = inventory['sites'][site]
        selected = [w for w in WINDOWS if 'ids' in stages[w]]
        groups = {}
        kept = None
        for stage in selected:
            block = [r for r in rows if r['site'] == site and r['stage'] == stage]
            if [r['parcel'] for r in block] != ids:
                raise ValueError('Mismatched field roster')
            block = [r for r in block if r['eligible']]
            groups[stage] = block
            valid = [(r['parcel'], r['common']) for r in block]
            if kept is not None and kept != valid:
                raise ValueError('Unpaired sample')
            kept = valid
        fields = [k for k, _ in kept or []]
        winter = np.array([codes[k] == 'winter' for k in fields], dtype=bool)
        n, m = int(winter.sum()), int((~winter).sum())
        status = ('insufficient fields' if min(n, m) < 10 else
                  'primary' if len(selected) == 3 else 'incomplete dates')
        counts = dict(winter=n, spring=m)
        start = sum(c == 'winter' for c in codes.values())
        attrition.append(dict(site=site, start_winter=start, start_spring=len(ids)-start, **counts,
                              lost=len(ids)-n-m, common_pixels=sum(v for _, v in kept or []),
                              missing=' '.join(w for w in WINDOWS if w not in selected), status=status))
        for stage in WINDOWS:
            row = dict(site=site, stage=stage, status=status, date=None, **counts,
                       reason=stages[stage].get('reason'), **dict.fromkeys(NAMES))
            row.update({'vs_'+k: None for k in REFS})
            row['beats_three'] = None
            if stage in selected:
                row['date'] = ref.pass_of(stages[stage]['ids'][0])[1]
                if min(n, m) < 10:
                    row['reason'] = 'Fewer than 10 fields of one class'
                else:
                    for name in NAMES:
                        values = np.array([r[name] for r in groups[stage]])
                        if not np.isfinite(values).all():
                            raise ValueError('Nonfinite field prediction')
                        row[name] = ref.auc(values[winter], values[~winter])
                    for rival in REFS:
                        row['vs_'+rival] = row['simple'] - row[rival]
                    row['beats_three'] = all(outcome(row['vs_'+k]) == 'win' for k in REFS)
            tables.append(row)
    if seen != set(key):
        raise ValueError('Unrecognized key entries')
    return tables, attrition


def describe(rows):
    output = dict(n=len(rows), simultaneous=sum(r['beats_three'] for r in rows),
                  ceiling=sum(max(r[k] for k in REFS) >= .99 for r in rows))
    if not rows:
        return output
    output['auc'] = {k: float(np.mean([r[k] for r in rows])) for k in NAMES}
    for rival in REFS:
        gaps = [r['vs_'+rival] for r in rows]
        wins = [outcome(d) for d in gaps]
        output[rival] = dict(gain=float(np.mean(gaps)), positive=sum(d > 0 for d in gaps),
                             wins=wins.count('win'), ties=wins.count('tie'), losses=wins.count('loss'))
    return output


def summarize(table):
    primary = [r for r in table if r['status'] == 'primary']
    sites = sorted({r['site'] for r in primary})
    n = len(sites)
    if (len(primary) != 3*n or {(r['site'], r['stage']) for r in primary}
            != {(site, w) for site in sites for w in WINDOWS}):
        raise ValueError('Incomplete primary comparison')
    by_window = {w: describe([r for r in primary if r['stage'] == w]) for w in WINDOWS}
    by_site = {s: describe([r for r in primary if r['site'] == s]) for s in sites}
    other = [r for r in table if r['status'] == 'incomplete dates' and r['simple'] is not None]
    dates = Counter(r['site'] for r in other)
    out = dict(sites=n, overall=describe(primary), windows=by_window, by_site=by_site,
               two_dates=describe([r for r in other if dates[r['site']] == 2]),
               one_date=describe([r for r in other if dates[r['site']] == 1]),
               consistent=None, practical=None)
    if n < 6:
        return out
    a = np.array([[by_site[s][k]['gain'] for k in REFS] for s in sites])
    draws = np.random.default_rng(20261220).integers(0, n, size=(20000, n))
    tail = 2.5/3
    lo, hi = np.percentile(a[draws].mean(axis=1), [tail, 100-tail], axis=0)
    loo = (a.sum(axis=0) - a) / (n-1)
    out['interval_pct'] = 100 - 2*tail
    for j, rival in enumerate(REFS):
        out['overall'][rival].update(interval=[float(lo[j]), float(hi[j])],
            leave_one_out=[float(loo[:, j].min()), float(loo[:, j].max())])
    out['consistent'] = bool(np.all(lo > 0) and all(r[k]['gain'] > 0 for r in by_window.values() for k in REFS))
    out['practical'] = all(3 * r['simultaneous'] >= 2 * n for r in by_window.values())
    return out


def compute():
    predictions, manifest = replay()
    key = DATA / 'labels.json'
    if sha(key) != roster()['label_sha256']:
        raise ValueError('Answer file differs from the pre-acquisition hash')
    table, attrition = join(predictions, manifest, prior.read_json(key))
    return table, attrition, summarize(table)


def report(folder):
    from plot_wheat_blind import render

    table, attrition, results = compute()
    folder.mkdir(parents=True, exist_ok=True)
    prior.csv_table(folder / 'scores.csv', table)
    prior.csv_table(folder / 'fields.csv', attrition)
    prior.write_json(folder / 'summary.json', results)
    (folder / 'comparisons.svg').write_text(render(table, attrition, results))
    print('Complete sites:', results['sites'])
    print('Overall:', results['overall'])
    print('Consistent:', results['consistent'], 'Practical:', results['practical'])


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=OUT)
    report(p.parse_args().out)
