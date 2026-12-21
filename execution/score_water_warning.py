"""Replay the precommitted SCL failure warnings and two fallback policies."""
import argparse
import csv
from pathlib import Path

import numpy as np

from water_warning import OUT, DATA, ROSTER, choice, verify, w
from score_water_choice import measure

METHODS = ('scl','remove','ndwi')
METRICS = ('passed','balanced','recall','fpr')
RULES = ('warning','disagreement','boundary')


def locks():
    return {k:w.sha(OUT/k) for k in ('warnings.json','predictions.json')}


def seal(cache: Path):
    """Archive only reference grids here. Optical inputs were already sealed."""
    dest = OUT/'references.json'
    if dest.exists():
        raise FileExistsError(dest)
    inv = verify()
    refs = dict(locks=locks(),files={})
    for k in ROSTER:
        src = cache/(k+'.npz')
        with np.load(src) as z:
            if str(z['plan'])!=inv['plan'] or str(z['key'])!=k:
                raise ValueError(k)
            g = z['grid']
            if g.shape!=(500,500) or not (((g>=0)&(g<=100))|(g==255)).all():
                raise ValueError(k)
            path = DATA/(k+'.npz')
            np.savez_compressed(path,grid=g.astype('uint8'))
            refs['files'][k] = dict(source=w.sha(src),digest=w.sha(path))
    w.prior.write_json(dest,refs)


def evaluate(name, pred, n, m, scl, water, land):
    k,q = name.split('-')
    row = dict(scene=name,site=ROSTER[k]['site'],quarter=q,
               group='coastal' if int(k[1:])<=12 else 'inland',
               reference_water=int(water.sum()),reference_land=int(land.sum()),**pred)
    masks = dict(scl=scl,remove=scl & (n|m) if pred['warning'] else scl,
                 ndwi=n if pred['warning'] else scl)
    for key,mask in masks.items():
        row.update({key+'_'+metric:x for metric,x in measure(mask,water,land).items()})
    row['failure'] = not row['scl_passed']
    return row


def replay():
    inv = verify()
    refs = w.prior.read_json(OUT/'references.json')
    if locks()!=refs['locks']:
        raise ValueError('Forecast drift')
    warnings = w.prior.read_json(OUT/'warnings.json')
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
        valid,n,m,_ = choice.inspect(name,item,DATA)
        water,land = w.ref.water_classes(grids[name.split('-')[0]],valid,2)
        if min(water.sum(),land.sum())<500:
            excluded[name] = dict(water=int(water.sum()),land=int(land.sum()))
            continue
        with np.load(DATA/(name+'.npz')) as z:
            rows.append(evaluate(name,warnings[name],n,m,z['scl'],water[valid],land[valid]))
    return rows,excluded


def ratio(a,b):
    return np.divide(a,b,out=np.full_like(a,np.nan,dtype=float),where=b>0)


def diagnostics(rows,sites,weights,rule='warning'):
    """Rows of weights contain site multiplicities. Pair ties count as half."""
    membership = np.array([[r['site']==s for r in rows] for s in sites],dtype=float)
    y = np.array([r['failure'] for r in rows],dtype=bool)
    flag = np.array([r[rule] for r in rows],dtype=bool)
    if rule=='warning':
        score = np.array([r['risk'] for r in rows])
    else:
        feature = {'disagreement':'disputed','boundary':'edges'}[rule]
        score = np.array([r[feature]/max(1,r['land']) for r in rows])
    cases,controls = membership[:,y],membership[:,~y]
    delta = score[y,None]-score[None,~y]
    wins = cases @ ((delta>0)+.5*(delta==0)) @ controls.T
    tp,fp,fn,tn = (weights @ (membership @ mask) for mask in
                   (flag&y,flag&~y,~flag&y,~flag&~y))
    precision = ratio(tp,tp+fp)
    prevalence = ratio(tp+fn,tp+fp+fn+tn)
    return dict(tp=tp,fp=fp,fn=fn,tn=tn,precision=precision,prevalence=prevalence,
                lift=precision-prevalence,recall=ratio(tp,tp+fn),fpr=ratio(fp,fp+tn),
                specificity=ratio(tn,tn+fp),
                auroc=ratio(((weights@wins)*weights).sum(axis=1),(tp+fn)*(fp+tn)))


def points(stats,i=0):
    return {k:float(v[i]) if np.isfinite(v[i]) else None for k,v in stats.items()}


def interval(values):
    finite = values[np.isfinite(values)]
    return dict(bounds=np.percentile(finite,[2.5,97.5]).tolist() if finite.size else None,
                undefined=int(values.size-finite.size))


def policy(rows,sites,boot):
    methods = {}
    for key in METHODS:
        matrix = np.array([[np.mean([r[key+'_'+metric] for r in rows if r['site']==site])
                            for metric in METRICS] for site in sites])
        if key=='scl':
            base = matrix
        shift = matrix-base
        samples = boot @ shift / len(sites)
        methods[key] = dict(passes=sum(r[key+'_passed'] for r in rows),
            means=dict(zip(METRICS,matrix.mean(axis=0).tolist())),
            changes=dict(zip(METRICS,shift.mean(axis=0).tolist())),
            intervals={metric:interval(samples[:,j]) for j,metric in enumerate(METRICS)},
            saved=[r['scene'] for r in rows if r['failure'] and r[key+'_passed']],
            lost=[r['scene'] for r in rows if not r['failure'] and not r[key+'_passed']])
    return methods


def summarize(rows,excluded):
    sites = [s['site'] for s in ROSTER.values() if any(r['site']==s['site'] for r in rows)]
    count = len(sites)
    if count<2:
        raise ValueError('Too few sites')
    draws = np.random.default_rng(20261221).integers(count,size=(20000,count))
    boot = np.stack([(draws==i).sum(axis=1) for i in range(count)],axis=1)
    full = np.ones((1,count))
    rules = {k:points(diagnostics(rows,sites,full,k)) for k in RULES}
    strata = {}
    for group in ('coastal','inland'):
        subset = {r['site'] for r in rows if r['group']==group}
        weights = np.array([[s in subset for s in sites]],dtype=float)
        strata[group] = points(diagnostics(rows,sites,weights))
    intervals = {k:interval(v) for k,v in diagnostics(rows,sites,boot).items()}
    omissions = diagnostics(rows,sites,1-np.eye(count))
    failed = sorted({r['site'] for r in rows if r['failure']})
    detected = sorted({r['site'] for r in rows if r['failure'] and r['warning']})
    p = rules['warning']
    bounds = intervals['auroc']['bounds']
    good = bool(p['tp']+p['fn']>=10 and len(failed)>=5 and len(detected)>=4
                and p['recall']>=.6 and (p['precision'] or 0)>=.5
                and (omissions['lift']>0).all() and bounds and bounds[0]>.5)
    methods = policy(rows,sites,boot)
    removal = methods['remove']
    deploy = good and removal['intervals']['passed']['bounds'][0]>0 and removal['changes']['balanced']>=0
    return dict(sites=sites,scenes=len(rows),excluded=excluded,fail_sites=failed,
                detected_sites=detected,miss_water=sum(r['scl_recall']<.9 for r in rows),
                excess_land=sum(r['scl_fpr']>.01 for r in rows),rules=rules,strata=strata,
                intervals=intervals,omissions={s:points(omissions,i) for i,s in enumerate(sites)},
                methods=methods,promising=good,automatic_removal=deploy)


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
