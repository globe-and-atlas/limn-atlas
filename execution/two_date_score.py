"""Join the independent answer key to the sealed two-date wheat forecasts."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from two_date import DATA, OUT, DATES, NAMES, SINGLES, roster, replay, w
from wheat_fields import CODES
from wheat_score import outcome

COMPARISONS = ('best_single','mean_ndvi')
CONTROLS = COMPARISONS + SINGLES


def score_site(kept: list[dict], winter: np.ndarray) -> dict:
    if len(kept)!=len(winter) or not winter.any() or winter.all():
        raise ValueError('Require two matched classes')
    scores = {}
    for name in NAMES:
        v = np.array([r[name] for r in kept],dtype='float64')
        if not np.isfinite(v).all():
            raise ValueError('Bad field prediction')
        scores[name] = w.ref.auc(v[winter],v[~winter])
    best = max(scores[k] for k in SINGLES)
    scores['best_single'] = best
    scores['leaders'] = ' '.join(k for k in SINGLES if scores[k]==best)
    for k in CONTROLS:
        scores['vs_'+k] = scores['candidate']-scores[k]
    scores['simultaneous'] = all(outcome(scores['vs_'+k])=='win' for k in COMPARISONS)
    return scores


def join(rows, inv, key):
    specs = roster()['sites']
    if set(key)!={r['parcel'] for r in rows} or len(key)!=len(rows) or not set(key.values())<=set(CODES):
        raise ValueError('Wrong key entries')
    fields, table = [],[]
    for site,spec in specs.items():
        ids,_,_ = w.points(site,spec,data=DATA)
        block = [r for r in rows if r['site']==site]
        if [r['parcel'] for r in block]!=ids:
            raise ValueError('Wrong site membership')
        stages = inv['sites'][site]
        dates = {s:w.ref.pass_of(stages[s]['ids'][0])[1] if 'ids' in stages[s] else '' for s in DATES}
        missing = [s for s,v in dates.items() if not v]
        start = sum(CODES[key[k]]=='winter' for k in ids)
        kept = [r for r in block if r['eligible']]
        winter = np.array([CODES[key[r['parcel']]]=='winter' for r in kept],dtype=bool)
        nw, ns = int(winter.sum()),int((~winter).sum())
        header = dict(site=site,year=spec['year'],**dates,winter=nw,spring=ns)
        if missing and kept:
            raise ValueError('Forecast for unavailable pair')
        status = ('missing '+' '.join(missing) if missing else 'too few fields' if min(nw,ns)<10
                  else 'eligible')
        fields.append(dict(**header,status=status,start_winter=start,start_spring=len(ids)-start,
                           excluded=len(ids)-len(kept),pixels=sum(r['common'] for r in kept)))
        if status=='eligible':
            table.append(dict(**header,**score_site(kept,winter)))
    return fields,table


def contrast(gaps):
    labels = [outcome(v) for v in gaps]
    return dict(gain=float(np.mean(gaps)),wins=labels.count('win'),ties=labels.count('tie'),
                losses=labels.count('loss'))


def summarize(table):
    rows = sorted(table,key=lambda r:r['site'])
    n = len(rows)
    if len({r['site'] for r in rows})!=n:
        raise ValueError('Repeated site')
    result = dict(n=n,simultaneous=sum(r['simultaneous'] for r in rows),
                  ceiling=sum(r['best_single']>=.99 for r in rows),
                  consistent=None,practical=None,switch=None)
    if not n:
        return result
    means = {k:float(np.mean([r[k] for r in rows])) for k in (*NAMES,'best_single')}
    fixed = max(means[k] for k in SINGLES)
    gaps = {k:np.array([r['vs_'+k] for r in rows],dtype=float) for k in CONTROLS}
    comparisons = {k:contrast(g) for k,g in gaps.items()}
    result.update(auc=means,comparisons=comparisons,best_fixed=[k for k in SINGLES if means[k]==fixed],
                  fixed_gap=means['candidate']-fixed)
    if n<6:
        return result
    draws = np.random.default_rng(20261220).integers(0,n,size=(20000,n))
    for k in COMPARISONS:
        values = gaps[k]
        lo,hi = np.percentile(values[draws].mean(axis=1),[1.25,98.75])
        loo = (values.sum()-values)/(n-1)
        comparisons[k].update(interval=[float(lo),float(hi)],
                              leave_one_out=[float(loo.min()),float(loo.max())])
    result['consistent'] = {k:comparisons[k]['interval'][0]>0 for k in COMPARISONS}
    result['practical'] = 3*result['simultaneous'] >= 2*n
    result['switch'] = result['practical'] and all(result['consistent'].values())
    return result


def compute():
    rows,inv = replay()
    path = DATA/'answers.json'
    if w.sha(path) != roster()['answers_sha256']:
        raise ValueError('Answer key differs from the pre-acquisition digest')
    fields,table = join(rows,inv,w.prior.read_json(path))
    return fields,table,summarize(table)


def report(folder: Path):
    from plot_two_date import render
    fields,table,summary = compute()
    folder.mkdir(parents=True,exist_ok=True)
    w.prior.csv_table(folder/'fields.csv',fields)
    if table:
        w.prior.csv_table(folder/'scores.csv',table)
    else:
        (folder/'scores.csv').write_text('site,year,early,late,winter,spring\n')
    w.prior.write_json(folder/'summary.json',summary)
    (folder/'comparisons.svg').write_text(render(fields,table,summary))
    print('Eligible sites',summary['n'],'both controls beaten',summary['simultaneous'])
    print('Switch',summary['switch'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUT)
    report(parser.parse_args().out)
