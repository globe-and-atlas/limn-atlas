"""Fit a single heat target and calendar control using only previous study scores."""
from __future__ import annotations

from datetime import date, timedelta
from math import fsum

import numpy as np

from wheat_timing_weather import DATA, NORMAL, OUT, ROSTER, history, sites, wf

HEAT = tuple(range(50,701,5))
DAYS = tuple(range(9,80))  # days after April 1, inclusive
WEATHER = DATA/'temperatures.json'


def nearest(target: str, available) -> str:
    day = date.fromisoformat(target)
    return min(available,key=lambda t:(abs((date.fromisoformat(t)-day).days),t))


def calendar(y: int, offset: int) -> str:
    return (date(y,4,1)+timedelta(days=offset)).strftime('%Y%m%d')


def curve(weather, year):
    """Positive part of each daily mean before averaging the five older springs."""
    if set(weather)!=set(map(str,(*NORMAL,year))) or year<=max(NORMAL):
        raise ValueError('Unexpected weather years')
    march = np.array(weather[str(year)]['t'])
    spring = np.array([weather[str(y)]['t'] for y in NORMAL])
    if (march.shape!=(31,) or spring.shape!=(len(NORMAL),80) or
            not np.isfinite(march).all() or not np.isfinite(spring).all()):
        raise ValueError('Incomplete prior weather')
    return np.maximum(march,0).sum()+np.maximum(spring,0).mean(axis=0).cumsum()


def target(y: int, values, threshold: int) -> str:
    day = min(DAYS,key=lambda d:abs(round(float(values[d]),8)-threshold))
    return calendar(y,day)


def fit(grid, training, propose):
    losses = {}
    for param in grid:
        regret = []
        for k,s in training.items():
            a = s['observed']
            picked = nearest(propose(k,param),a)
            regret.append(max(a.values())-a[picked])
        losses[param] = fsum(regret)/len(regret)
    best = min(losses.values())
    ties = [p for p in grid if abs(losses[p]-best)<1e-12]
    return dict(parameter=ties[(len(ties)-1)//2],ties=ties,mean_regret=best)


def forecast():
    train,test = history(),sites()
    temperatures = wf.prior.read_json(WEATHER)['values']
    if len(train)!=22 or len(test)!=18 or set(train)&set(test) or set(temperatures)!=set(train)|set(test):
        raise ValueError('Cohort mismatch')
    info = {**train,**test}
    curves = {k:curve(temperatures[k],v['year']) for k,v in info.items()}
    def weather(k,t):
        return target(info[k]['year'],curves[k],t)
    def fixed(k,d):
        return calendar(info[k]['year'],d)
    h = fit(HEAT,train,weather)
    c = fit(DAYS,train,fixed)
    targets = {k:dict(heat=weather(k,h['parameter']),fixed=fixed(k,c['parameter'])) for k in test}
    return dict(roster=ROSTER,weather=wf.sha(WEATHER),training=train,heat_units=h,
                calendar_offset=c,targets=targets)


if __name__=='__main__':
    path = OUT/'forecast.json'
    if path.exists():
        raise FileExistsError('Target dates already sealed')
    result = forecast()
    wf.prior.write_json(path,result)
    print(result['heat_units'],result['calendar_offset'],result['targets'])
