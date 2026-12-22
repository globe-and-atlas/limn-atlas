"""Offline, paired validation of predicted loss of Landsat-wet pixels."""
import argparse
import csv
from pathlib import Path

import numpy as np

from water_loss import ROSTER, OUT, DATA, RULES, verify, w, gap
from score_water_date import acquire, classes, measure, METRICS

POLICIES = ['scl','always','dark','anywhere','old_warning']


def evaluate(name,item,valid,scl,n,m,grid):
    ref = classes(grid,valid)
    joint = sum(int(x.sum()) for x in ref['full'])/valid.size
    wet,dry = [int(x.sum()) for x in ref['interior']]
    if joint<.5 or min(wet,dry)<500:
        return [],dict(joint=joint,wet=wet,dry=dry)
    k,q = name.split('-')
    p = item['prediction']
    t = item['trials'][-1]
    maps = dict(scl=scl,always=scl & (n|m))
    for rule in ('dark','anywhere'):
        maps[rule] = scl if p['flags'][rule] else maps['always']
    maps['old_warning'] = maps['always'] if p['old_warning'] else scl
    rows = []
    for region,(a,b) in ref.items():
        row = dict(scene=name,site=ROSTER[k]['site'],region=region,
                   sentinel=t['s']['time'],landsat=t['l']['time'],seconds=gap(t['s'],t['l']),
                   wet=int(a.sum()),dry=int(b.sum()),old_warning=p['old_warning'],**p['flags'])
        for rule in RULES:
            row[rule+'_score'] = p['counts'][rule]/max(1,p['water'])
        for method,mask in maps.items():
            stats = measure(mask,a[valid],b[valid])
            row.update({method+'_'+metric:x for metric,x in stats.items()})
        lost = row['scl_hits']-row['always_hits']
        row.update(lost=lost,loss=lost/row['wet'],harm=100*lost>=row['wet'],
                   severe=20*lost>=row['wet'])
        rows.append(row)
    return rows,None


def replay(out=OUT,data=DATA,year=2024):
    inv = verify(out,data,year)
    refs = w.prior.read_json(out/'references.json')
    if refs['lock']!=w.sha(out/'predictions.json'):
        raise ValueError('Forecast drift')
    rows,excluded = [],{}
    for name,item in inv['scenes'].items():
        if not item['found']:
            excluded[name] = 'No qualifying pair'
            continue
        path = data/(name+'-dea.npz')
        if w.sha(path)!=refs['files'][name]['digest']:
            raise ValueError(name)
        with np.load(path) as z, np.load(data/(name+'.npz')) as b:
            g = b['B03']
            pair,reason = evaluate(name,item,b['valid'],b['scl'],g>b['B08'],g>b['B11'],z['grid'])
        if reason:
            excluded[name] = reason
        rows.extend(pair)
    return rows,excluded


def divide(x,y):
    return np.divide(x,y,out=np.full_like(x,np.nan,dtype=float),where=y>0)


def diagnose(rows,rule,weights,sites):
    membership = np.array([[r['site']==s for r in rows] for s in sites],float)
    y = np.array([r['harm'] for r in rows],bool)
    flag = np.array([r[rule] for r in rows],bool)
    score = np.array([r[rule+'_score'] for r in rows])
    tp,fp,fn,tn = (weights @ (membership @ mask) for mask in
                   (flag&y,flag&~y,~flag&y,~flag&~y))
    delta = score[y,None]-score[None,~y]
    wins = membership[:,y] @ ((delta>0)+.5*(delta==0)) @ membership[:,~y].T
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=divide(tp,tp+fp),
                recall=divide(tp,tp+fn),fpr=divide(fp,fp+tn),
                auc=divide(((weights@wins)*weights).sum(axis=1),(tp+fn)*(fp+tn)))


def interval(values):
    good = values[np.isfinite(values)]
    return dict(bounds=np.percentile(good,[2.5,97.5]).tolist() if good.size else None,
                undefined=int(values.size-good.size))


def summarize_region(rows,sites,boot):
    samples = np.vstack([np.ones(len(sites)),boot])
    results = {}
    aucs = {}
    for rule in RULES:
        scores = diagnose(rows,rule,samples,sites)
        results[rule] = {k:float(v[0]) if np.isfinite(v[0]) else None for k,v in scores.items()}
        results[rule]['intervals'] = {k:interval(v[1:]) for k,v in scores.items() if k in ('precision','recall','auc','fpr')}
        results[rule]['severe_caught'] = sum(r['severe'] and r[rule] for r in rows)
        aucs[rule] = scores['auc']
    diff = aucs['dark']-aucs['anywhere']
    delta = interval(diff[1:])
    affected = sorted({r['site'] for r in rows if r['harm']})
    harm = sum(r['harm'] for r in rows)
    p = results['dark']
    bounds = p['intervals']['auc']['bounds']
    promising = bool(harm>=5 and len(affected)>=3 and (p['precision'] or 0)>=.6
                     and (p['recall'] or 0)>=.75 and bounds and bounds[0]>.5)
    methods = {}
    for method in POLICIES:
        mat = np.array([[np.mean([r[method+'_'+metric] for r in rows if r['site']==s])
                         for metric in METRICS] for s in sites])
        if method=='scl':
            base = mat
        shift = mat-base
        ci = np.percentile(boot@shift/len(sites),[2.5,97.5],axis=0).T
        gain = shift.mean(axis=0)
        methods[method] = dict(passes=sum(r[method+'_passed'] for r in rows),
            means=dict(zip(METRICS,mat.mean(axis=0).tolist())),
            gain=dict(zip(METRICS,gain.tolist())),intervals=dict(zip(METRICS,ci.tolist())),
            supported=bool(ci[0,0]>0 and gain[1]>=0 and gain[2]>=-.005))
    return dict(harm=harm,severe=sum(r['severe'] for r in rows),affected=affected,
                promising=promising,rules=results,methods=methods,auc_gain=delta,
                incremental=bool(delta['bounds'] and delta['bounds'][0]>0))


def summarize(rows,excluded):
    sites = [s['site'] for s in ROSTER.values() if any(r['site']==s['site'] for r in rows)]
    if len(sites)<2:
        raise ValueError('Too few sites')
    draws = np.random.default_rng(20261221).integers(len(sites),size=(20000,len(sites)))
    boot = np.stack([(draws==i).sum(axis=1) for i in range(len(sites))],axis=1)
    result = dict(sites=sites,scenes=len(rows)//2,excluded=excluded)
    for region in ('interior','full'):
        result[region] = summarize_region([r for r in rows if r['region']==region],sites,boot)
    return result


def write(folder,out=OUT,data=DATA,year=2024):
    rows,excluded = replay(out,data,year)
    result = summarize(rows,excluded)
    folder.mkdir(exist_ok=True,parents=True)
    with (folder/'scores.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    w.prior.write_json(folder/'summary.json',result)


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--acquire',type=Path)
    p.add_argument('--out',type=Path,default=OUT)
    args = p.parse_args()
    if args.acquire:
        acquire(args.acquire,out=OUT,data=DATA,roster=ROSTER,check=verify)
    write(args.out)
