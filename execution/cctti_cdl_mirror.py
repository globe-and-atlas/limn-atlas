"""Read the same annual USDA CDL from Planetary Computer if CropScape stalls."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import time
from pathlib import Path

import numpy as np

import cctti_conditions as study
import score_reference_maps as ref


def native_bounds(crs: str, bounds: tuple) -> tuple:
    """Replicate the CropScape request on the 30 m Albers grid with edges at 15 mod 30."""
    from pyproj import Transformer
    x0, y0, x1, y1 = bounds
    xs, ys = Transformer.from_crs(crs, 'EPSG:5070', always_xy=True).transform(
        [x0, x1, x0, x1], [y0, y0, y1, y1])
    lo = lambda v: int(np.floor((int(v - 300) - 15) / 30) * 30 + 15)
    hi = lambda v: int(np.ceil((int(v + 300) - 15) / 30) * 30 + 15)
    return lo(min(xs)), lo(min(ys)), hi(max(xs)), hi(max(ys))


def native_clip(links: list[str], bounds: tuple, dest: Path) -> None:
    import rasterio
    from rasterio.merge import merge
    from contextlib import ExitStack
    with ExitStack() as stack:
        datasets = [stack.enter_context(rasterio.open(link)) for link in links]
        for ds in datasets:
            if ds.crs.to_epsg() != 5070 or ds.res != (30., 30.):
                raise ValueError('Unexpected source grid')
            if ds.transform.c % 30 != 15 or ds.transform.f % 30 != 15:
                raise ValueError('Unexpected grid origin')
        data, transform = merge(datasets, indexes=[1], bounds=bounds, res=30, nodata=0)
    if (data > 0).mean() < .95:
        raise ValueError('Incomplete mosaic')
    with rasterio.open(dest, 'w', driver='GTiff', height=data.shape[1], width=data.shape[2],
                       count=1, dtype='uint8', crs='EPSG:5070', transform=transform) as dst:
        dst.write(data)


def retrieve(key: str, spec: dict, cache: Path, token: str) -> None:
    from pystac_client import Client
    from rasterio.env import Env

    path = cache / key / 'native.npz'
    if path.exists():
        return
    folder = path.parent
    folder.mkdir(parents=True, exist_ok=True)
    crs, bounds, box = ref.frame_for(None, (spec['lat'], spec['lon']))
    for attempt in range(3):
        try:
            client = Client.open(ref.PC_STAC, timeout=30)
            search = client.search(collections=['usda-cdl'], bbox=box, datetime=str(spec['year']))
            tiles = sorted([t for t in search.items() if 'cropland' in t.assets], key=lambda t: t.id)
            if not tiles or not all(t.id.startswith(f"cropland_{spec['year']}_") for t in tiles):
                raise ValueError('Missing or wrong year of CDL')
            with Env(GDAL_DISABLE_READDIR_ON_OPEN='EMPTY_DIR', GDAL_HTTP_TIMEOUT='25', GDAL_PAM_ENABLED='NO'):
                links = [t.assets['cropland'].href + '?' + token for t in tiles]
                chip = folder / 'native.tif'
                native_clip(links, native_bounds(crs, bounds), chip)
            data = ref.warp(str(chip), crs, bounds, nearest=True).astype('int16')
            tmp = path.with_suffix('.part.npz')
            np.savez_compressed(tmp, protocol=study.PROTOCOL, key=key, cdl=data, ids=[t.id for t in tiles])
            tmp.replace(path)
            print(key, len(tiles), 'tiles', flush=True)
            return
        except Exception as exc:
            print(key, type(exc).__name__, str(exc)[:90] if type(exc) is ValueError and 'http' not in str(exc) else '', flush=True)
            if attempt == 2:
                raise RuntimeError(f'Cannot read CDL for {key}') from None
            time.sleep(3 * (attempt + 1))


def fetch(cache: Path, year: int) -> None:
    url = ref.PC_STAC.replace('/stac/v1', '/sas/v1/token/usda-cdl')
    token = json.loads(ref.fetch(url, 45))['token']
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [pool.submit(retrieve, key, spec, cache, token)
                for key, spec in study.sites().items() if spec['year'] == year]
        for job in jobs:
            job.result()


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cache', type=Path, required=True)
    ap.add_argument('--year', type=int, choices=study.YEARS, required=True)
    args = ap.parse_args()
    fetch(args.cache, args.year)
