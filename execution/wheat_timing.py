"""Acquire representative passes and seal choices before any crop-code join."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path

import numpy as np

import wheat_blind as w
from wheat_timing_model import DATA, OUT, ROSTER, forecast, nearest

PLAN = '875ccf93d9f404bebc0d7fedb6a63c65cced8dd39f442eb99983c88426385dfd'
FORECAST = '4a5017ebd534f5faf4e359f00390469fa546cd973723570da590cd4d9389a6a5'
DATES = ('early','middle','late')


def roster():
    if w.sha(OUT/'protocol.md')!=PLAN or w.sha(OUT/'sites.json')!=ROSTER:
        raise ValueError('Study plan or roster changed')
    if w.sha(OUT/'forecast.json')!=FORECAST or w.prior.read_json(OUT/'forecast.json')!=forecast():
        raise ValueError('Target dates changed')
    return w.prior.read_json(OUT/'sites.json')


def windows(spec):
    y = spec['year']
    return dict(early=(f'{y}-04-10',f'{y}-05-05'),middle=(f'{y}-05-06',f'{y}-05-25'),
                late=(f'{y}-05-26',f'{y}-06-19'))


def fetch(task):
    return w.fetch(task,plan=PLAN,windows=windows(task[1]))


def acquire(cache,workers):
    w.transfer.configure_remote()
    cache.mkdir(parents=True,exist_ok=True)
    jobs = [(k,s,t,cache) for k,s in roster()['sites'].items() for t in DATES]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        done = list(pool.map(fetch,jobs))
    if not all(done):
        raise RuntimeError(f'{done.count(False)} outstanding reads. Resume in the same cache.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command',choices=['acquire'])
    parser.add_argument('--cache',type=Path,required=True)
    parser.add_argument('--workers',type=int,default=8)
    args=parser.parse_args()
    acquire(args.cache,args.workers)
