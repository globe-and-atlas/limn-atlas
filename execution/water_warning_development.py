"""Rebuild the separate design sample from four earlier private water archives."""
import argparse
import csv
from pathlib import Path

import numpy as np

from score_water_choice import measure
from water_warning import forecast, guide, w


def development():
    for study in ('choice','scl','seasons','adaptive'):
        source = guide.ROOT/'evidence'/('originals-water-'+study+'-20261221')
        doc = guide.DOCS/('water-'+study)
        if study in ('choice','scl'):
            optical = w.prior.read_json(doc/'predictions.json')
            refs = w.prior.read_json(doc/'references.json')
            hashes = {k+'.npz':r['source'] for k,r in refs['files'].items()}
            hashes.update({k+'.npz':r['source'] for k,r in optical['scenes'].items()})
        else:
            hashes = w.prior.read_json(doc/'inventory.json')['files']
        for name,digest in sorted(hashes.items()):
            if not name.startswith('W') or '-Q' not in name:
                continue
            path,ref = source/name,source/(name[:3]+'.npz')
            if w.sha(path)!=digest or w.sha(ref)!=hashes[ref.name]:
                raise ValueError(name)
            with np.load(path) as z:
                if 'reason' in z:
                    continue
                v = np.isin(z['SCL'],w.ref.KEEP_SCL)
                for a in w.ref.ASSETS:
                    v &= z[a]>0
                n,m,s = (z['B03']>z['B08'])[v],(z['B03']>z['B11'])[v],z['SCL'][v]==6
            with np.load(ref) as z:
                water,land = w.ref.water_classes(z['grid'],v,2)
            if min(water.sum(),land.sum())>=500:
                yield dict(study=study,scene=path.stem,**forecast(v,n,m,s),
                           **measure(s,water[v],land[v]))


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out',type=Path,required=True)
    rows = list(development())
    with parser.parse_args().out.open('w',newline='') as f:
        writer = csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
