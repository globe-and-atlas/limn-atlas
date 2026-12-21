"""Offline comparison of a preselected water mask with direct Sentinel-2 SCL."""
import argparse
import csv
from pathlib import Path

import numpy as np

from water_scl import OUT, DATA, ROSTER, N, M, choice, select, verify, w
from score_water_choice import measure

SCL, SELECTOR = 'SCL', 'selector'
METHODS = (SCL, N, M, SELECTOR)
METRICS = ('passed', 'balanced', 'recall', 'fpr')


def locks():
    return {k:w.sha(OUT/k) for k in ('decisions.json','predictions.json')}


def seal(cache: Path):
    """Keep occurrence separate from the precommitted optical grids."""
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


def score(name, pred, n, m, scl, water, land):
    key,q = name.split('-')
    method = select(pred)
    masks = {N:n,M:m,SCL:scl}
    row = dict(scene=name,site=ROSTER[key]['site'],quarter=q,
               water=int(water.sum()),land=int(land.sum()),flag=pred['flag'],
               choice=method,decision=pred['flag'] and pred['closer'] is not None)
    for k in METHODS:
        stats = measure(masks[method if k==SELECTOR else k],water,land)
        row.update({k+'_'+metric:x for metric,x in stats.items()})
    return row


def replay():
    inv = verify()
    refs = w.prior.read_json(OUT/'references.json')
    if locks()!=refs['locks']:
        raise ValueError('Prediction lock changed')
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
        valid,n,m,pred = choice.inspect(name,item,DATA)
        water,land = w.ref.water_classes(grids[name.split('-')[0]],valid,2)
        if min(water.sum(),land.sum())<500:
            excluded[name] = dict(water=int(water.sum()),land=int(land.sum()))
            continue
        with np.load(DATA/(name+'.npz')) as z:
            rows.append(score(name,pred,n,m,z['scl'],water[valid],land[valid]))
    return rows,excluded


def contrast(rows, matrices, draws, method, base):
    """Differences are signed method minus baseline, even for false alarms."""
    shift = matrices[method]-matrices[base]
    gains = shift.mean(axis=0)
    intervals = np.percentile(shift[draws].mean(axis=1),[2.5,97.5],axis=0).T
    omitted = (shift.sum(axis=0)-shift)/(len(shift)-1)
    meaningful = (len(shift)>=12 and gains[0]>=.03 and intervals[0,0]>0
                  and omitted[:,0].min()>0 and gains[1]>=0)
    def rescued(a,b):
        return [r['scene'] for r in rows if r[a+'_passed'] and not r[b+'_passed']]
    return dict(saved=rescued(method,base),lost=rescued(base,method),
                change=dict(zip(METRICS,gains.tolist())),
                intervals=dict(zip(METRICS,intervals.tolist())),
                worst_omission=float(omitted[:,0].min()),meets_bar=bool(meaningful))


def summarize(rows, excluded):
    sites = [s['site'] for s in ROSTER.values() if any(r['site']==s['site'] for r in rows)]
    if len(sites)<2:
        raise ValueError('Insufficient sites')
    draws = np.random.default_rng(20261221).integers(len(sites),size=(20000,len(sites)))
    matrices,methods = {},{}
    for method in METHODS:
        values = np.array([[np.mean([r[method+'_'+metric] for r in rows if r['site']==site])
                            for metric in METRICS] for site in sites])
        matrices[method] = values
        methods[method] = dict(passes=sum(r[method+'_passed'] for r in rows),
                               means=dict(zip(METRICS,values.mean(axis=0).tolist())),
                               site_pass_rates=dict(zip(sites,values[:,0].tolist())))
    calls = [r for r in rows if r['decision']]
    preferred = [r['selector_balanced']-r[(M if r['choice']==N else N)+'_balanced'] for r in calls]
    tests = {a+'_vs_'+b:contrast(rows,matrices,draws,a,b)
             for a,b in [(SELECTOR,SCL),(SELECTOR,N),(SCL,N)]}
    return dict(sites=sites,scenes=len(rows),excluded=excluded,methods=methods,tests=tests,
                switches=[r['scene'] for r in rows if r['choice']==M],
                flags=sum(r['flag'] for r in rows),decisions=len(calls),
                higher=sum(x>0 for x in preferred),ties=sum(x==0 for x in preferred),
                recommend=tests['selector_vs_SCL']['meets_bar'] and tests['selector_vs_NDWI']['meets_bar'])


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
