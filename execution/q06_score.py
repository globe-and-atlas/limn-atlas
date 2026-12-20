"""Score the sealed Q06 field predictions. Primary and additional paired checks stay separate."""
from __future__ import annotations

import argparse
import csv
from itertools import combinations
from pathlib import Path

import numpy as np

import q06_predict as q
import q06_april as april
from q06_fields import DATA, OUT, YEARS
import wheat_blind as w
from wheat_fields import CODES
from wheat_score import outcome
from wheat_sensitivity import pair_credit

STAGES = tuple(w.WINDOWS)
PAIRS = tuple(combinations(STAGES, 2))
FIXED = ('fixed_early', 'fixed_middle')


def avg(seq):
    a = list(seq)
    return float(np.mean(a)) if a else None


def measures(rows, winter):
    metrics = dict.fromkeys(w.NAMES + FIXED)
    metrics.update({'vs_'+k: None for k in w.REFS})
    metrics.update(ndvi_result=None, beats_three=None, spring_veg=None, winter_veg=None,
                   spring_penalty=None, winter_penalty=None)
    if not winter.any() or winter.all():
        return metrics
    for k in w.NAMES + FIXED:
        values = [r[k] for r in rows]
        if k in FIXED and all(v is None for v in values):
            continue
        if not np.isfinite(values).all():
            raise ValueError('Invalid prediction')
        a = np.array(values)
        metrics[k] = w.ref.auc(a[winter], a[~winter])
    for k in w.REFS:
        metrics['vs_'+k] = metrics['simple'] - metrics[k]
    metrics['ndvi_result'] = outcome(metrics['vs_ndvi'])
    metrics['beats_three'] = all(outcome(metrics['vs_'+k]) == 'win' for k in w.REFS)
    for name, sel in [('spring', ~winter), ('winter', winter)]:
        for attr, col in [('veg', 'vegetation'), ('penalty', 'penalty')]:
            metrics[name+'_'+attr] = float(np.mean(np.array([r[col] for r in rows])[sel]))
    return metrics


def soil_rows(rows, winter, score):
    def credit(attr):
        x = np.array([r[attr] for r in rows])
        return pair_credit(x[winter], x[~winter])
    base, adjusted = credit('ndvi'), credit('simple')
    delta = adjusted - base
    if abs(delta.mean()-score['vs_ndvi']) > 1e-12:
        raise ValueError('Pair and rank AUC disagree')
    series = np.array([r['series'] for r in rows])
    a, b = series[winter,None], series[~winter][None,:]
    known = (a != '') & (b != '')
    groups = {'same': known & (a == b), 'different': known & (a != b), 'unknown': ~known}
    for code in sorted(set(series)-{''}):
        groups['same_'+code] = known & (a == code) & (b == code)
        groups['spring_'+code] = known & (b == code)
    for name, mask in groups.items():
        pairs = int(mask.sum())
        if not pairs and '_' in name:
            continue
        nw = int(mask.any(axis=1).sum())
        ns = int(mask.any(axis=0).sum())
        yield dict(year=score['year'], stage=score['stage'], status=score['status'], group=name,
                   winter=nw, spring=ns, pairs=pairs, sparse=(min(nw,ns)<5 or pairs<25),
                   improved=int((delta[mask]>0).sum()), worsened=int((delta[mask]<0).sum()),
                   ndvi=avg(base[mask]), simple=avg(adjusted[mask]), gain=avg(delta[mask]))


def annual(year, spec, predictions, stages, key):
    ids, _, _, _ = q.geometry(year, spec)
    if set(ids) != set(key) or not set(key.values()) <= set(CODES):
        raise ValueError('Incorrect annual key')
    total_winter = sum(CODES[key[i]] == 'winter' for i in ids)
    groups, common = {}, None
    for s, info in stages.items():
        block = [r for r in predictions if r['year'] == year and r['stage'] == s]
        if 'ids' not in info:
            if block:
                raise ValueError('Unexpected forecast for missing date')
            continue
        if [r['parcel'] for r in block] != ids:
            raise ValueError('Missing or repeated forecast')
        groups[s] = [r for r in block if r['eligible']]
        fields = [(r['parcel'],r['common'],r['series']) for r in groups[s]]
        if common is not None and fields != common:
            raise ValueError('Unpaired observations')
        common = fields
    common = common or []
    winter = np.array([CODES[key[i]] == 'winter' for i,_,_ in common], dtype=bool)
    n, m = int(winter.sum()), int((~winter).sum())
    status = ('control' if year == '2021' else 'sparse' if min(n,m) < 10 else
              'complete' if len(groups) == 3 else 'partial')
    header = dict(year=year, status=status, winter=n, spring=m)
    info = dict(**header, winter_start=total_winter, spring_start=len(ids)-total_winter,
                excluded=len(ids)-len(common), pixels=sum(c for _,c,_ in common),
                mapped=sum(bool(k) for _,_,k in common), dates=len(groups),
                missing=' '.join(s for s in STAGES if s not in groups))
    scores, soils = [], []
    for s in STAGES:
        block = groups.get(s, [])
        result = measures(block, winter if block else np.array([],dtype=bool))
        row = dict(**header, stage=s, date=block[0]['date'] if block else
                   w.ref.pass_of(stages[s]['ids'][0])[1] if 'ids' in stages[s] else '',
                   reason=stages[s].get('reason') or ('Class missing' if not min(n,m) else ''),
                   **result)
        scores.append(row)
        if row['simple'] is not None:
            soils.extend(soil_rows(block, winter, row))
    info['mean_gain'] = avg(r['vs_ndvi'] for r in scores) if len(groups)==3 and min(n,m) else None
    return info, scores, soils


def paired(table):
    paired_rows = []
    for y in YEARS:
        block = {r['stage']:r for r in table if r['year']==str(y) and r['simple'] is not None}
        for a,b in PAIRS:
            if a not in block or b not in block:
                continue
            x,z = block[a], block[b]
            paired_rows.append(dict(year=y, status=x['status'], first=a, second=b,
                gain_first=x['vs_ndvi'], gain_second=z['vs_ndvi'],
                first_minus_second=x['vs_ndvi']-z['vs_ndvi'],
                fixed_gain=z['fixed_'+a]-z['ndvi'], changing_penalty=z['simple']-z['fixed_'+a],
                vegetation_change=z['spring_veg']-x['spring_veg'],
                penalty_change=z['spring_penalty']-x['spring_penalty']))
    return paired_rows


def describe(rows):
    out = dict(n=len(rows), simultaneous=sum(r['beats_three'] for r in rows))
    for k in w.REFS:
        changes = [r['vs_'+k] for r in rows]
        counts = [outcome(v) for v in changes]
        out[k] = dict(mean=avg(changes), wins=counts.count('win'), ties=counts.count('tie'),
                      losses=counts.count('loss'))
    return out


def summarize(table, pairs):
    complete = [r for r in table if r['status']=='complete']
    years = sorted({r['year'] for r in complete})
    for y in years:
        if sorted(r['stage'] for r in complete if r['year']==y) != sorted(STAGES):
            raise ValueError('Incomplete year in primary estimate')
    windows = {s:describe([r for r in complete if r['stage']==s]) for s in STAGES}
    recurring = None if len(years)<3 else [
        s for s,d in windows.items() if d['simultaneous']*3 >= 2*len(years)
        and all(d[k]['mean']>0 for k in w.REFS)]
    loo = {}
    if len(years)>1:
        for k in w.REFS:
            vals = [avg(r['vs_'+k] for r in complete if r['year']!=y) for y in years]
            loo[k] = [min(vals),max(vals)]
    timing = []
    for y in years:
        block = [r for r in complete if r['year']==y]
        low = min(block, key=lambda r:r['spring_veg'])
        high = max(block, key=lambda r:r['spring_veg'])
        if high['spring_veg']>low['spring_veg']:
            timing.append(dict(year=y, low=low['stage'], high=high['stage'],
                               low_minus_high=low['vs_ndvi']-high['vs_ndvi']))
    observed = [r for r in table if r['status'] in ('complete','partial') and r['simple'] is not None]
    changes = {}
    for a,b in PAIRS:
        subset = [p for p in pairs if p['status'] in ('complete','partial')
                  and p['first']==a and p['second']==b]
        changes[a+'_'+b] = dict(n=len(subset), green_rises=sum(p['vegetation_change']>0 for p in subset),
            gain_falls=sum(p['first_minus_second']>0 for p in subset),
            both=sum(p['vegetation_change']>0 and p['first_minus_second']>0 for p in subset),
            **{k:avg(p[k] for p in subset) for k in ('gain_first','gain_second','fixed_gain','changing_penalty',
                                                      'vegetation_change','penalty_change')})
    return dict(complete=years, primary=describe(complete), windows=windows, recurring=recurring,
                leave_one_out=loo, timing=timing, supplementary=describe(observed),
                available={s:describe([r for r in observed if r['stage']==s]) for s in STAGES},
                pairs=changes)


def compute():
    predictions, inv = q.replay()
    extra, coverage = april.replay(inv)
    specs = q.rosters()
    fields, table, soils, april_table = [], [], [], []
    for year, spec in specs.items():
        key = DATA/f'{year}-key.json'
        if w.sha(key) != spec['label_sha256']:
            raise ValueError('Crop key mismatch')
        codes = w.prior.read_json(key)
        info, scores, checks = annual(year,spec,predictions,inv['years'][year],codes)
        fields.append(info)
        table.extend(scores)
        soils.extend(checks)
        if year in coverage:
            meta = coverage[year]
            rows = [r for r in extra if r['year']==year and r['eligible']]
            winter = np.array([CODES[codes[r['parcel']]]=='winter' for r in rows],dtype=bool)
            n,m = int(winter.sum()),int((~winter).sum())
            selected = meta.get('index')
            april_table.append(dict(year=year,passes=len(meta['passes']),best=max(meta.get('shares',[]),default=None),
                selected_share=meta['shares'][selected] if selected is not None else None,
                date=w.ref.pass_of(meta['ids'][0])[1] if selected is not None else '',
                status='missing' if selected is None else 'sparse' if min(n,m)<10 else 'supplementary',
                winter=n,spring=m,**measures(rows,winter)))
    with (w.OUT/'scores.csv').open() as stream:
        control = [r for r in csv.DictReader(stream) if r['site']=='Q06']
    for r, saved in zip([r for r in table if r['status']=='control'], control, strict=True):
        if r['date']!=saved['date'] or any(r[k]!=float(saved[k]) for k in w.NAMES):
            raise ValueError('Failed to match 2021 AUCs')
    pairs = paired(table)
    return fields, table, soils, pairs, april_table, summarize(table,pairs)


def report(folder):
    from plot_q06 import render
    fields, scores, soils, pairs, april_table, summary = compute()
    folder.mkdir(exist_ok=True,parents=True)
    for label, records in [('retention',fields),('scores',scores),('series',soils),
                           ('pairs',pairs),('april-coverage',april_table)]:
        w.prior.csv_table(folder/f'{label}.csv',records)
    w.prior.write_json(folder/'summary.json',summary)
    (folder/'timeline.svg').write_text(render(fields,scores))
    print('Complete new seasons', summary['complete'])
    print('Recurring windows',summary['recurring'])
    print('Primary',summary['primary'])


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUT)
    report(parser.parse_args().out)
