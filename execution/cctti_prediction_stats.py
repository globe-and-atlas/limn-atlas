"""Compare frozen predictions with the observed wins, clustering by location."""
import numpy as np


def mean(values):
    return float(np.mean(values)) if len(values) else None


def counts(rows):
    flagged = [r for r in rows if r['flag']]
    other = [r for r in rows if not r['flag']]
    hits = sum(r['win'] for r in flagged)
    wins = sum(r['win'] for r in rows)
    precision = mean([r['win'] for r in flagged])
    unflagged_rate = mean([r['win'] for r in other])
    result = dict(n=len(rows), flagged=len(flagged), hits=hits, wins=wins,
                  flagged_locations=len({r['code'] for r in flagged}),
                  false_alarms=len(flagged)-hits, misses=wins-hits,
                  precision=precision, recall=hits/wins if wins else None,
                  unflagged_rate=unflagged_rate,
                  rate_gap=precision-unflagged_rate if flagged and other else None)
    for name, group in [('flagged_stats', flagged), ('other_stats', other)]:
        result[name] = {k: mean([r[k] for r in group]) for k in ('gain', 'vs_savi', 'vs_msavi2', 'vs_ndvi')}
        clear = [r for r in group if r['vs_ndvi'] > .01 + np.finfo(float).eps]
        result[name]['ndvi_wins'] = len(clear)
        result[name]['beats_three'] = sum(r['win'] for r in clear)
    return result


def weights(rows, n=20000):
    """Draw site IDs, then apply the same multiplicity to their available years."""
    rng = np.random.default_rng(20261220)
    w = np.zeros((n, len(rows)), dtype=float)
    for cohort in ('conditions', 'transfer'):
        cols = [i for i, r in enumerate(rows) if r['cohort'] == cohort]
        codes = sorted({rows[i]['code'] for i in cols})
        if not codes:
            continue
        draws = rng.integers(0, len(codes), size=(n, len(codes)))
        freq = np.zeros_like(draws)
        np.add.at(freq, (np.arange(n)[:, None], draws), 1)
        w[:, cols] = freq[:, [codes.index(rows[i]['code']) for i in cols]]
    if (w.sum(axis=0) == 0).any():
        raise ValueError('Unrecognized cohort or absent site')
    return w


def evaluate(rows):
    if not rows or any(r['exclusion'] or r['win'] is None for r in rows):
        raise ValueError('Need eligible paired observations')
    stats = counts(rows)
    stats['cohorts'] = {name: counts([r for r in rows if r['cohort'] == name])
                        for name in ('conditions', 'transfer')}
    w = weights(rows)
    flagged = np.array([r['flag'] for r in rows], dtype=bool)
    win = np.array([r['win'] for r in rows], dtype=bool)
    nf, no = w[:, flagged].sum(axis=1), w[:, ~flagged].sum(axis=1)
    usable = (nf > 0) & (no > 0)
    gap = ((w[:, flagged & win].sum(axis=1)[usable] / nf[usable]) -
           (w[:, ~flagged & win].sum(axis=1)[usable] / no[usable]))
    stats['discarded_draws'] = int((~usable).sum())
    ci = np.percentile(gap, [2.5, 97.5]).tolist() if usable.mean() >= .95 else None
    stats['rate_gap_95'] = ci
    if stats['flagged_locations'] < 5 or stats['wins'] < 5 or ci is None:
        stats['result'] = 'insufficient'
    elif ci[0] > 0 and all((v['rate_gap'] or 0) > 0 for v in stats['cohorts'].values()):
        stats['result'] = 'predictive'
    else:
        stats['result'] = 'failed'
    stats['policies'] = {}
    const = {name: np.array([r[name] for r in rows]) for name in ('simple', 'savi', 'msavi2', 'ndvi')}
    stats['constant_means'] = {k: mean(v) for k, v in const.items()}
    for fallback in ('savi', 'msavi2'):
        scores = np.where(flagged, const['simple'], const[fallback])
        delta = np.column_stack([scores - c for c in const.values()])
        samples = (w @ delta) / w.sum(axis=1)[:, None]
        limits = np.percentile(samples, [1.25, 98.75], axis=0)
        stats['policies'][fallback] = dict(auc=mean(scores),
            recommend=bool((limits[0] > 0).all() and (delta.mean(axis=0) > 0).all()),
            vs={k: dict(gap=mean(delta[:, i]), interval=limits[:, i].tolist()) for i, k in enumerate(const)})
    return stats


def history(rows, pairs):
    """Compare each pair only in years where both members were eligible."""
    lookup = {(r['code'], r['year']): r for r in rows if not r['exclusion']}
    yearly = {y: [] for y in (2022, 2023)}
    paired, gaps = {}, []
    for a, b in pairs:
        local = []
        for year in yearly:
            if (a, year) not in lookup or (b, year) not in lookup:
                continue
            yes, no = lookup[a, year], lookup[b, year]
            if not yes['flag'] or no['flag']:
                raise ValueError('Incorrect prediction for history pair')
            yearly[year].extend([yes, no])
            local.append(int(yes['win']) - int(no['win']))
        paired[a + '-' + b] = dict(years=len(local), rate_gap=mean(local))
        if local:
            gaps.append(mean(local))
    by_year = {str(y): counts(v) for y, v in yearly.items()}
    enough = len(gaps) == len(pairs) and all(len(v) >= 6 for v in yearly.values())
    favorable = enough and mean(gaps) > 0 and all(v['rate_gap'] > 0 for v in by_year.values())
    return dict(all_eligible=counts(list(lookup.values())), pairs=paired, years=by_year,
                paired=counts([r for v in yearly.values() for r in v]), pair_average=mean(gaps),
                result='insufficient' if not enough else ('encouraging' if favorable else 'mixed'))
