"""Collect only earlier temperature records, before any new optical search."""
from __future__ import annotations

import argparse
import csv
from datetime import date, timedelta
import json
from pathlib import Path
import time
from urllib.parse import urlencode
from urllib.request import urlopen

import numpy as np

from wheat_timing_fields import DATA, OUT, old, wf

ROSTER = '367db612b0dfe74482cc72d89d27a799f28c1a50e20e2bda3cd174b583ff8368'
NORMAL = tuple(range(2014,2019))
URL = 'https://archive-api.open-meteo.com/v1/archive'


def sites():
    if wf.sha(OUT/'sites.json')!=ROSTER:
        raise ValueError('New site roster changed')
    return wf.prior.read_json(OUT/'sites.json')['sites']


def history():
    """Only prior sites with at least two usable dates. No repeated Q06 follow-ups."""
    meta = {}
    for folder in (wf.OUT, old.OUT):
        meta.update(wf.prior.read_json(folder/'sites.json')['sites'])
    records = {}
    with (wf.OUT/'scores.csv').open() as handle:
        for row in csv.DictReader(handle):
            if row['simple']:
                records.setdefault(row['site'],{})[row['date']] = float(row['simple'])
    with (old.OUT/'scores.csv').open() as handle:
        for row in csv.DictReader(handle):
            records[row['site']] = {row[s]:float(row[s+'_simple']) for s in ('early','late')}
    return {k:dict(lat=meta[k]['lat'],lon=meta[k]['lon'],year=int(min(d)[:4]),observed=d)
            for k,d in sorted(records.items()) if len(d)>=2}


def dates(y, historical):
    start,end = (date(y,4,1),date(y,6,19)) if historical else (date(y,3,1),date(y,3,31))
    return [(start+timedelta(days=j)).isoformat() for j in range((end-start).days+1)]


def load_batch(path, group, when):
    """Open-Meteo returns the locations in request order."""
    params = dict(latitude=','.join(f"{s['lat']:.6f}" for s in group.values()),
                  longitude=','.join(f"{s['lon']:.6f}" for s in group.values()),
                  start_date=when[0],end_date=when[-1],daily='temperature_2m_mean',
                  models='era5_land',timezone='America/Toronto')
    location = URL+'?'+urlencode(params)
    if path.exists():
        capture = wf.prior.read_json(path)
    else:
        for attempt in range(5):
            try:
                with urlopen(location,timeout=65) as resp:
                    data = json.loads(resp.read())
                capture = dict(url=location,response=data)
                break
            except (OSError,ValueError) as exc:
                if attempt==4:
                    raise
                delay = 66 if getattr(exc,'code',None)==429 else 2**(attempt+1)
                print('Retry',path.name,type(exc).__name__,delay,flush=True)
                time.sleep(delay)
        wf.prior.write_json(path,capture)
    if capture['url']!=location:
        raise ValueError('Changed weather query')
    data = capture['response']
    if not isinstance(data,list):
        data = [data]
    out = {}
    for (k,s),entry in zip(group.items(),data,strict=True):
        col = 'temperature_2m_mean'
        temp = np.array(entry['daily'][col],dtype=float)
        if (entry['daily']['time']!=when or entry['daily_units'][col]!='°C'
                or len(temp)!=len(when) or not np.isfinite(temp).all() or np.abs(temp).max()>60
                or abs(entry['latitude']-s['lat'])>.17 or abs(entry['longitude']-s['lon'])>.17):
            raise ValueError('Weather location, date or value mismatch '+k)
        out[k]=dict(lat=entry['latitude'],lon=entry['longitude'],elevation=entry['elevation'],t=temp.tolist())
    return out


def collect(cache):
    if (DATA/'temperatures.json').exists():
        raise FileExistsError('Weather file exists')
    cache.mkdir(parents=True,exist_ok=True)
    info = {**history(),**sites()}
    if len(info)!=40:
        raise ValueError('Training or test site list changed')
    result = {k:{} for k in info}
    logs = {}
    jobs = [(y,sorted(info),True) for y in NORMAL]
    jobs.extend((y,[k for k,s in info.items() if s['year']==y],False)
                for y in sorted({s['year'] for s in info.values()}))
    # Keep each request small and below the public historical API minute quota.
    recent = []
    for year,keys,historical in jobs:
        when = dates(year,historical)
        for j in range(0,len(keys),8):
            group = {k:info[k] for k in keys[j:j+8]}
            path = cache/f'{year}-{j:02d}.json'
            if not path.exists():
                units = len(group)*len(when)/14
                while sum(n for t,n in recent if time.monotonic()-t<62)+units>500:
                    time.sleep(2)
                recent.append((time.monotonic(),units))
            data = load_batch(path,group,when)
            logs[path.name] = dict(sites=list(group),sha256=wf.sha(path))
            for k,v in data.items():
                result[k][str(year)]=v
        print('verified weather',year,len(keys),flush=True)
    wf.prior.write_json(DATA/'temperatures.json',dict(logs=logs,values=result))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cache',type=Path,required=True)
    collect(p.parse_args().cache)
