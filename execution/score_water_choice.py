"""Audit sealed index-failure predictions against historical water occurrence."""
import argparse
import csv
from pathlib import Path

import numpy as np

from water_choice import DATA, OUT, ROSTER, N, M, inspect, plan, verify, w

RULES = {'primary': ('closer', True), 'area': ('larger', True),
         'ungated_scl': ('closer', False), 'ungated_area': ('larger', False)}


def seal(cache):
    """Archive reference grids independently from the imagery inputs."""
    dest = OUT/'references.json'
    if dest.exists():
        raise FileExistsError(dest)
    verify()
    refs = dict(predictions=w.sha(OUT/'predictions.json'), files={})
    for k in ROSTER:
        src = cache/(k+'.npz')
        with np.load(src) as z:
            if str(z['plan'])!=plan() or str(z['key'])!=k:
                raise ValueError(k)
            g = z['grid']
            if g.shape!=(500,500) or not (((g>=0)&(g<=100))|(g==255)).all():
                raise ValueError(k)
            path = DATA/(k+'.npz')
            np.savez_compressed(path,grid=g.astype('uint8'))
            refs['files'][k] = dict(source=w.sha(src),digest=w.sha(path))
    w.prior.write_json(dest,refs)


def measure(mask, water, land):
    hits, alarms = int(mask[water].sum()), int(mask[land].sum())
    recall, fpr = hits/int(water.sum()), alarms/int(land.sum())
    return dict(hits=hits,alarms=alarms,recall=recall,fpr=fpr,
                passed=recall>=.9 and fpr<=.01,balanced=(recall+1-fpr)/2)


def evaluate(name, pred, masks, water, land):
    site,q = name.split('-')
    scores = {k:measure(mask,water,land) for k,mask in masks.items()}
    n,m = scores[N]['passed'],scores[M]['passed']
    actual = ('neither' if n else 'both') if n==m else (M if n else N)
    row = dict(scene=name,site=ROSTER[site]['site'],quarter=q,water=int(water.sum()),
               land=int(land.sum()),flag=pred['flag'],failed=actual,
               disagreement=pred['different']/max(1,pred['union']))
    for method,(which,gate) in RULES.items():
        chosen = pred[which] if not gate or pred['flag'] else None
        row[method] = {M:N,N:M,None:'abstain'}[chosen]  # index predicted to fail
    for k,score in scores.items():
        row.update({k+'_'+metric:x for metric,x in score.items()})
    return row


def replay():
    inv = verify()
    refs = w.prior.read_json(OUT/'references.json')
    if w.sha(OUT/'predictions.json')!=refs['predictions']:
        raise ValueError('Forecast drift')
    grids = {}
    for k in ROSTER:
        path = DATA/(k+'.npz')
        if w.sha(path)!=refs['files'][k]['digest']:
            raise ValueError(k)
        with np.load(path) as z:
            grids[k] = z['grid']
    rows,excluded = [],{}
    for name,item in inv['scenes'].items():
        if 'reason' in item:
            excluded[name] = item['reason']
            continue
        valid,n,m,pred = inspect(name,item)
        water,land = w.ref.water_classes(grids[name.split('-')[0]],valid,2)
        if min(water.sum(),land.sum())<500:
            excluded[name] = dict(water=int(water.sum()),land=int(land.sum()))
            continue
        rows.append(evaluate(name,pred,{N:n,M:m,'union':n|m},water[valid],land[valid]))
    return rows,excluded


def diagnose(rows, rule):
    calls = [r for r in rows if r[rule]!='abstain']
    exclusive = [r for r in rows if r['failed'] in (N,M)]
    correct = [r for r in calls if r[rule]==r['failed']]
    directions = {k:sum(r[rule]==k for r in correct) for k in (N,M)}
    constant = {k:sum(r['failed']==k for r in calls) for k in (N,M)}
    sites = len({r['site'] for r in calls})
    good = (len(calls)>=10 and sites>=6 and min(directions.values())>=2
            and len(correct)>=.75*len(calls) and len(correct)>=.5*len(exclusive)
            and len(correct)>max(constant.values()))
    return dict(calls=len(calls),sites=sites,abstain=len(rows)-len(calls),
                correct=len(correct),directions=directions,constant=constant,
                precision=len(correct)/len(calls) if calls else None,
                coverage=len(correct)/len(exclusive) if exclusive else None,
                promising=good,confusion={
                    actual:{call:sum(r['failed']==actual and r[rule]==call for r in rows)
                            for call in (N,M,'abstain')}
                    for actual in (N,M,'both','neither')})


def summarize(rows, excluded):
    sites = [s['site'] for s in ROSTER.values() if any(r['site']==s['site'] for r in rows)]
    if len(sites)<2:
        raise ValueError('Insufficient locations')
    counts = {k:sum(r['failed']==k for r in rows) for k in (N,M,'both','neither')}
    warnings = {k:sum(r['failed']==k and r['flag'] for r in rows) for k in counts}
    out = dict(sites=sites,scenes=len(rows),excluded=excluded,failures=counts,flags=warnings,
               rules={rule:diagnose(rows,rule) for rule in RULES},policies={})
    out['severe'] = {k:[r['scene'] for r in rows if r[k+'_recall']<.5] for k in (N,M)}
    rng = np.random.default_rng(20261221)
    draws = rng.integers(len(sites),size=(20000,len(sites)))
    for policy in [N,M,'union',*RULES,'oracle']:
        def pick(r):
            if policy=='oracle':
                return max((N,M),key=lambda k:(r[k+'_passed'],r[k+'_balanced']))
            if policy in RULES:
                return M if r[policy]==N else N
            return policy
        def pair(r):
            return [r[pick(r)+'_passed'],r[pick(r)+'_balanced']]
        matrix = np.array([np.mean([pair(r) for r in rows if r['site']==s],axis=0) for s in sites])
        if policy==N:
            base = matrix
        shift = matrix-base
        interval = np.percentile(shift[draws].mean(axis=1),[2.5,97.5],axis=0)
        passes = [r for r in rows if pair(r)[0]]
        out['policies'][policy] = dict(
            passed=len(passes),rate=float(matrix[:,0].mean()),balanced=float(matrix[:,1].mean()),
            gain=shift.mean(axis=0).tolist(),intervals=interval.T.tolist(),
            saved=[r['scene'] for r in passes if not r['NDWI_passed']],
            lost=[r['scene'] for r in rows if r['NDWI_passed'] and not pair(r)[0]])
    p = out['policies']['primary']
    out['deploy'] = out['rules']['primary']['promising'] and p['intervals'][0][0]>0 and p['gain'][1]>=0
    return out


def write(folder):
    rows,excluded = replay()
    result = summarize(rows,excluded)
    folder.mkdir(exist_ok=True,parents=True)
    with (folder/'scores.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    w.prior.write_json(folder/'summary.json',result)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seal',type=Path)
    parser.add_argument('--out',type=Path,default=OUT)
    args = parser.parse_args()
    if args.seal:
        seal(args.seal)
    write(args.out)
