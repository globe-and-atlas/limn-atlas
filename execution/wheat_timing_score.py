"""Score sealed date choices against the annual wheat declarations."""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np

from wheat_fields import CODES
from wheat_score import outcome
from wheat_timing import DATA, DATES, OUT, replay, roster, w

POLICIES = ('heat','first','may12')
CONTROLS = POLICIES[1:]


def score_site(kept: list[dict], winter: np.ndarray, choices: dict) -> dict:
    if len(kept)!=len(winter) or not winter.any() or winter.all():
        raise ValueError('Require two matched classes')
    scores = {}
    by_day = {choices[s]:s for s in DATES if choices[s]}
    if len(by_day)<2 or len(by_day)!=choices['n_dates']:
        raise ValueError('Require distinct dates')
    for stage in DATES:
        for name in ('simple','ndvi'):
            col = stage+'_'+name
            scores[col] = None
            if choices[stage]:
                v = np.array([r[col] for r in kept],dtype='float64')
                if not np.isfinite(v).all():
                    raise ValueError('Bad field prediction')
                scores[col] = w.ref.auc(v[winter],v[~winter])
    daily = {day:scores[s+'_simple'] for day,s in by_day.items()}
    best = max(daily.values())
    scores.update(best=best,leaders=' '.join(d for d,v in daily.items() if v==best),
                  random=float(np.mean(list(daily.values()))),
                  random_exact=sum(v==best for v in daily.values())/len(daily),
                  random_near=sum(outcome(best-v)=='tie' for v in daily.values())/len(daily))
    for k in POLICIES:
        day = choices[k]
        scores[k+'_auc'] = daily[day]
        scores[k+'_regret'] = best-daily[day]
        scores[k+'_exact'] = daily[day]==best
        scores[k+'_near'] = outcome(best-daily[day])=='tie'
    scores['heat_ndvi'] = scores[by_day[choices['heat']]+'_ndvi']
    for k in CONTROLS:
        scores['vs_'+k] = scores['heat_auc']-scores[k+'_auc']
    return scores


def omissions(kept, winter, choices):
    """Descriptive only. Keep the date pick, recompute the best after dropping one field."""
    from wheat_sensitivity import omit_one, pair_credit
    reduced = {}
    for s in DATES:
        if choices[s]:
            a = np.array([r[s+'_simple'] for r in kept],dtype=float)
            reduced[choices[s]] = omit_one(pair_credit(a[winter],a[~winter]))
    gaps = np.maximum.reduce(list(reduced.values()))-reduced[choices['heat']]
    return dict(omit_exact=int((gaps==0).sum()),omit_near=sum(outcome(g)=='tie' for g in gaps),
                omit_min_gap=float(gaps.min()),omit_max_gap=float(gaps.max()))



def join(rows, choices, key):
    specs = roster()['sites']
    if set(key)!={r['parcel'] for r in rows} or len(key)!=len(rows) or not set(key.values())<=set(CODES):
        raise ValueError('Wrong key entries')
    fields, table = [],[]
    for (site,spec),selected in zip(specs.items(),choices,strict=True):
        ids,_,_ = w.points(site,spec,data=DATA)
        block = [r for r in rows if r['site']==site]
        if [r['parcel'] for r in block]!=ids or selected['site']!=site:
            raise ValueError('Wrong site membership')
        start = sum(CODES[key[k]]=='winter' for k in ids)
        kept = [r for r in block if r['eligible']]
        winter = np.array([CODES[key[r['parcel']]]=='winter' for r in kept],dtype=bool)
        nw, ns = int(winter.sum()),int((~winter).sum())
        header = dict(**selected,year=spec['year'],winter=nw,spring=ns)
        status = ('too few dates' if selected['n_dates']<2 else 'too few fields' if min(nw,ns)<10
                  else 'eligible')
        fields.append(dict(**header,status=status,start_winter=start,start_spring=len(ids)-start,
                           excluded=len(ids)-len(kept),pixels=sum(r['common'] for r in kept)))
        if status=='eligible':
            table.append(dict(**header,**score_site(kept,winter,selected),
                              **omissions(kept,winter,selected)))
    return fields,table


def descriptive(rows):
    n = len(rows)
    if n==0:
        return dict(n=0)
    def mean(key):
        return float(np.mean([r[key] for r in rows]))
    result = dict(n=n,best=mean('best'),heat_ndvi=mean('heat_ndvi'),
                  random=dict(auc=mean('random'),regret=mean('best')-mean('random'),
                              exact_rate=mean('random_exact'),near_rate=mean('random_near')))
    for k in POLICIES:
        result[k] = dict(auc=mean(k+'_auc'),regret=mean(k+'_regret'),
                         exact=sum(r[k+'_exact'] for r in rows),
                         near=sum(r[k+'_near'] for r in rows))
    if all(r['n_dates']==3 for r in rows):
        result['by_window'] = {s:mean(s+'_simple') for s in DATES}
    return result


def summarize(table):
    rows = sorted(table,key=lambda r:r['site'])
    n = len(rows)
    if len({r['site'] for r in rows})!=n:
        raise ValueError('Repeated site')
    result = dict(**descriptive(rows),complete=descriptive([r for r in rows if r['n_dates']==3]),
                  comparisons={},consistent=None,practical=None,switch=None)
    if not n:
        return result
    draws = np.random.default_rng(20261220).integers(0,n,size=(20000,n))
    for k in CONTROLS:
        gaps = np.array([r['vs_'+k] for r in rows],dtype=float)
        labels = [outcome(g) for g in gaps]
        item = dict(gain=float(gaps.mean()),different=sum(r[k]!=r['heat'] for r in rows),
                    wins=labels.count('win'),ties=labels.count('tie'),losses=labels.count('loss'))
        if n>=6:
            lo,hi = np.percentile(gaps[draws].mean(axis=1),[1.25,98.75])
            loo = (gaps.sum()-gaps)/(n-1)
            item.update(interval=[float(lo),float(hi)],leave_one_out=[float(loo.min()),float(loo.max())])
        result['comparisons'][k] = item
    if n>=6:
        contrasts = result['comparisons'].values()
        result['consistent'] = all(c['interval'][0]>0 for c in contrasts)
        result['practical'] = (3*result['heat']['near']>=2*n
                               and all(outcome(c['gain'])=='win' for c in contrasts))
        result['switch'] = result['consistent'] and result['practical']
    return result


def compute():
    rows,choices = replay()
    path = DATA/'answers.json'
    if w.sha(path)!=roster()['answers_sha256']:
        raise ValueError('Answer key differs from the pre-acquisition digest')
    fields,table = join(rows,choices,w.prior.read_json(path))
    return fields,table,summarize(table)


def report(folder: Path):
    fields,table,summary = compute()
    folder.mkdir(parents=True,exist_ok=True)
    w.prior.csv_table(folder/'fields.csv',fields)
    if table:
        w.prior.csv_table(folder/'scores.csv',table)
    else:
        (folder/'scores.csv').write_text('site,year,early,middle,late,winter,spring\n')
    w.prior.write_json(folder/'summary.json',summary)
    from plot_wheat_timing import render
    (folder/'dates.svg').write_text(render(fields,table))
    print('Eligible sites',summary['n'],'switch',summary['switch'])


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUT)
    report(parser.parse_args().out)
