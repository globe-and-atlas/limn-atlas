"""Post-score diagnostics on simultaneous Q06 wins. Never used for the main verdict."""
from itertools import combinations
import json
from pathlib import Path

import numpy as np

from q06_score import CODES, DATA, OUT, april, measures, pair_credit, q, soil_rows, w


def diagnose():
    rows, inv = q.replay()
    extra, _ = april.replay(inv)
    specs = q.rosters()
    footprints, wins = {}, []
    for year, spec in specs.items():
        path = DATA/f'{year}-key.json'
        if w.sha(path) != spec['label_sha256']:
            raise ValueError('Wrong annual key')
        key = json.loads(path.read_text())
        ids, pix, field, _ = q.geometry(year, spec)
        for predictions, source in [(rows, 'frame'), (extra, 'field-only')]:
            for stage in w.WINDOWS:
                group = [r for r in predictions if r['year']==year and r['stage']==stage and r['eligible']]
                winter = np.array([CODES[key[r['parcel']]]=='winter' for r in group],dtype=bool)
                if min(winter.sum(),(~winter).sum()) < 10:
                    continue
                m = measures(group,winter)
                if not m['beats_three']:
                    continue
                def credit(attr):
                    values = np.array([r[attr] for r in group])
                    return pair_credit(values[winter],values[~winter])
                base,adjusted = credit('ndvi'),credit('simple')
                improvement = adjusted > base
                used = np.zeros(len(group),dtype=bool)
                used[winter] = improvement.any(axis=1)
                used[~winter] = improvement.any(axis=0)
                def centers(keep):
                    numbers = [ids.index(group[i]['parcel']) for i in np.flatnonzero(keep)]
                    return set(pix[np.isin(field,numbers)])
                footprints[group[0]['date']] = (centers(np.ones(len(group),bool)),centers(used))
                meta = dict(year=year,stage=stage,status=source,**m)
                for r in soil_rows(group,winter,meta):
                    if r['group'] not in ('same','different','unknown'):
                        continue
                    possible = r['pairs'] * (1-r['ndvi']) if r['pairs'] else 0
                    wins.append(dict(date=group[0]['date'],**r,room_pairs=round(possible,6),
                                     fields_in_improved_pairs=int(used.sum())))
    overlap = []
    for a,b in combinations(sorted(footprints),2):
        x,u = footprints[a]
        y,v = footprints[b]
        overlap.append(dict(first=a,second=b,interior_overlap=len(x&y),
                            involved_first=len(u),involved_second=len(v),involved_overlap=len(u&v),
                            first_in_second_roster=len(u&y),second_in_first_roster=len(v&x)))
    return wins,overlap


def write(folder: Path):
    folder.mkdir(exist_ok=True, parents=True)
    wins,overlap = diagnose()
    w.prior.csv_table(folder/'headroom.csv',wins)
    w.prior.csv_table(folder/'overlap.csv',overlap)


if __name__=='__main__':
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,default=OUT)
    write(p.parse_args().out)
