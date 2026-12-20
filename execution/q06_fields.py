"""Rebuild Q06 year-specific parcel rosters from public FADQ archives, without imagery."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import time
import urllib.request
from zipfile import ZipFile

import wheat_fields as wf

OUT = wf.OUT.parent / 'q06'
DATA = wf.DATA.parent / 'q06'
YEARS = tuple(range(2019, 2027))
BASE = wf.prior.read_json(wf.OUT / 'sites.json')['sites']['Q06']


def source(year: int) -> str:
    name = f"BDPPAD_{'v' if year == 2022 else 'V'}03_{year}.zip"
    return wf.SOURCE.rsplit('/', 1)[0] + '/' + name


def archive(cache: Path, year: int) -> Path:
    if year == 2021:
        return DATA.parent / 'originals-wheat-20261220' / Path(source(year)).name
    return cache / Path(source(year)).name


def retrieve(cache: Path, year: int) -> None:
    dest = archive(cache, year)
    if year == 2021 and not dest.exists():
        raise FileNotFoundError('Supply the 2021 archive at ' + str(dest))
    if not dest.exists():
        partial = dest.with_suffix('.part')
        for attempt in range(4):
            try:
                with urllib.request.urlopen(source(year), timeout=100) as response, partial.open('wb') as out:
                    shutil.copyfileobj(response, out, length=1024*1024)
                with ZipFile(partial) as z:
                    if z.testzip() is not None:
                        raise ValueError('Corrupt declaration archive')
                partial.replace(dest)
                break
            except Exception as exc:
                print(year, type(exc).__name__, flush=True)
                if attempt == 3:
                    raise
                time.sleep(2**attempt)
    print(year, dest.stat().st_size, wf.sha(dest), flush=True)


def extract(path: Path, year: int) -> list:
    """Screen public source records, then rasterize only parcel interiors in the fixed frame."""
    from io import BytesIO
    import hashlib
    import numpy as np
    import shapefile
    import shapely as sh
    from shapely.ops import transform
    from pyproj import Transformer, CRS

    crs = BASE['crs']
    left, bottom, right, top = BASE['bounds']
    project = Transformer.from_crs(4269, crs, always_xy=True).transform
    box = Transformer.from_crs(crs, 4269, always_xy=True).transform_bounds(left, bottom, right, top)
    records = []
    with ZipFile(path) as z:
        def name(ext):
            fname, = [f for f in z.namelist() if f.lower().endswith('.' + ext)]
            return fname
        if CRS.from_wkt(z.read(name('prj')).decode()).to_epsg() != 4269:
            raise ValueError('Expected geographic NAD83')
        table = shapefile.Reader(dbf=z.open(name('dbf')), encoding='cp1252')
        shapes = shapefile.Reader(shp=BytesIO(z.read(name('shp'))), shx=BytesIO(z.read(name('shx'))))
        fields = ['AN','TYPPAR','IDANPAR','CODPRO1','DESCODPR1','NBPRO','PRCSUPPR1','GRAMEL']
        for r in table.iterRecords(fields=fields):
            if r.AN != year:
                raise ValueError('Wrong declaration year')
            if not (r.TYPPAR == 'PAC' and r.CODPRO1 in wf.CODES and r.NBPRO == 1
                    and r.PRCSUPPR1 == 100 and r.GRAMEL in ('', 'N')):
                continue
            if ('automne' if wf.CODES[r.CODPRO1] == 'winter' else 'printemps') not in r.DESCODPR1:
                raise ValueError('Unexpected wheat code description')
            raw = shapes.shape(r.oid, bbox=box)
            if raw is None:
                continue
            shape = sh.geometry.shape(raw.__geo_interface__)
            if shape.is_empty or not shape.is_valid:
                continue
            poly = transform(project, shape)
            lo, b, hi, t = poly.bounds
            if lo < left or b < bottom or hi > right or t > top:
                continue
            xx = np.arange(int(lo//20)*20+10, hi, 20)
            yy = np.arange(int(b//20)*20+10, t, 20)
            gx, gy = np.meshgrid(xx, yy)
            mask = sh.contains_xy(poly.buffer(-30), gx, gy)
            if mask.sum() < 5:
                continue
            pix = ((wf.WIDTH-1-(gy[mask]-bottom)//20)*wf.WIDTH + (gx[mask]-left)//20).astype('int32')
            token = hashlib.sha256(f'FADQ-{year}-{r.IDANPAR}'.encode()).hexdigest()[:16]
            records.append((token, r.CODPRO1, np.sort(pix)))
    return sorted(records)


def prepare_year(cache: Path, year: int) -> dict:
    import numpy as np
    import q06_soil
    path = archive(cache, year)
    rows = extract(path, year)
    ids = [r[0] for r in rows]
    if not ids or len(set(ids)) != len(ids):
        raise ValueError(f'No or ambiguous Q06 declarations in {year}')
    pix = np.concatenate([r[2] for r in rows])
    field = np.repeat(np.arange(len(ids), dtype='int32'), [len(r[2]) for r in rows])
    if len(np.unique(pix)) != len(pix) or pix.min() < 0 or pix.max() >= wf.WIDTH**2:
        raise ValueError('Overlapping or off-grid centers')
    codes = {r[0]:r[1] for r in rows}
    if year == 2021:
        with np.load(wf.DATA / 'Q06-points.npz') as orig:
            for key, arr in dict(ids=ids, pix=pix, field=field).items():
                np.testing.assert_array_equal(orig[key], arr)
        known = wf.prior.read_json(wf.DATA / 'labels.json')
        if any(known[k] != v for k,v in codes.items()) or wf.sha(path) != wf.SOURCE_SHA:
            raise ValueError('2021 control differs')
    series = q06_soil.classify(cache / 'soil', pix, field)
    out = DATA / f'{year}-points.npz'
    np.savez_compressed(out, ids=ids, pix=pix, field=field, series=series)
    key = cache / f'{year}-key.json'
    wf.prior.write_json(key, codes)
    metadata = dict(source=source(year), raw_sha256=wf.sha(path), fields=len(ids), pixels=len(pix),
                    sha256=wf.sha(out), label_sha256=wf.sha(key), soil_assigned=sum(bool(c) for c in series))
    print(year, len(ids), len(pix), 'soil', metadata['soil_assigned'], flush=True)
    return metadata


def prepare(cache: Path, wait: int = 0):
    if (OUT / 'scenes.json').exists():
        raise FileExistsError('Frozen inputs')
    DATA.mkdir(parents=True, exist_ok=True)
    deadline = time.monotonic()+wait
    specs = {}
    while len(specs) < len(YEARS):
        ready = [y for y in YEARS if y not in specs and archive(cache,y).exists()]
        if not ready:
            if time.monotonic() >= deadline:
                raise FileNotFoundError(f'Missing declaration years: {sorted(set(YEARS)-specs.keys())}')
            time.sleep(5)
        for year in ready:
            specs[year] = prepare_year(cache, year)
    wf.prior.write_json(OUT / 'fields.json', {str(y):specs[y] for y in YEARS})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['retrieve', 'prepare'])
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--wait', type=int, default=0, help='Seconds to wait for concurrent archive retrieval')
    args = parser.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    if args.action == 'retrieve':
        with ThreadPoolExecutor(max_workers=3) as pool:
            list(pool.map(lambda y: retrieve(args.cache, y), YEARS))
    else:
        prepare(args.cache, args.wait)


if __name__ == '__main__':
    main()
