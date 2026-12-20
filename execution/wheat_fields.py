"""Select Quebec grower-declared wheat parcels without any optical imagery."""
from __future__ import annotations

from collections import Counter, defaultdict
import hashlib
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from pyproj import Geod, Transformer

from cctti_rivals import ROOT, prior, transfer, frames

OUT = ROOT / 'docs/evidence/wheat-blind'
DATA = ROOT / 'evidence/wheat-blind'
SOURCE = 'https://www.fadq.qc.ca/fileadmin/geo4tb/BDPPAD/BDPPAD_V03_2021.zip'
SOURCE_SHA = '5d15aa3847009bcbbccdae00de00e20baf96d215ff8c14dcd1ba34494ccb7364'
SIDE = 16000
WIDTH = SIDE // 20
GEOD = Geod(ellps='WGS84')
CODES = {'BAA': 'winter', 'BAH': 'winter', 'BPA': 'spring', 'BPH': 'spring'}


def sha(path):
    with path.open('rb') as handle:
        return hashlib.file_digest(handle, 'sha256').hexdigest()


def earlier():
    points = {(r['lon'], r['lat']) for s in (prior.sites(), transfer.sites(), frames()) for r in s.values()}
    old = prior.read_json(ROOT / 'docs/evidence/reference-scenes.json')['scenes']
    for n in range(3):
        m = old[f'cctti-{n}']
        x, y, u, v = m['bounds']
        points.add(Transformer.from_crs(m['crs'], 4326, always_xy=True).transform((x+u)/2, (y+v)/2))
    if len(points) != 63:
        raise ValueError('Unexpected previous location count')
    return sorted(points)


def distance(pt, points):
    return min(GEOD.inv(*pt, *p)[2] / 1000 for p in points) if points else None


def eligible(r, year=2021):
    return (r.AN == year and r.TYPPAR == 'PAC' and r.CODPRO1 in CODES and
            r.NBPRO == 1 and r.PRCSUPPR1 == 100 and r.GRAMEL in ('', 'N'))


def gather(source, *, year=2021, expected_sha=SOURCE_SHA):
    import shapefile
    import shapely as sh
    from shapely.ops import transform
    if sha(source) != expected_sha:
        raise ValueError('Different FADQ release')
    cells = defaultdict(list)
    counts = Counter()
    project = {z: Transformer.from_crs(4269, 32600+z, always_xy=True).transform for z in range(17, 22)}
    with ZipFile(source) as z:
        def name(ext):
            entry, = [f for f in z.namelist() if f.endswith('.' + ext)]
            return entry
        if b'GCS_North_American_1983' not in z.read(name('prj')):
            raise ValueError('Unexpected parcel CRS')
        table = shapefile.Reader(dbf=z.open(name('dbf')), encoding='cp1252')
        shapes = shapefile.Reader(shp=BytesIO(z.read(name('shp'))), shx=BytesIO(z.read(name('shx'))))
        fields = ['AN', 'TYPPAR', 'IDANPAR', 'CODPRO1', 'DESCODPR1', 'NBPRO', 'PRCSUPPR1', 'GRAMEL']
        for r in table.iterRecords(fields=fields):
            counts['records'] += 1
            if not eligible(r, year):
                continue
            if ('automne' if r.CODPRO1 in ('BAA', 'BAH') else 'printemps') not in r.DESCODPR1:
                raise ValueError('Crop code mismatch')
            counts[r.CODPRO1] += 1
            shape = sh.geometry.shape(shapes.shape(r.oid).__geo_interface__)
            if shape.is_empty or not shape.is_valid:
                counts['invalid'] += 1
                continue
            zone = int((shape.centroid.x + 180) // 6) + 1
            poly = transform(project[zone], shape)
            x, y = poly.centroid.coords[0]
            cell = (zone, int(x//SIDE)*SIDE, int(y//SIDE)*SIDE)
            _, left, bottom = cell
            l, b, e, t = poly.bounds
            if l < left or b < bottom or e > left+SIDE or t > bottom+SIDE:
                counts['crosses_edge'] += 1
                continue
            xx = np.arange(int(l//20)*20+10, e, 20)
            yy = np.arange(int(b//20)*20+10, t, 20)
            gx, gy = np.meshgrid(xx, yy)
            inside = sh.contains_xy(poly.buffer(-30), gx, gy)
            if inside.sum() < 5:
                counts['too_small'] += 1
                continue
            pix = ((WIDTH-1-(gy[inside]-bottom)//20)*WIDTH + (gx[inside]-left)//20).astype('int32')
            label = hashlib.sha256(f'FADQ-{year}-{r.IDANPAR}'.encode()).hexdigest()[:16]
            cells[cell].append((label, r.CODPRO1, np.sort(pix)))
    return cells, dict(counts)


def select(cache):
    cells, counts = gather(cache / SOURCE.split('/')[-1])
    previous, chosen = earlier(), []
    sites, labels = {}, {}
    def order(cell):
        entries = cells[cell]
        sizes = Counter(CODES[e[1]] for e in entries)
        return -min(sizes['winter'], sizes['spring']), -len(entries), cell
    DATA.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    for cell in sorted(cells, key=order):
        if -order(cell)[0] < 15 or len(chosen) >= 12:
            break
        zone, left, bottom = cell
        crs = f'EPSG:{32600+zone}'
        geo = Transformer.from_crs(crs, 4326, always_xy=True)
        pt = geo.transform(left+SIDE/2, bottom+SIDE/2)
        if distance(pt, previous) < 45 or (chosen and distance(pt, chosen) < 32):
            continue
        key = f'Q{len(chosen)+1:02d}'
        records = sorted(cells[cell])
        ids = [r[0] for r in records]
        if len(set(ids)) != len(ids) or set(ids).intersection(labels):
            raise ValueError('Repeated parcel')
        labels.update({r[0]:r[1] for r in records})
        pix = np.concatenate([r[2] for r in records])
        if len(np.unique(pix)) != len(pix) or min(pix) < 0 or max(pix) >= WIDTH**2:
            raise ValueError('Overlapping or misaligned field interior')
        dest = DATA / (key + '-points.npz')
        np.savez_compressed(dest, ids=ids, pix=pix, field=np.repeat(
            np.arange(len(records), dtype='int32'), [len(r[2]) for r in records]))
        bounds = [left, bottom, left+SIDE, bottom+SIDE]
        sites[key] = dict(crs=crs, bounds=bounds, lon=pt[0], lat=pt[1], fields=len(ids),
                          pixels=len(pix), sha256=sha(dest), prior_km=distance(pt, previous))
        chosen.append(pt)
        print(key, tuple(round(v, 3) for v in pt), Counter(CODES[r[1]] for r in records), len(pix))
    if not chosen:
        raise ValueError('No qualifying sites')
    answer = cache / 'labels.json'
    prior.write_json(answer, dict(sorted(labels.items())))
    prior.write_json(OUT / 'sites.json', dict(source=SOURCE, sha256=SOURCE_SHA, counts=counts,
                     label_sha256=sha(answer), sites=sites))
    print(counts)


if __name__ == '__main__':
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cache', type=Path, required=True)
    select(ap.parse_args().cache)
