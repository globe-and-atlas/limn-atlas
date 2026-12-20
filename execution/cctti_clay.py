"""ISRIC SoilGrids 2.0 surface clay for the frozen CCTTI frames.

python3 -B execution/cctti_clay.py --fetch  # public HTTPS, once
python3 -B execution/cctti_clay.py          # verify and summarize offline
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import time
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.client import IncompleteRead
from pathlib import Path

import numpy as np
from pyproj import Transformer

import score_reference_maps as ref

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'evidence/cctti-conditions/clay'
PLAN = ROOT / 'docs/evidence/cctti-conditions/protocol.md'
PROTOCOL = '088eabfb9e7c1c6dbdc95194e6716a999f0b579a98fa6546b3876d5e7d60e292'
BASE = 'https://files.isric.org/soilgrids/latest/data/clay/'
INDEX = 'clay_0-5cm_mean.vrt'
TILE = re.compile(r'clay_0-5cm_mean/(tileSG-[0-9]{3}-[0-9]{3})/\1_[1-4]-[1-4]\.tif')
SIDE = 80
NODATA = -32768
IGH = '+proj=igh +datum=WGS84 +units=m +type=crs'
GRID = (-19949750, 250, 0, 8361000, 0, -250)


def frames() -> dict[str, dict]:
    if hashlib.sha256(PLAN.read_bytes()).hexdigest() != PROTOCOL:
        raise ValueError('Frozen protocol changed')
    result = {}
    for line in PLAN.read_text().splitlines():
        if re.match(r'^\| [A-Z]{3} \|', line):
            code, _, lat, lon, *_ = (part.strip() for part in line.strip('|').split('|'))
            crs, bounds, _ = ref.frame_for(None, (float(lat), float(lon)))
            result[code] = dict(crs=crs, bounds=list(bounds))
    if len(result) != 24:
        raise ValueError('Expected 24 frozen locations')
    return result


def grid_indices(frame: dict) -> tuple[np.ndarray, np.ndarray]:
    """Sample nearest native cells, including repeated cells, at UTM cell centers."""
    west, south, east, north = frame['bounds']
    t = (np.arange(SIDE) + .5) / SIDE
    x, y = np.meshgrid(west + t * (east - west), north - t * (north - south))
    x, y = Transformer.from_crs(frame['crs'], IGH, always_xy=True).transform(x, y, errcheck=True)
    return np.floor((y - GRID[3]) / GRID[5]).astype(int), np.floor((x - GRID[0]) / GRID[1]).astype(int)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def download(name: str) -> bytes:
    """Only a fixed HTTPS host and layer. No credentials, redirects or arbitrary VRT paths."""
    if name != INDEX and not TILE.fullmatch(name):
        raise ValueError(f'Unexpected SoilGrids path: {name}')
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    limit = 8_000_000 if name == INDEX else 1_000_000
    for attempt in range(3):
        try:
            with opener.open(BASE + name, timeout=60) as response:
                data = response.read(limit + 1)
                if len(data) > limit:
                    raise ValueError(f'Oversized ISRIC file: {name}')
                if len(data) != int(response.headers.get('Content-Length', len(data))):
                    raise OSError('Incomplete ISRIC download')
                return data
        except (OSError, IncompleteRead):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def tile_index(data: bytes) -> dict[str, tuple[float, float, int, int]]:
    # Treat the remote VRT as a table only. Never pass its XML or filenames to GDAL.
    if b'<!' in data:
        raise ValueError('Unexpected XML declarations')
    root = ET.fromstring(data)
    if (tuple(map(float, root.findtext('GeoTransform').split(','))) != GRID
            or 'Interrupted_Goode_Homolosine' not in root.findtext('SRS')
            or int(root.findtext('VRTRasterBand/NoDataValue')) != NODATA):
        raise ValueError('SoilGrids grid changed')
    tiles = {}
    for source in root.findall('VRTRasterBand/ComplexSource'):
        name = source.findtext('SourceFilename').removeprefix('./')
        if not TILE.fullmatch(name):
            raise ValueError(f'Unexpected SoilGrids path: {name}')
        rect = source.find('DstRect')
        # One unrelated low-resolution tile has a half-pixel offset. Keep it
        # for the intersection test, require native alignment for sampled tiles.
        tiles[name] = (float(rect.get('yOff')), float(rect.get('xOff')),
                       int(rect.get('ySize')), int(rect.get('xSize')))
    return tiles


def read_tile(item: tuple) -> tuple[str, np.ndarray, str]:
    import rasterio

    name, (row, col, height, width) = item
    data = download(name)
    if data[:4] not in (b'II*\x00', b'MM\x00*'):
        raise ValueError(f'Expected a GeoTIFF for {name}')
    with rasterio.io.MemoryFile(data) as memory, memory.open(driver='GTiff') as src:
        expected = (GRID[0] + col * GRID[1], 250, 0, GRID[3] + row * GRID[5], 0, -250)
        if (src.shape != (height, width) or src.dtypes != ('int16',) or src.nodata != NODATA
                or not np.allclose(src.transform.to_gdal(), expected, rtol=0, atol=.001)):
            raise ValueError(f'Tile does not match ISRIC index: {name}')
        return name, src.read(1), hashlib.sha256(data).hexdigest()


def summarize(values: np.ndarray) -> dict:
    valid = values[values != NODATA]
    if np.any((valid < 0) | (valid > 1000)):
        raise ValueError('Invalid clay mass fraction')
    coverage = valid.size / values.size
    return dict(clay_pct=float(valid.mean() / 10) if coverage >= .5 else None, coverage=coverage)


def fetch(dest: Path) -> None:
    specs = frames()
    index = download(INDEX)
    tiles = tile_index(index)
    indices = {code: grid_indices(frame) for code, frame in specs.items()}
    needed = {}
    for code, (r, c) in indices.items():
        top, bottom, left, right = r.min(), r.max(), c.min(), c.max()
        for name, (y, x, h, w) in tiles.items():
            if y <= bottom and y + h > top and x <= right and x + w > left:
                if not y.is_integer() or not x.is_integer():
                    raise ValueError(f'Non-native tile for {code}')
                needed.setdefault(name, []).append(code)
    print(f'Reading {len(needed)} ISRIC tiles for {len(specs)} UTM frames', flush=True)
    samples = {code: np.full((SIDE, SIDE), NODATA, dtype='<i2') for code in specs}
    assigned = {code: np.zeros((SIDE, SIDE), dtype=bool) for code in specs}
    hashes = {}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for name, values, digest in pool.map(read_tile, [(n, tiles[n]) for n in needed]):
            hashes[name] = digest
            y, x, h, w = map(int, tiles[name])
            for code in needed[name]:
                r, c = indices[code]
                take = (r >= y) & (r < y + h) & (c >= x) & (c < x + w)
                if assigned[code][take].any():
                    raise ValueError(f'Overlapping tiles for {code}')
                samples[code][take] = values[r[take] - y, c[take] - x]
                assigned[code][take] = True
    for code, values in samples.items():
        if not assigned[code].all():
            raise ValueError(f'Incomplete ISRIC tile index for {code}')
        summarize(values)
    buffer = io.BytesIO()
    np.savez_compressed(buffer, **samples)
    manifest = dict(
        protocol_sha256=PROTOCOL, fetched_utc=datetime.now(timezone.utc).isoformat(),
        source='ISRIC SoilGrids 2.0, mean clay at 0–5 cm, modeled g/kg',
        documentation='https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html',
        base_url=BASE, index=INDEX, index_sha256=hashlib.sha256(index).hexdigest(),
        tile_sha256=hashes, frames=specs, nodata=NODATA,
        sampling='80 × 80 UTM cell centers per frame, north to south, west to east. '
                 'Nearest native 250 m cell. Mean of valid samples divided by 10 gives percent. '
                 'Exclude frames with less than 50% coverage from clay diagnostics.',
        samples_sha256=hashlib.sha256(buffer.getvalue()).hexdigest())
    dest.mkdir(parents=True, exist_ok=True)
    (dest / 'samples.npz').write_bytes(buffer.getvalue())
    (dest / 'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True, ensure_ascii=False) + '\n')


def clay_sites(folder: Path = DATA) -> dict[str, dict]:
    """Recompute percentages and fractional coverage from compact samples, entirely offline."""
    manifest = json.loads((folder / 'manifest.json').read_text())
    data = (folder / 'samples.npz').read_bytes()
    specs = frames()
    if (manifest['protocol_sha256'] != PROTOCOL or manifest['frames'] != specs
            or manifest['nodata'] != NODATA or manifest['samples_sha256'] != hashlib.sha256(data).hexdigest()):
        raise ValueError('Frozen clay sample or metadata mismatch')
    with np.load(io.BytesIO(data), allow_pickle=False) as samples:
        if set(samples.files) != set(specs):
            raise ValueError('Expected 24 frozen clay inputs')
        result = {}
        for code in specs:
            values = samples[code]
            if values.shape != (SIDE, SIDE) or values.dtype != '<i2':
                raise ValueError(f'Invalid clay grid for {code}')
            result[code] = summarize(values)
        return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fetch', action='store_true', help='Regenerate inputs via public ISRIC HTTPS')
    parser.add_argument('--folder', type=Path, default=DATA)
    args = parser.parse_args()
    if args.fetch:
        fetch(args.folder)
    result = clay_sites(args.folder)
    print('Frames with at least half covered:', sum(site['clay_pct'] is not None for site in result.values()))
