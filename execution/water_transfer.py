"""Freeze the aligned seasonal samples, then replay scores without network access."""
import argparse
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image

from water_seasons import DATA, WEB, OUT, WINDOWS, guide, plan, roster, w

BANDS = ('B03','B04','B08','B11')
METHODS = ('NDWI','MNDWI','WRI')
EXPECTED = dict(auc='NDWI',hit='WRI',falseAlarm='NDWI')


def freeze(cache: Path):
    if (OUT/'inventory.json').exists():
        raise FileExistsError('Use replay on sealed inventory')
    DATA.mkdir(parents=True,exist_ok=True)
    WEB.mkdir(parents=True,exist_ok=True)
    lock = plan()
    manifest = dict(plan=lock,sites=roster(),files={},windows={})
    for k in roster():
        ref = cache/(k+'.npz')
        manifest['files'][ref.name] = w.sha(ref)
        with np.load(ref) as z:
            if str(z['key'])!=k or str(z['plan'])!=lock:
                raise ValueError(k)
            grid = z['grid']
            if grid.shape!=(500,500) or not (((grid>=0)&(grid<=100))|(grid==255)).all():
                raise ValueError('Invalid JRC grid')
        for q,window in WINDOWS.items():
            name=k+'-'+q
            src=cache/(name+'.npz')
            manifest['files'][src.name]=w.sha(src)
            with np.load(src) as z:
                if str(z['key'])!=name or str(z['plan'])!=lock:
                    raise ValueError(name)
                m=dict(window=list(window),passes=json.loads(str(z['passes'])))
                manifest['windows'][name]=m
                if 'reason' in z:
                    m['reason']=str(z['reason'])
                    w.rivals.check_passes(name,m)
                    continue
                m['ids']=z['ids'].tolist()
                w.rivals.check_passes(name,m)
                b={a:z[a] for a in w.ref.ASSETS}
            valid=np.isin(b['SCL'],w.ref.KEEP_SCL)
            for a,x in b.items():
                if x.shape!=grid.shape:
                    raise ValueError(name)
                valid &= x>0
            target,land=w.ref.water_classes(grid,valid,2)
            m.update(water=int(target.sum()),land=int(land.sum()))
            if min(m['water'],m['land'])<500:
                m['excluded']='Too few labeled pixels'
                continue
            mask=target|land
            path=DATA/src.name
            np.savez_compressed(path,classes=target.astype('uint8')+2*land.astype('uint8'),
                                **{a:w.prior.pack(b[a][mask]) for a in BANDS})
            m['digest']=w.sha(path)
            photo=WEB/(name+'.jpg')
            rgb=np.stack([b[a] for a in ('B04','B03','B02')],axis=-1)
            Image.fromarray((np.clip(rgb*3.5,0,1)*255).astype('uint8')).save(photo,quality=89)
            m['photo']=w.sha(photo)
    w.prior.write_json(OUT/'inventory.json',manifest)


def replay(web=None):
    inv=w.prior.read_json(OUT/'inventory.json')
    if inv['plan']!=plan() or inv['sites']!=roster() or len(inv['windows'])!=40:
        raise ValueError('Changed plan')
    rows=[]
    for k,spec in roster().items():
        for q,window in WINDOWS.items():
            name=k+'-'+q
            m=inv['windows'][name]
            if m['window']!=list(window):
                raise ValueError(name)
            w.rivals.check_passes(name,m)
            if 'reason' in m:
                continue
            if min(m['water'],m['land'])<500:
                if 'excluded' not in m:
                    raise ValueError(name)
                continue
            path=DATA/(name+'.npz')
            if w.sha(path)!=m['digest'] or w.sha(WEB/(name+'.jpg'))!=m['photo']:
                raise ValueError('Changed samples or image '+name)
            with np.load(path) as z:
                c=z['classes']
                b={a:z[a].astype('float32')/10000 for a in BANDS}
            if (c.shape!=(500,500) or not np.isin(c,[0,1,2]).all()
                    or (c==1).sum()!=m['water'] or (c==2).sum()!=m['land']):
                raise ValueError(name)
            mask=c!=0
            y=c[mask]==1
            scores={}
            for key,(value,pred) in guide.classify(b).items():
                scores[key]=guide.evaluate(value,pred,y)
                if web:
                    pixels=np.zeros(c.shape,dtype='uint8')
                    pixels[mask]=1+2*y.astype('uint8')+pred
                    image=Image.fromarray(pixels)
                    image.putpalette([31,42,53,65,85,95,255,125,93,255,207,93,56,222,213])
                    image.save(web/f'{name}-{key}.png',optimize=True)
            rows.append(dict(id='seasons/'+name,site=spec['site'],quarter=q,tiles=m['ids'],
                             water=m['water'],land=m['land'],scores=scores))
    return rows


def matrix(rows,metric):
    result=[]
    for site in dict.fromkeys(r['site'] for r in rows):
        values=[]
        for r in rows:
            if r['site']==site:
                denom={'auc':1,'hit':r['water'],'falseAlarm':r['land']}[metric]
                values.append([r['scores'][k][metric]/denom for k in METHODS])
        result.append(np.mean(values,axis=0))
    return np.array(result).reshape(-1,len(METHODS))


def summary(rows):
    report={}
    complete=[r for r in rows if sum(t['site']==r['site'] for t in rows)==4]
    for metric,original in EXPECTED.items():
        a=matrix(rows,metric)
        n=len(a)
        if not n:
            raise ValueError('No eligible sites')
        sign=-1 if metric=='falseAlarm' else 1
        means=a.mean(axis=0)
        first=int(np.argmax(sign*means))
        def per(group):
            mat=matrix(group,metric)
            return dict(n=len(mat),means=mat.mean(axis=0).tolist() if len(mat) else [])
        quarters={q:per([r for r in rows if r['quarter']==q]) for q in WINDOWS}
        rivals=[j for j in range(len(METHODS)) if j!=first]
        consistent=all(v['n'] and all(sign*(v['means'][first]-v['means'][j])>0 for j in rivals)
                       for v in quarters.values())
        draws=np.random.default_rng(20261221).integers(0,n,(20000,n))
        bounds={}
        for j in rivals:
            delta=sign*(a[:,first]-a[:,j])
            bounds[METHODS[j]]=np.percentile(delta[draws].mean(axis=1),[2.5,97.5]).tolist()
        stable=sum(all(v[first]>v[j] for j in rivals) for v in sign*(a.sum(axis=0)-a))
        report[metric]=dict(sites=n,order=METHODS,means=means.tolist(),leader=METHODS[first],
            retained=bool(means[first]==means[METHODS.index(original)]),quarters=quarters,
            complete=per(complete),intervals=bounds,stable=int(stable),
            robust=bool(n>=6 and stable==n and consistent and all(v[0]>0 for v in bounds.values())))
    return report


def write(web,folder):
    web.mkdir(parents=True,exist_ok=True)
    folder.mkdir(parents=True,exist_ok=True)
    rows=replay(web)
    (web/'data.js').write_text('window.seasonalWater = '+json.dumps(rows,indent=2)+';\n')
    w.prior.write_json(folder/'summary.json',summary(rows))
    w.prior.csv_table(folder/'scores.csv',[dict(scene=r['id'],site=r['site'],quarter=r['quarter'],
        tiles=' '.join(r['tiles']),water=r['water'],land=r['land'],method=k,**v)
        for r in rows for k,v in r['scores'].items()])
    print(len(rows),'eligible scenes')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze',type=Path)
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    if args.freeze:
        freeze(args.freeze)
    else:
        write(args.out or WEB,args.out or OUT)
