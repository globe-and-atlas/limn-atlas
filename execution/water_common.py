"""Supplementary matched-center sensitivity check. Never changes guide rankings."""
import argparse
from pathlib import Path

import numpy as np

from water_transfer import BANDS, DATA, WINDOWS, OUT, guide, w, replay, summary


def matched():
    rows=replay()
    results=[]
    counts={}
    for site in dict.fromkeys(r['site'] for r in rows):
        block=[r for r in rows if r['site']==site]
        if len(block)!=len(WINDOWS):
            continue
        arrays=[]
        for row in block:
            with np.load(DATA/(Path(row['id']).name+'.npz')) as z:
                arrays.append({k:z[k] for k in z.files})
        classes=arrays[0]['classes']
        common=(classes!=0)&np.logical_and.reduce([a['classes']==classes for a in arrays])
        y=classes[common]==1
        n,m=int(y.sum()),int((~y).sum())
        counts[site]=[n,m]
        if min(n,m)<500:
            continue
        for row,a in zip(block,arrays,strict=True):
            keep=common[a['classes']!=0]
            b={k:a[k][keep].astype('float32')/10000 for k in BANDS}
            scores={k:guide.evaluate(x,p,y) for k,(x,p) in guide.classify(b).items()}
            results.append(dict(row,water=n,land=m,scores=scores))
    return dict(counts=counts,summary=summary(results) if results else {})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUT)
    directory=parser.parse_args().out
    directory.mkdir(exist_ok=True,parents=True)
    w.prior.write_json(directory/'common.json',matched())
