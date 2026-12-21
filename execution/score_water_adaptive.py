"""Seal valid reflectances and replay the adaptive benchmark offline."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

from water_adaptive import ROSTER, OUT, plan, seasons
from water_transfer import BANDS, guide, w

DATA = guide.ROOT/'evidence/water-adaptive'
PERU = 'W06-Q1'
BASE = 'NDWI'
PRIMARY = 'Otsu NDWI'


def otsu(x: np.ndarray) -> float:
    """Select the first best histogram boundary, with ties on empty bins."""
    counts, edges = np.histogram(x.astype('float64'), bins=512, range=(-1, 1))
    if counts.sum() != x.size or not x.size:
        raise ValueError('Expected nonempty normalized difference')
    n = counts.cumsum()
    moments = (counts * np.arange(len(counts))).cumsum()
    good = (n > 0) & (n < x.size)
    if not good.any():
        return 0.
    gain = np.zeros(len(counts))
    delta = moments[good].astype(float)*x.size - n[good]*float(moments[-1])
    gain[good] = delta**2 / (n[good]*(x.size-n[good]))
    return float(edges[gain.argmax()+1])


def predict(bands):
    """No reference grid or reference-based filtering enters the histogram."""
    methods = guide.classify(bands)
    nd, fixed = methods['NDWI']
    md, swir = methods['MNDWI']
    tn, tm = otsu(nd), otsu(md)
    return tn, tm, {BASE: fixed, 'MNDWI': swir, 'WRI': methods['WRI'][1],
                    PRIMARY: nd > tn, 'Otsu MNDWI': md > tm,
                    'Guarded': fixed | ((nd > tn) & swir), 'Union': fixed | swir}


def seal(cache: Path):
    if (OUT/'inventory.json').exists():
        raise FileExistsError('Already sealed')
    DATA.mkdir(exist_ok=True, parents=True)
    lock = plan()
    inv = dict(plan=lock, sites=ROSTER, files={}, scenes={})
    old = w.prior.read_json(seasons.OUT/'inventory.json')
    for key in [*ROSTER, 'Peru']:
        known = key == 'Peru'
        folder = guide.ROOT/'evidence/originals-water-seasons-20261221' if known else cache
        code = PERU[:3] if known else key

        def verified(stem):
            path = folder/(stem+'.npz')
            digest = w.sha(path)
            if known and digest != old['files'][path.name]:
                raise ValueError('Historical archive drift')
            inv['files'][('pilot/' if known else '')+path.name] = digest
            with np.load(path) as z:
                if str(z['key']) != stem or str(z['plan']) != (old['plan'] if known else lock):
                    raise ValueError(stem)
                return dict(z)

        grid = verified(code)['grid']
        if grid.shape != (500,500) or not (((grid>=0)&(grid<=100))|(grid==255)).all():
            raise ValueError('Reference grid')
        for q, window in seasons.WINDOWS.items():
            if known and q != 'Q1':
                continue
            name = key+'-'+q
            z = verified(code+'-'+q)
            m = dict(window=list(window), passes=json.loads(str(z['passes'])))
            inv['scenes'][name] = m
            if 'reason' in z:
                m['reason'] = str(z['reason'])
                w.rivals.check_passes(name,m)
                continue
            m['ids'] = z['ids'].tolist()
            w.rivals.check_passes(name,m)
            valid = np.isin(z['SCL'],w.ref.KEEP_SCL)
            for a in w.ref.ASSETS:
                valid &= z[a] > 0
            water, land = w.ref.water_classes(grid,valid,2)
            m.update(water=int(water.sum()), land=int(land.sum()), valid=int(valid.sum()))
            if min(m['water'],m['land']) < 500:
                m['excluded'] = 'Too few labeled pixels'
                continue
            dest = DATA/(name+'.npz')
            np.savez_compressed(dest, classes=(water.astype('uint8')+2*land.astype('uint8'))[valid],
                                **{a:w.prior.pack(z[a][valid]) for a in BANDS})
            m['digest'] = w.sha(dest)
    w.prior.write_json(OUT/'inventory.json',inv)


def replay():
    inv = w.prior.read_json(OUT/'inventory.json')
    expected = {k+'-'+q for k in ROSTER for q in seasons.WINDOWS} | {'Peru-Q1'}
    if inv['plan'] != plan() or inv['sites'] != ROSTER or set(inv['scenes']) != expected:
        raise ValueError('Changed plan')
    rows = []
    for name,m in inv['scenes'].items():
        key,q = name.split('-')
        if m['window'] != list(seasons.WINDOWS[q]):
            raise ValueError(name)
        w.rivals.check_passes(name,m)
        if 'reason' in m or min(m['water'],m['land']) < 500:
            continue
        path = DATA/(name+'.npz')
        if w.sha(path) != m['digest']:
            raise ValueError(name)
        with np.load(path) as z:
            tn,tm,masks = predict({a:z[a].astype('float32')/10000 for a in BANDS})
            classes = z['classes']
        water,land = classes==1,classes==2
        if (classes.size,water.sum(),land.sum()) != (m['valid'],m['water'],m['land']):
            raise ValueError(name)
        for method,mask in masks.items():
            hits, alarm = int(mask[water].sum()), int(mask[land].sum())
            recall, fpr = hits/m['water'], alarm/m['land']
            rows.append(dict(scene=name,site=ROSTER[key]['site'] if key in ROSTER else 'Puno Bay, Peru',
                             quarter=q, method=method, otsu_ndwi=tn, otsu_mndwi=tm,
                             water=m['water'], land=m['land'], hits=hits, alarms=alarm,
                             recall=recall, fpr=fpr, balanced=(recall+1-fpr)/2))
    return rows


def summarize(rows):
    fresh = [r for r in rows if r['scene'] != 'Peru-Q1']
    sites = list(dict.fromkeys(r['site'] for r in fresh))
    if len(sites) < 2:
        raise ValueError('Too few sites')
    baseline = {r['scene']:r for r in fresh if r['method']==BASE}
    samples = np.random.default_rng(20261221).integers(len(sites),size=(20000,len(sites)))
    metrics = ['recall','fpr','balanced']
    def matrix(group):
        return np.array([[np.mean([r[m] for r in group if r['site']==s])
                          for m in metrics] for s in sites])
    base = matrix(list(baseline.values()))
    out = dict(sites=sites, scenes=len(baseline), methods={})
    for method in dict.fromkeys(r['method'] for r in fresh):
        group = [r for r in fresh if r['method']==method]
        if len(group)!=len(baseline) or {r['scene'] for r in group}!=set(baseline):
            raise ValueError(method)
        a = matrix(group)
        diff = a-base
        lo, hi = np.percentile(diff[samples].mean(axis=1),[2.5,97.5],axis=0)
        worst = float(((diff.sum(axis=0)-diff)/(len(sites)-1))[:,2].min())
        out['methods'][method] = dict(
            means=dict(zip(metrics,a.mean(axis=0).tolist())),
            intervals_vs_fixed_ndwi={m:[float(l),float(h)] for m,l,h in zip(metrics,lo,hi)},
            worst_omission_gain=worst,
            severe=[r['scene'] for r in group if r['recall']<.5],
            rescued=[r['scene'] for r in group if baseline[r['scene']]['recall']<.5
                     and r['recall']>=.9 and r['fpr']<=.01],
            new_severe=[r['scene'] for r in group if baseline[r['scene']]['recall']>=.5
                        and r['recall']<.5])
        if method == PRIMARY:
            out['switch'] = bool(len(sites)>=6 and lo[2]>0 and worst>0 and diff[:,1].mean()<=.005)
    out['puno'] = [r for r in rows if r['scene']=='Peru-Q1']
    return out


def write(folder):
    rows = replay()
    result = summarize(rows)
    folder.mkdir(exist_ok=True,parents=True)
    with (folder/'scores.csv').open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    w.prior.write_json(folder/'summary.json',result)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--seal',type=Path)
    parser.add_argument('--out',type=Path,default=OUT)
    args = parser.parse_args()
    if args.seal:
        seal(args.seal)
    else:
        write(args.out)
