"""Predict SCL water-mask failure before collecting any new reference grids."""
import argparse
from pathlib import Path

import numpy as np

from water_choice import guide, seasons, w
import water_choice as choice

OUT = guide.DOCS/'water-warning'
DATA = guide.ROOT/'evidence/water-warning'
SITES = [
    ('Indian River Lagoon, USA',28.12,-80.61),
    ('Barataria Bay, USA',29.41,-89.97),
    ('Laguna de Términos, Mexico',18.62,-91.78),
    ('Ciénaga Grande, Colombia',10.96,-74.36),
    ('Patos Lagoon, Brazil',-32.04,-52.09),
    ('Mar Menor, Spain',37.72,-.80),
    ('Venice Lagoon, Italy',45.43,12.33),
    ('Lake Bardawil, Egypt',31.10,33.18),
    ('Lagos Lagoon, Nigeria',6.51,3.41),
    ('Chilika Lagoon, India',19.74,85.37),
    ('Mekong estuary, Vietnam',10.23,106.73),
    ('Peel Inlet, Australia',-32.57,115.71),
    ('Lake Havasu, USA',34.45,-114.36),
    ('Lake Lanier, USA',34.23,-83.97),
    ('Lake Arenal, Costa Rica',10.48,-84.76),
    ('Lake Villarrica, Chile',-39.26,-72.19),
    ('Lake Junín, Peru',-11.04,-76.11),
    ('Lake Neuchâtel, Switzerland',46.98,6.94),
    ('Lake Ohrid, North Macedonia',41.10,20.79),
    ('Lake Turkana, Kenya',3.51,35.88),
    ('Lake Volta, Ghana',6.31,.06),
    ('Lake Taal, Philippines',14.03,120.98),
    ('Lake Inawashiro, Japan',37.53,140.09),
    ('Lake Wakatipu, New Zealand',-45.04,168.66),
]
ROSTER = seasons.roster(SITES)
CONFIG = dict(out=OUT,data=DATA,roster=ROSTER)


def forecast(valid, n, m, scl):
    """Only valid pixel geometry and three candidate water masks."""
    water = np.zeros_like(valid,dtype=bool)
    water[valid] = scl
    edges = sum(int((np.diff(water,axis=i) & ~np.diff(valid,axis=i)).sum()) for i in (0,1))
    disputed = int((scl & ~n & ~m).sum())
    land = int((~scl).sum())
    denom = max(land,1)
    disagreement = 50*disputed >= denom
    complex_edge = 25*edges >= denom
    return dict(land=land,disputed=disputed,edges=edges,disagreement=disagreement,
                boundary=complex_edge,warning=disagreement and complex_edge,
                risk=min(50*disputed,25*edges)/denom)


def forecasts(inv):
    result = {}
    for name,item in inv['scenes'].items():
        if 'reason' not in item:
            valid,n,m,_ = choice.inspect(name,item,DATA)
            with np.load(DATA/(name+'.npz')) as z:
                result[name] = forecast(valid,n,m,z['scl'])
    return result


def verify():
    inv = choice.verify(**CONFIG)
    if forecasts(inv)!=w.prior.read_json(OUT/'warnings.json'):
        raise ValueError('Changed warnings')
    return inv


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['imagery','labels'])
    p.add_argument('--cache',type=Path,required=True)
    args=p.parse_args()
    if args.stage=='imagery':
        choice.fetch(args.cache,**CONFIG)
        choice.freeze(args.cache,**CONFIG)
        w.prior.write_json(OUT/'warnings.json',forecasts(choice.verify(**CONFIG)))
    else:
        verify()
        choice.fetch(args.cache,labels=True,**CONFIG)
