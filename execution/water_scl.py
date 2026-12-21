"""Apply the locked water selector to new scenes before reference retrieval."""
import argparse
from pathlib import Path

import water_choice as choice
from water_choice import N, M, seasons, guide, w

OUT = guide.DOCS/'water-scl'
DATA = guide.ROOT/'evidence/water-scl'
SITES = [
    ('Lake Okeechobee, USA',26.82,-80.66),
    ('Lake Tahoe, USA',38.96,-119.97),
    ('Lake Champlain, USA',44.47,-73.23),
    ('Lake Chapala, Mexico',20.28,-103.20),
    ('Lake Nicaragua, Nicaragua',11.91,-85.93),
    ('Lake Valencia, Venezuela',10.15,-67.72),
    ('Lake Guaíba, Brazil',-30.06,-51.24),
    ('Lake Constance, Germany',47.66,9.19),
    ('Lake Trasimeno, Italy',43.13,12.06),
    ('Lake Van, Türkiye',38.51,43.31),
    ('Lake Ziway, Ethiopia',7.93,38.74),
    ('Lake Tanganyika, Tanzania',-4.89,29.62),
    ('Lake Kariba, Zimbabwe',-16.53,28.77),
    ('Lake Manzala, Egypt',31.27,32.22),
    ('Lake Bhopal, India',23.25,77.35),
    ('Lake Kasumigaura, Japan',36.07,140.24),
    ('Songkhla Lake, Thailand',7.18,100.57),
    ('Lake Illawarra, Australia',-34.54,150.85),
]
ROSTER = seasons.roster(SITES)
CONFIG = dict(out=OUT,data=DATA,roster=ROSTER)


def select(pred):
    return M if pred['flag'] and pred['closer']==M else N


def decisions(inv):
    return {k:select(v['prediction']) for k,v in inv['scenes'].items() if 'prediction' in v}


def verify():
    inv = choice.verify(**CONFIG)
    if decisions(inv)!=w.prior.read_json(OUT/'decisions.json'):
        raise ValueError('Changed selection')
    return inv


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['imagery','labels'])
    p.add_argument('--cache',type=Path,required=True)
    args=p.parse_args()
    if args.stage=='imagery':
        choice.fetch(args.cache,**CONFIG)
        choice.freeze(args.cache,**CONFIG)
        w.prior.write_json(OUT/'decisions.json',decisions(choice.verify(**CONFIG)))
    else:
        verify()
        choice.fetch(args.cache,labels=True,**CONFIG)
