#!/usr/bin/env python3
"""Score records, beside their simplest rivals, against reference maps made by others.

Round 1 (MEPSI, CCTTI), round 2 (HSAI, TFIDI, PCADI) and round 3 (PCADI on asphalt only, key pcadi-asphalt).

Rules: docs/evidence/reference-maps-rules.md. These exploratory studies were not publicly preregistered.
Inputs: docs/evidence/reference-scenes.json; public Sentinel-2 L2A COGs from Earth Search; JRC Global Surface
Water occurrence and ESA WorldCover 2021 from Microsoft Planetary Computer; USDA Cropland Data
Layer from CropScape; OpenStreetMap paved areas from the Overpass API.
No account is needed for any of them.
Default: pin Earth Search item order and historical OSM elements. Check published CSV fields.
--inputs reads the archived band cache and frozen class masks offline instead.
--reselect runs an exploratory search with fresh OSM in an empty cache.
CSV, input inventory and class previews go only to --cache.

Needs requirements-replay.txt. Add pystac-client for network access.
Pinned download: python3 execution/score_reference_maps.py --cache .tmp/disposable/map-fetch [--only mepsi]
Local archive: python3 execution/score_reference_maps.py --inputs evidence/originals-20261217 --cache .tmp/disposable/map-replay
Exploratory: python3 execution/score_reference_maps.py --reselect --cache .tmp/disposable/map-explore
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from render_rival_comparisons import NDVI, NDWI, OURS, RIVALS, STAC  # noqa: E402  same formulas as the rivals page

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
EVIDENCE = DOCS / "evidence"
PIXEL = 20.0  # metres
HALF = 10_000.0  # new frames are 20 km square
KEEP_SCL = (4, 5, 6)
MIN_CLASS_SHARE = 0.80
MIN_COVER = 0.99
MIN_PIXELS = 500
MARGIN = 0.01
PC_STAC = "https://planetarycomputer.microsoft.com/api/stac/v1"
CROPSCAPE = "https://nassgeodata.gmu.edu/axis2/services/CDLService/GetCDLFile"
OVERPASS = ("https://overpass-api.de/api/interpreter", "https://overpass.kumi.systems/api/interpreter")
USER_AGENT = "limn-atlas-evidence/1.0"
ASSETS = {"B02": "blue", "B03": "green", "B04": "red", "B05": "rededge1", "B08": "nir", "B11": "swir16", "SCL": "scl"}

WINTER_CEREALS = (24, 26, 225, 236, 238, 27)
NOT_YET_PLANTED = (1, 4, 5, 23, 61)
BUILT_OR_BARE = (50, 60)
VEGETATED = (10, 20, 30, 40, 90, 95)
UNPAVED_LAND = (10, 20, 30, 40, 60, 90, 95)
RUNWAY_WIDTH_M = {"runway": 45.0, "taxiway": 23.0}

SITES = {
    "mepsi": [
        ("West Siberian tundra (gallery)", None, None),
        ("Yukon–Kuskokwim Delta, Alaska", (61.25, -164.60), ("2021-07-01", "2021-09-30")),
        ("Prairie Pothole Region, North Dakota", (47.10, -99.20), ("2021-07-01", "2021-09-30")),
    ],
    "cctti": [
        ("Peoria County, Illinois (gallery)", None, None),
        ("Sumner County, Kansas", (37.25, -97.45), ("2022-03-01", "2022-04-15")),
        ("Palouse, Whitman County, Washington", (46.90, -117.30), ("2022-03-15", "2022-04-30")),
    ],
    "hsai": [
        ("Houston, Texas (gallery)", None, None),
        ("Atlanta, Georgia", (33.75, -84.39), ("2021-06-01", "2021-08-31")),
        ("Fresno, California", (36.75, -119.78), ("2021-06-01", "2021-08-31")),
    ],
    "tfidi": [
        ("Yellow River Delta, China (gallery)", None, None),
        ("Wadden Sea at Schiermonnikoog, Netherlands", (53.45, 6.15), ("2021-04-01", "2021-09-30")),
        ("Bay of Mont-Saint-Michel, France", (48.66, -1.55), ("2021-04-01", "2021-09-30")),
    ],
    "pcadi": [
        ("Phoenix Sky Harbor, Arizona (gallery)", None, None),
        ("Dallas Love Field, Texas", (32.85, -96.85), ("2021-06-01", "2021-08-31")),
        ("Las Vegas, Nevada", (36.08, -115.15), ("2021-06-01", "2021-08-31")),
    ],
    # Round 3: taken in order until QUALIFYING sites have enough pixels.
    "pcadi-asphalt": [
        ("Phoenix Sky Harbor, Arizona (gallery)", None, None),
        ("Dallas Love Field, Texas", (32.85, -96.85), ("2021-06-01", "2021-08-31")),
        ("Las Vegas, Nevada", (36.08, -115.15), ("2021-06-01", "2021-08-31")),
        ("Houston Hobby Airport, Texas", (29.65, -95.28), ("2021-06-01", "2021-08-31")),
        ("Denver, Colorado", (39.75, -104.99), ("2021-06-01", "2021-08-31")),
        ("Atlanta, Georgia", (33.75, -84.39), ("2021-06-01", "2021-08-31")),
    ],
}
QUALIFYING = {"pcadi-asphalt": 3}
RIVAL = {"mepsi": NDWI, "cctti": NDVI, "hsai": RIVALS["hsai"][0], "tfidi": NDWI, "pcadi": RIVALS["pcadi"][0]}
EDGE_M = {"mepsi": 40.0, "cctti": 60.0, "hsai": 40.0, "tfidi": 40.0, "pcadi": 40.0}


# ---------- scoring (pure, tested) ----------

def auc(target: np.ndarray, background: np.ndarray) -> float:
    """Chance that a target value beats a background value; ties count as half."""
    from scipy.stats import rankdata

    values = np.concatenate([target, background]).astype("float64")
    ranks = rankdata(values)
    n1, n0 = len(target), len(background)
    if n1 == 0 or n0 == 0:
        raise ValueError("both classes need pixels")
    return float((ranks[:n1].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def disk(radius_px: int) -> np.ndarray:
    y, x = np.mgrid[-radius_px:radius_px + 1, -radius_px:radius_px + 1]
    return x * x + y * y <= radius_px * radius_px


def near(mask: np.ndarray, radius_px: int) -> np.ndarray:
    from scipy.ndimage import binary_dilation

    return binary_dilation(mask, structure=disk(radius_px))


def water_classes(occurrence: np.ndarray, valid: np.ndarray, edge_px: int) -> tuple[np.ndarray, np.ndarray]:
    """Target: water in 90%+ of observations. Background: never water. Drop each within edge_px of the other."""
    target = valid & (occurrence >= 90) & (occurrence <= 100)
    background = valid & (occurrence == 0)
    return target & ~near(background, edge_px), background & ~near(target, edge_px)


def crop_classes(cdl: np.ndarray, valid: np.ndarray, edge_px: int) -> tuple[np.ndarray, np.ndarray]:
    """Target: winter cereals. Background: fields not yet planted. Only field interiors count."""
    from scipy.ndimage import maximum_filter, minimum_filter

    foot = disk(edge_px)
    interior = (maximum_filter(cdl, footprint=foot, mode="nearest") == cdl) & (minimum_filter(cdl, footprint=foot, mode="nearest") == cdl)
    return valid & interior & np.isin(cdl, WINTER_CEREALS), valid & interior & np.isin(cdl, NOT_YET_PLANTED)


def cover_classes(worldcover: np.ndarray, valid: np.ndarray, edge_px: int) -> tuple[np.ndarray, np.ndarray]:
    """HSAI. Target: built-up or bare. Background: vegetated land. Drop each within edge_px of the other."""
    target, background = valid & np.isin(worldcover, BUILT_OR_BARE), valid & np.isin(worldcover, VEGETATED)
    return target & ~near(background, edge_px), background & ~near(target, edge_px)


def tidal_classes(occurrence: np.ndarray, valid: np.ndarray, edge_px: int) -> tuple[np.ndarray, np.ndarray]:
    """TFIDI. Target: sometimes water (10-89%). Background: never water. Permanent water is left out."""
    target = valid & (occurrence >= 10) & (occurrence <= 89)
    background = valid & (occurrence == 0)
    return target & ~near(background, edge_px), background & ~near(target, edge_px)


def paved_classes(paved: np.ndarray, worldcover: np.ndarray, valid: np.ndarray, edge_px: int) -> tuple[np.ndarray, np.ndarray]:
    """PCADI. Target: inside mapped paved areas. Background: unpaved land away from them and from built-up."""
    target = valid & paved & ~near(~paved, edge_px)
    background = valid & np.isin(worldcover, UNPAVED_LAND) & ~near(paved, edge_px) & ~near(worldcover == 50, edge_px)
    return target, background


def asphalt_classes(asphalt: np.ndarray, paved: np.ndarray, worldcover: np.ndarray, valid: np.ndarray,
                    edge_px: int) -> tuple[np.ndarray, np.ndarray]:
    """PCADI round 3. Target: asphalt interiors. Background: as round 2, away from pavement of any surface."""
    target = valid & asphalt & ~near(~asphalt, edge_px)
    background = valid & np.isin(worldcover, UNPAVED_LAND) & ~near(paved, edge_px) & ~near(worldcover == 50, edge_px)
    return target, background


def result(ours: float, rival: float) -> str:
    gap = ours - rival
    return "wins" if gap > MARGIN else "loses" if gap < -MARGIN else "ties"


# ---------- data ----------

def load_frozen() -> dict:
    """Frames and historical tile order survive removal of cards from the gallery."""
    manifest = json.loads((EVIDENCE / "reference-scenes.json").read_text())
    if manifest["version"] != 1 or manifest["pixel_m"] != PIXEL:
        raise ValueError("Unexpected reference scene version or grid resolution")
    for key, sites in SITES.items():
        for n, (site, _, _) in enumerate(sites):
            item = manifest["scenes"][f"{key}-{n}"]
            if item["site"] != site or len({pass_of(tile) for tile in item["ids"]}) != 1:
                raise ValueError(f"Inconsistent historical site or pass for {key}-{n}")
    return manifest


def bands_hash(bands: dict) -> str:
    """Hash decoded samples, independent of NPZ compression, in sorted band order."""
    digest = hashlib.sha256()
    for band in sorted(ASSETS):
        digest.update(bands[band].astype("<f4", copy=False).tobytes(order="C"))
    return digest.hexdigest()


def check_bands(scene: dict, bands: dict, used: list[str]) -> None:
    west, south, east, north = scene["bounds"]
    shape = ((north - south) / PIXEL, (east - west) / PIXEL)
    if used != scene["ids"]:
        raise ValueError(f"{scene['site']}: expected tiles {scene['ids']} in order, got {used}")
    if any(bands[b].shape != shape or bands[b].dtype != np.dtype("float32") for b in ASSETS):
        raise ValueError(f"{scene['site']}: unexpected band shape or precision")
    if bands_hash(bands) != scene["bands_sha256"]:
        raise ValueError(f"{scene['site']}: band samples differ from the original. Check the archive or use --reselect.")


def pinned_items(ids: list[str]) -> list:
    """Never substitute a later processing version or use STAC return order as mosaic order."""
    from pystac_client import Client

    items = Client.open(STAC).search(collections=["sentinel-2-l2a"], ids=ids).items()
    found = {item.id: item for item in items}
    missing = set(ids) - found.keys()
    if missing:
        raise RuntimeError(f"Historical tiles unavailable: {sorted(missing)}. Use the archived --inputs.")
    return [found[tile] for tile in ids]


def masks_hash(target: np.ndarray, background: np.ndarray) -> str:
    """Hash target then background as C-order boolean bytes on the pinned grid."""
    digest = hashlib.sha256()
    for mask in (target, background):
        digest.update(mask.astype(bool, copy=False).tobytes(order="C"))
    return digest.hexdigest()


def archived_masks(path: Path, valid: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Use original class membership, including the fixed edge exclusions."""
    with np.load(path, allow_pickle=False) as data:
        target, background = data["target"], data["background"]
    if any(mask.shape != valid.shape or mask.dtype != bool for mask in (target, background)):
        raise ValueError(f"{path}: expected two boolean masks on the scene grid")
    if (target & background).any() or ((target | background) & ~valid).any():
        raise ValueError(f"{path}: class overlap or invalid samples in mask")
    return target, background


def check_published(rows: list[dict], only: list[str]) -> None:
    """Compare at published precision, including sample counts and site eligibility."""
    with (EVIDENCE / "reference-maps.csv").open(newline="") as handle:
        expected = {(r["record"], r["site"]): r for r in csv.DictReader(handle)
                    if r["record"].lower() in only}
    for row in rows:
        key = (row["record"], row["site"])
        if key not in expected:
            raise ValueError(f"Unexpected result for {key}")
        for field, value in expected.pop(key).items():
            if str(row.get(field, "")) != value:
                raise ValueError(f"{key}: {field} differs (expected {value}, got {row.get(field)})")
    if expected:
        raise ValueError(f"Missing results for {list(expected)}")

def utm_for(lat: float, lon: float) -> str:
    return f"EPSG:{(32600 if lat >= 0 else 32700) + int((lon + 180) // 6) + 1}"


def frame_for(record: dict | None, centre: tuple[float, float] | None) -> tuple[str, tuple[float, float, float, float], list[float]]:
    """Grid CRS, grid bounds in that CRS, and a lon/lat box for searching."""
    from pyproj import Transformer

    if centre is None:
        west, south, east, north = record["bbox"]
        lat, lon = (south + north) / 2, (west + east) / 2
        crs = utm_for(lat, lon)
        fwd = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
        xs, ys = fwd.transform([west, east, west, east], [south, south, north, north])
        bounds = (min(xs), min(ys), max(xs), max(ys))
    else:
        lat, lon = centre
        crs = utm_for(lat, lon)
        x, y = Transformer.from_crs("EPSG:4326", crs, always_xy=True).transform(lon, lat)
        bounds = (x - HALF, y - HALF, x + HALF, y + HALF)
    snap = lambda v, up: (np.ceil if up else np.floor)(v / PIXEL) * PIXEL
    bounds = (snap(bounds[0], False), snap(bounds[1], False), snap(bounds[2], True), snap(bounds[3], True))
    back = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    lons, lats = back.transform([bounds[0], bounds[2], bounds[0], bounds[2]], [bounds[1], bounds[1], bounds[3], bounds[3]])
    return crs, bounds, [min(lons), min(lats), max(lons), max(lats)]


def warp(href: str, crs: str, bounds: tuple, nearest: bool, nodata: float = 0, *, opener=None) -> np.ndarray:
    import rasterio
    from rasterio.enums import Resampling
    from rasterio.transform import from_bounds
    from rasterio.vrt import WarpedVRT

    width, height = int(round((bounds[2] - bounds[0]) / PIXEL)), int(round((bounds[3] - bounds[1]) / PIXEL))
    with (opener or rasterio.open)(href) as src, WarpedVRT(src, crs=crs, transform=from_bounds(*bounds, width, height), width=width, height=height,
                                               nodata=nodata, resampling=Resampling.nearest if nearest else Resampling.average) as vrt:
        return vrt.read(1)


def boa_offset(item, *, opener=None) -> float:
    """Same rule as the rivals page: remove the 1000 offset unless the archive already did."""
    import rasterio

    if float(item.properties.get("s2:processing_baseline") or 0) < 4 or item.properties.get("earthsearch:boa_offset_applied"):
        return 0.0
    with (opener or rasterio.open)(item.assets["blue"].href) as src:
        sample = src.read(1, out_shape=(src.height // 32, src.width // 32))
    return 0.0 if (sample[sample > 0] < 1000).mean() > 0.001 else 1000.0


def read_scene(items: list, crs: str, bounds: tuple, *, opener=None) -> tuple[dict, list[str]]:
    """Bands on the grid, filled from the items in order (tiles of one pass, or one tile)."""
    out: dict[str, np.ndarray] = {}
    used = []
    for item in items:
        got = {b: warp(item.assets[a].href, crs, bounds, nearest=b == "SCL", opener=opener).astype("float32") for b, a in ASSETS.items()}
        if not out:
            out = {b: np.zeros_like(v) for b, v in got.items()}
        fill = (out["SCL"] == 0) & np.all([v > 0 for v in got.values()], axis=0)
        if not fill.any():
            continue
        offset = boa_offset(item, opener=opener)
        for band, value in got.items():
            out[band][fill] = value[fill] if band == "SCL" else (value[fill] - offset) / 10000
        used.append(item.id)
        if not (out["SCL"] == 0).any():
            break
    return out, used


def gallery_items(record: dict, box: list[float]) -> list:
    from pystac_client import Client

    when = datetime.fromisoformat(record["acquisitionTimestamp"].replace("Z", "+00:00"))
    span = "/".join((when + timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M:%SZ") for m in (-5, 5))
    tile = re.search(r"_T(\w{5})_", record["sceneId"]).group(1)
    items = sorted(Client.open(STAC).search(collections=["sentinel-2-l2a"], bbox=box, datetime=span).items(),
                   key=lambda i: i.properties.get("created", ""), reverse=True)
    return sorted(items, key=lambda i: tile not in i.id)


def pass_of(item_id: str) -> tuple[str, str]:
    """Satellite and date: one pass. Earth Search ids look like S2B_3VWH_20210927_1_L2A."""
    parts = item_id.split("_")
    return parts[0], parts[2]


def pick_scene(window: tuple[str, str], crs: str, bounds: tuple, box: list[float],
               *, audit: list[dict] | None = None, opener=None) -> tuple[dict, list[str], list[str]]:
    """Lowest tile cloud first, earlier on a tie; first one covering the frame with 80%+ kept classes."""
    from pystac_client import Client

    items = list(Client.open(STAC).search(collections=["sentinel-2-l2a"], bbox=box, datetime="/".join(window)).items())
    items.sort(key=lambda i: (i.properties.get("eo:cloud_cover", 100), i.properties["datetime"]))
    rejected, seen = [], set()
    for item in items:
        pass_key = pass_of(item.id)
        if pass_key in seen:
            continue
        seen.add(pass_key)
        # The lowest-cloud tile of the pass first, then its other tiles, latest processing first.
        others = sorted((i for i in items if pass_of(i.id) == pass_key and i is not item),
                        key=lambda i: i.properties.get("created", ""), reverse=True)
        group = [item, *others]
        scl = np.zeros(1)
        for tile in group:
            part = warp(tile.assets["scl"].href, crs, bounds, nearest=True, opener=opener)
            scl = part if scl.size == 1 else np.where(scl == 0, part, scl)
        cover, kept = float((scl > 0).mean()), float(np.isin(scl, KEEP_SCL).mean())
        if audit is not None:
            audit.append(dict(ids=[tile.id for tile in group], coverage=cover, kept=kept))
        if cover >= MIN_COVER and kept >= MIN_CLASS_SHARE:
            bands, used = read_scene(group, crs, bounds, opener=opener)
            return bands, used, rejected
        rejected.append(f"{pass_key} cover {cover:.2f} kept {kept:.2f}")
    raise RuntimeError(f"no scene in {window} passes the frame rule")


def water_map(crs: str, bounds: tuple, box: list[float]) -> np.ndarray:
    from pystac_client import Client

    token = json.loads(fetch(f"{PC_STAC.replace('/stac/v1', '/sas/v1/token')}/jrc-gsw", 60))["token"]
    out = None
    for item in Client.open(PC_STAC).search(collections=["jrc-gsw"], bbox=box).items():
        part = warp(f"{item.assets['occurrence'].href}?{token}", crs, bounds, nearest=True, nodata=255).astype("int16")
        out = part if out is None else np.where(out == 255, part, out)
    if out is None:
        raise RuntimeError("no surface-water tile for this frame")
    return out


def fetch(url: str, timeout: int, tries: int = 4) -> bytes:
    """GET with retries: CropScape often times out on the first handshake."""
    import time

    for attempt in range(tries):
        try:
            return urllib.request.urlopen(url, timeout=timeout).read()
        except OSError as exc:
            if attempt == tries - 1:
                raise
            print(f"  retrying after {type(exc).__name__}", flush=True)
            time.sleep(10 * (attempt + 1))
    raise AssertionError("unreachable")


def crop_map(crs: str, bounds: tuple, year: int, cache: Path) -> np.ndarray:
    from pyproj import Transformer

    fwd = Transformer.from_crs(crs, "EPSG:5070", always_xy=True)
    xs, ys = fwd.transform([bounds[0], bounds[2], bounds[0], bounds[2]], [bounds[1], bounds[1], bounds[3], bounds[3]])
    box = ",".join(str(int(v)) for v in (min(xs) - 300, min(ys) - 300, max(xs) + 300, max(ys) + 300))
    path = cache / f"cdl_{year}_{box.replace(',', '_')}.tif"
    if not path.exists():
        reply = fetch(f"{CROPSCAPE}?{urllib.parse.urlencode({'year': year, 'bbox': box})}", 120).decode()
        url = re.search(r"<returnURL>(.*?)</returnURL>", reply).group(1)
        path.write_bytes(fetch(url, 300))
    return warp(str(path), crs, bounds, nearest=True).astype("int16")


def worldcover_map(crs: str, bounds: tuple, box: list[float]) -> np.ndarray:
    """ESA WorldCover 2021 (v200) class codes on the grid; 0 where no tile."""
    from pystac_client import Client

    token = json.loads(fetch(f"{PC_STAC.replace('/stac/v1', '/sas/v1/token')}/esa-worldcover", 60))["token"]
    items = Client.open(PC_STAC).search(collections=["esa-worldcover"], bbox=box,
                                        query={"esa_worldcover:product_version": {"eq": "2.0.0"}}).items()
    out = None
    for item in items:
        part = warp(f"{item.assets['map'].href}?{token}", crs, bounds, nearest=True).astype("int16")
        out = part if out is None else np.where(out == 0, part, out)
    if out is None:
        raise RuntimeError("no WorldCover tile for this frame")
    return out


def osm_identity(data: dict, raw: bytes) -> dict:
    """Ignore server headers and feature order for the geometry/content check."""
    features = sorted(data["elements"], key=lambda e: (e["type"], e["id"]))
    encoded = json.dumps(features, sort_keys=True, separators=(",", ":")).encode()
    return {"timestamp_osm_base": data["osm3s"]["timestamp_osm_base"],
            "sha256": hashlib.sha256(raw).hexdigest(), "elements_sha256": hashlib.sha256(encoded).hexdigest()}


def overpass(box: list[float], cache: Path, name: str, snapshot: dict | None = None) -> dict:
    """Fetch an optional historical OSM snapshot. Verify cached and downloaded geometries alike."""
    import time

    def checked(data: dict, raw: bytes) -> dict:
        if snapshot and osm_identity(data, raw)["elements_sha256"] != snapshot["elements_sha256"]:
            raise RuntimeError(f"OSM features changed for {name}. Use the archived --inputs or --reselect.")
        return data

    path = cache / f"osm-{name}.json"
    if path.exists():
        raw = path.read_bytes()
        return checked(json.loads(raw), raw)
    s, w, n, e = box[1], box[0], box[3], box[2]
    date = f'[date:"{snapshot["timestamp_osm_base"]}"]' if snapshot else ""
    query = (f"[out:json][timeout:180]{date};("
             f'way["amenity"="parking"]({s},{w},{n},{e});relation["amenity"="parking"]({s},{w},{n},{e});'
             f'way["aeroway"="apron"]({s},{w},{n},{e});relation["aeroway"="apron"]({s},{w},{n},{e});'
             f'way["aeroway"~"^(runway|taxiway)$"]({s},{w},{n},{e}););out geom;')
    body = urllib.parse.urlencode({"data": query}).encode()
    for attempt in range(8):
        url = OVERPASS[attempt % len(OVERPASS)]
        try:
            request = urllib.request.Request(url, data=body, headers={"User-Agent": USER_AGENT})
            data = json.loads(urllib.request.urlopen(request, timeout=240).read())
            if data.get("remark") or "elements" not in data:
                raise ValueError("incomplete Overpass response")
            raw = json.dumps(data).encode()
            checked(data, raw)
            path.write_bytes(raw)
            return data
        except (OSError, ValueError) as exc:
            print(f"  overpass retry after {type(exc).__name__}", flush=True)
            time.sleep(15 * (attempt + 1))
    raise RuntimeError("Overpass did not answer")


def surface_matches(tags: dict, surface: str | None) -> bool:
    """Every feature when surface is None; otherwise only features tagged with that surface."""
    return surface is None or tags.get("surface", "").strip().lower() == surface


def paved_map(crs: str, bounds: tuple, box: list[float], cache: Path, name: str, surface: str | None = None) -> np.ndarray:
    """Pixels inside mapped parking lots and aprons, or on runways and taxiways at their width."""
    from pyproj import Transformer
    from rasterio.features import rasterize
    from rasterio.transform import from_bounds
    from scipy.ndimage import binary_dilation

    data = overpass(box, cache, name)
    to = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
    width, height = int(round((bounds[2] - bounds[0]) / PIXEL)), int(round((bounds[3] - bounds[1]) / PIXEL))
    grid = from_bounds(*bounds, width, height)

    def ring(points: list[dict]) -> list[tuple[float, float]]:
        xs, ys = to.transform([p["lon"] for p in points], [p["lat"] for p in points])
        return list(zip(xs, ys))

    areas, lines = [], {}
    for element in data.get("elements", []):
        tags = element.get("tags", {})
        if not surface_matches(tags, surface):
            continue
        if element["type"] == "way" and tags.get("aeroway") in RUNWAY_WIDTH_M:
            try:
                metres = float(str(tags.get("width", "")).split()[0])
            except (ValueError, IndexError):
                metres = RUNWAY_WIDTH_M[tags["aeroway"]]
            radius = max(0, int(round(metres / 2 / PIXEL)))
            lines.setdefault(radius, []).append({"type": "LineString", "coordinates": ring(element["geometry"])})
            continue
        # Areas: closed ways, and the closed outer rings of multipolygon relations. Holes are ignored.
        rings = [element["geometry"]] if element["type"] == "way" else [
            m["geometry"] for m in element.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
        for points in rings:
            if len(points) >= 4 and (points[0]["lat"], points[0]["lon"]) == (points[-1]["lat"], points[-1]["lon"]):
                areas.append({"type": "Polygon", "coordinates": [ring(points)]})
    mask = np.zeros((height, width), bool)
    if areas:
        mask |= rasterize(((g, 1) for g in areas), out_shape=(height, width), transform=grid, fill=0).astype(bool)
    for radius, group in lines.items():
        drawn = rasterize(((g, 1) for g in group), out_shape=(height, width), transform=grid, fill=0, all_touched=True).astype(bool)
        mask |= binary_dilation(drawn, structure=disk(radius)) if radius else drawn
    return mask


def preview(path: Path, bands: dict, target: np.ndarray, background: np.ndarray) -> None:
    """True colour with target in cyan and background in magenta, to check the map sits on the image."""
    from PIL import Image

    rgb = np.clip(np.stack([bands["B04"], bands["B03"], bands["B02"]], -1) * 3.5, 0, 1)
    rgb[target] = rgb[target] * 0.4 + np.array([0, 1, 1]) * 0.6
    rgb[background] = rgb[background] * 0.75 + np.array([1, 0, 1]) * 0.25
    Image.fromarray((rgb * 255).astype("uint8")).save(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--only", nargs="+", default=list(SITES), choices=list(SITES))
    parser.add_argument("--cache", type=Path, required=True, help="working folder for downloads and outputs")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--reselect", action="store_true", help="search again using the original rules in an empty --cache")
    mode.add_argument("--inputs", type=Path, help="offline directory of archived <run>.npz and osm-<run>.json inputs")
    parser.add_argument("--masks", type=Path, help="offline class masks for --inputs (default evidence/replay/masks)")
    args = parser.parse_args()
    if args.masks and not args.inputs:
        parser.error("--masks requires --inputs")
    if args.inputs:
        args.masks = args.masks or ROOT / "evidence/replay/masks"
        if args.cache.resolve() in {args.inputs.resolve(), args.masks.resolve()}:
            parser.error("use a separate --cache to keep archived inputs read-only")
    if args.reselect and args.cache.exists() and any(args.cache.iterdir()):
        parser.error("--reselect requires an empty --cache")
    out = args.cache / "reference-maps.csv"
    if out.resolve() == (EVIDENCE / out.name).resolve():
        parser.error("use a working directory outside the published evidence")
    os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
    os.environ.setdefault("AWS_NO_SIGN_REQUEST", "YES")
    args.cache.mkdir(parents=True, exist_ok=True)
    manifest = load_frozen()
    source = args.inputs or args.cache
    rows, inventory = [], {}
    for key in args.only:
        base = key.split("-")[0]
        record = manifest["gallery"][base]
        scored = 0
        for n, (site, centre, window) in enumerate(SITES[key]):
            if scored >= QUALIFYING.get(key, len(SITES[key])):
                break
            name = f"{key}-{n}"
            scene = manifest["scenes"][name]
            crs, bounds, box = frame_for(record, centre)
            if not args.reselect and (scene["crs"] != crs or scene["bounds"] != list(bounds)):
                raise ValueError(f"{name}: historical grid mismatch")
            saved = source / f"{name}.npz"
            if saved.exists() or args.inputs:
                with np.load(saved, allow_pickle=False) as data:
                    bands, used, rejected = {b: data[b] for b in ASSETS}, [str(i) for i in data["used"]], []
            elif not args.reselect:
                bands, used = read_scene(pinned_items(scene["ids"]), crs, bounds)
                rejected = []
            elif centre is None:
                bands, used = read_scene(gallery_items(record, box), crs, bounds)
                rejected = []
            else:
                bands, used, rejected = pick_scene(window, crs, bounds, box)
            if not args.reselect:
                check_bands(scene, bands, used)
            if not saved.exists() and not args.inputs:
                np.savez_compressed(saved, used=used, **bands)
            inventory[name] = {"site": site, "crs": crs, "bounds": list(bounds), "ids": used,
                               "bands_sha256": bands_hash(bands) if args.reselect else scene["bands_sha256"]}
            if base == "pcadi":
                path = source / f"osm-{name}.json"
                if args.inputs:
                    if hashlib.sha256(path.read_bytes()).hexdigest() != scene["osm"]["sha256"]:
                        raise ValueError(f"{path}: archived OSM response checksum mismatch")
                    inventory[name]["osm"] = scene["osm"]
                else:
                    data = overpass(box, source, name, None if args.reselect else scene["osm"])
                    inventory[name]["osm"] = osm_identity(data, path.read_bytes())
            valid = np.isin(bands["SCL"], KEEP_SCL) & np.all([bands[b] > 0 for b in ASSETS if b != "SCL"], axis=0)
            edge = int(round(EDGE_M[base] / PIXEL))
            extra = {}
            if args.inputs:
                target, background = archived_masks(args.masks / f"{name}.npz", valid)
            elif key == "mepsi":
                target, background = water_classes(water_map(crs, bounds, box), valid, edge)
            elif key == "tfidi":
                target, background = tidal_classes(water_map(crs, bounds, box), valid, edge)
            elif key == "hsai":
                target, background = cover_classes(worldcover_map(crs, bounds, box), valid, edge)
            elif key == "pcadi":
                target, background = paved_classes(paved_map(crs, bounds, box, args.cache, f"{key}-{n}"),
                                                   worldcover_map(crs, bounds, box), valid, edge)
            elif key == "pcadi-asphalt":
                worldcover = worldcover_map(crs, bounds, box)
                paved = paved_map(crs, bounds, box, args.cache, name)
                asphalt = paved_map(crs, bounds, box, args.cache, name, surface="asphalt")
                target, background = asphalt_classes(asphalt, paved, worldcover, valid, edge)
            else:
                year = int(re.search(r"_(\d{4})\d{4}_", used[0]).group(1))  # Earth Search ids: S2A_15TYF_20220309_0_L2A
                target, background = crop_classes(crop_map(crs, bounds, year, args.cache), valid, edge)
            digest = masks_hash(target, background)
            if not args.reselect and digest != scene["masks_sha256"]:
                raise ValueError(f"{name}: label membership differs from the published run")
            inventory[name]["masks_sha256"] = digest
            if key == "pcadi-asphalt":
                concrete = paved_map(crs, bounds, box, source, name, surface="concrete")
                concrete_inside = valid & concrete & ~near(~concrete, edge)
                extra = {"concrete_px": int(concrete_inside.sum())}
            preview(args.cache / f"{key}-{n}-classes.png", bands, target, background)
            ours = np.clip(OURS[base](bands).astype("float64"), 0, 1)
            rival = RIVAL[base][2](bands).astype("float64")
            n1, n0 = int(target.sum()), int(background.sum())
            row = {"record": key.upper(), "site": site, "scene": used[0], "tiles": len(used), "frame_km": f"{(bounds[2]-bounds[0])/1000:.1f} x {(bounds[3]-bounds[1])/1000:.1f}",
                   "used_pct": round(float(valid.mean()) * 100, 1), "target_px": n1, "background_px": n0}
            if n1 < MIN_PIXELS or n0 < MIN_PIXELS:
                row.update(auc_ours="", auc_rival="", rival=RIVAL[base][0], gap="", result="too few pixels", ours_zero_target_pct="", ours_zero_background_pct="")
            else:
                a, b = auc(ours[target], ours[background]), auc(rival[target], rival[background])
                scored += 1
                row.update(auc_ours=round(a, 3), auc_rival=round(b, 3), rival=RIVAL[base][0], gap=round(a - b, 3), result=result(a, b),
                           ours_zero_target_pct=round(float((ours[target] == 0).mean()) * 100, 1),
                           ours_zero_background_pct=round(float((ours[background] == 0).mean()) * 100, 1))
            if extra:
                # Secondary contrast: asphalt against concrete interiors. Reported, never sets the verdict.
                c = extra["concrete_px"]
                if n1 >= MIN_PIXELS and c >= MIN_PIXELS:
                    concrete_px = concrete_inside
                    extra.update(asphalt_vs_concrete_ours=round(auc(ours[target], ours[concrete_px]), 3),
                                 asphalt_vs_concrete_rival=round(auc(rival[target], rival[concrete_px]), 3))
                row.update(extra)
            rows.append(row)
            print(json.dumps(row, ensure_ascii=False), *(["  rejected first: " + r for r in rejected[:5]] if rejected else []), sep="\n", flush=True)
    if not args.reselect:
        check_published(rows, args.only)
    fields = list(dict.fromkeys(f for r in rows for f in r))
    with out.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, restval="", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    method = "offline" if args.inputs else "reselected" if args.reselect else "pinned"
    (args.cache / "input-scenes.json").write_text(json.dumps(
        {"mode": method, "scenes": inventory}, ensure_ascii=False, indent=2) + "\n")
    print(f"{method}: {len(rows)} rows written to {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
