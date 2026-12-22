"""Temporal replication of the locked damage rule on the 2025 acquisitions."""
import argparse
from functools import partial
from pathlib import Path

import water_loss as trial
from water_date import guide, remote, search
from score_water_loss import acquire, write

OUT = guide.DOCS/'water-loss-2025'
DATA = guide.ROOT/'evidence/water-loss-2025'
check = partial(trial.verify,OUT,DATA,2025)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['imagery','labels','replay'])
    p.add_argument('--cache',type=Path)
    p.add_argument('--out',type=Path,default=OUT)
    args=p.parse_args()
    if args.stage!='replay' and args.cache is None:
        p.error('Provide --cache for acquisition')
    if args.stage=='imagery':
        remote(args.cache,partial(search,sites=trial.SITES,months=(4,9),lock=trial.plan(OUT),year=2025),
               trial.ROSTER)
        trial.freeze(args.cache,OUT,DATA)
        check()
    else:
        if args.stage=='labels':
            acquire(args.cache,out=OUT,data=DATA,roster=trial.ROSTER,check=check)
        write(args.out,OUT,DATA,2025)
