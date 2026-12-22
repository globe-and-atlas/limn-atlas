"""Quantify the processing stage at which the old water pixels change band ordering."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from scipy.ndimage import distance_transform_edt

from water_loss_cases import CASES, BANDS, DATA, OUT, old, w, classes


def collect():
    from cctti_ranges import open_band
    dest = OUT/'cog-sources.json'
    if dest.exists():
        raise FileExistsError(dest)
    inv = old.verify()
    w.transfer.configure_remote()
    def read(job):
        key,band = job
        tile = CASES[key].split('/')
        scene = inv['scenes'][key]['trials'][-1]['s']['id']
        href = ('https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/'
                +'/'.join(tile[:5])+'/'+scene+'/'+band+'.tif')
        spec = old.ROSTER[key[:3]]
        size = 500 if band=='B11' else 1000
        with open_band(href) as ds:
            win = ds.window(*spec['bounds'])
            if ds.crs.to_string()!=spec['crs'] or not np.allclose(win.flatten(),
                    [round(win.col_off),round(win.row_off),size,size],atol=1e-5,rtol=0):
                raise ValueError(href)
            values = ds.read(1,window=win)
            if values.shape!=(size,size):
                raise ValueError(href)
        return key,band,href,values
    sources = {k:{} for k in CASES}
    arrays = {k:{} for k in CASES}
    with ThreadPoolExecutor(4) as pool:
        for key,band,href,values in pool.map(read,[(k,a) for k in CASES for a in BANDS]):
            sources[key][band] = href
            arrays[key][band] = values
    for key in CASES:
        path = DATA/('cog-'+key+'.npz')
        np.savez_compressed(path,**arrays[key])
        sources[key]['digest'] = w.sha(path)
    w.prior.write_json(dest,sources)


def load(prefix,name,meta):
    path = DATA/(prefix+'-'+name+'.npz')
    if w.sha(path)!=meta[name]['digest']:
        raise ValueError(name)
    with np.load(path) as z:
        return {k:z[k].astype('int32') for k in z.files}


def on_grid(x,missing):
    valid = x!=missing
    if x.shape==(500,500):
        return np.where(valid,x,np.nan)
    total = np.where(valid,x,0).reshape(500,2,500,2).sum(axis=(1,3))
    count = valid.reshape(500,2,500,2).sum(axis=(1,3))
    return np.divide(total,count,out=np.full(total.shape,np.nan),where=count>0)


def outcome(bands,mask):
    g,n,m = [x[mask] for x in bands]
    if not all(np.isfinite(x).all() for x in (g,n,m)):
        raise ValueError('Missing native subgrid')
    return dict(medians=[float(np.median(a)) for a in (g,n,m)],
                rejected=int(((g<=n)&(g<=m)).sum()),green_nonpositive=int((g<=0).sum()),
                green_one=int((g==1).sum()),all_tied=int(((g==n)&(g==m)).sum()),
                all_one=int(((g==1)&(n==1)&(m==1)).sum()))


def analyze():
    sources = w.prior.read_json(OUT/'case-sources.json')
    cogs = w.prior.read_json(OUT/'cog-sources.json')
    old.verify()
    refs = w.prior.read_json(old.OUT/'references.json')
    result = {}
    for key in CASES:
        native = load('case',key,sources)
        archive = load('cog',key,cogs)
        ref = old.DATA/(key+'-dea.npz')
        if w.sha(ref)!=refs['files'][key]['digest']:
            raise ValueError(key)
        with np.load(old.DATA/(key+'.npz')) as b, np.load(ref) as z:
            valid,scl = b['valid'],b['scl']
            wet,dry = classes(z['grid'],valid)['interior']
            used = [b[k].astype('int32') for k in BANDS]
        original = [native['l2a'+k]-1000 for k in BANDS]
        toa = [native['l1c'+k]-1000 for k in BANDS]
        g,n,m = used
        rejected = (g<=n)&(g<=m)
        water = np.zeros_like(valid)
        water[valid] = scl
        dist = distance_transform_edt(water)[valid]*20
        groups = dict(lost=wet[valid]&scl&rejected,kept=wet[valid]&scl&~rejected,
                      dry=dry[valid]&scl&rejected)
        other = key[:4]+('H1' if key.endswith('H2') else 'H2')
        with np.load(old.DATA/(other+'.npz')) as z:
            common = np.zeros_like(valid)
            common[valid] = groups['lost']
            paired = common[z['valid']] & z['scl']
            og,on,om = [z[k] for k in BANDS]
            result[key] = dict(other=dict(scene=other,valid_water=int(paired.sum()),
                retained=int(((og>on)|(og>om))[paired].sum()),green_median=float(np.median(og[paired]))))
        for group,mask in groups.items():
            report = dict(count=int(mask.sum()),median_distance_m=float(np.median(dist[mask])),
                          beyond_100m=int((dist[mask]>100).sum()),used=outcome(used,mask))
            for label,arr in [('toa',toa),('surface',original),
                              ('floor',[np.where(x==-1000,-1000,np.maximum(x,1)) for x in original]),
                              ('archive',[archive[k] for k in BANDS])]:
                floats = [on_grid(x,0 if label=='archive' else -1000)[valid] for x in arr]
                report[label] = outcome(floats,mask)
                if label=='archive':
                    report[label]['max_grid_difference'] = float(max(
                        np.max(np.abs(x[mask]-y[mask])) for x,y in zip(floats,used)))
            area = np.zeros_like(valid)
            area[valid] = mask
            report['native_checks'] = {}
            for k,x in zip(BANDS,original):
                subset = area if k=='B11' else area.repeat(2,axis=0).repeat(2,axis=1)
                a = x[subset]
                actual = archive[k][subset]
                report['native_checks'][k] = dict(count=int(a.size),nodata=int((a==-1000).sum()),
                    matches_floor=int(((a!=-1000)&(actual==np.maximum(a,1))).sum()),
                    nonpositive=int(((a!=-1000)&(a<=0)).sum()),
                    mapped_to_one=int(((a!=-1000)&(a<=0)&(actual==1)).sum()))
            result[key][group] = report
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--collect',action='store_true')
    p.add_argument('--out',type=Path,default=OUT)
    args=p.parse_args()
    if args.collect:
        collect()
    w.prior.write_json(args.out/'diagnosis.json',analyze())
