#!/usr/bin/env python3
"""Render scene-pinned Limn Atlas comparisons through Copernicus Sentinel Hub."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import logging
import os
import subprocess
import tarfile
from datetime import date, datetime, time, timedelta, timezone
from importlib.util import find_spec
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from typing import Any

import requests
from dotenv import load_dotenv
from PIL import Image

from qc_atlas_bookmarks import ROOT, bookmark_bbox
from qc_atlas_visual_alignment import TRUE_COLOR_EVALSCRIPT

DOCS = ROOT / "docs"
COLLECTION = "sentinel-2-l2a"
SENTINEL_HUB = "https://sh.dataspace.copernicus.eu"
TOKEN_URL = "https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token"
SIZE = 512
MAX_CLOUD = 30
MIN_COVERAGE = 0.90
SHAPELY_INSTALL = "Gallery footprint checks require Shapely. Install it with: python3 -m pip install Shapely==2.1.2"
TIMEOUT = 90
# Process sometimes answers 200 with no tiles for a scene Catalog just listed.
ATTEMPTS = 6
RETRY_SECONDS = 3
LOGGER = logging.getLogger(__name__)

# Records whose overlay follows something a reader can see in the paired True Color frame.
# Ten come from the 2026-10-25 visual screen. The 2026-12-14 review of every live
# Sentinel-2 record added ttapi and mhssp, then six more after their bookmarks moved
# to a better date or site. The 2026-12-15 review withdrew mhssp, lrdvsi, lfgvi, and rrfi.
# The 2026-12-17 reference-map tests withdrew mepsi and tfidi.
# Order is by evidence level: cross-site tested, demonstrated, experimental.
FEATURED = {
    "bhdfsi": "Hillside reflectance cannot establish debris-flow susceptibility.",
    "cduai": "Red-brown water colour does not measure sediment concentration or its source.",
    "csrc": "Scum, turbidity, and wind-driven patterns can produce similar water-surface contrast.",
    "hsai": "Low vegetation and bare surfaces do not measure access to shade.",
    "pcei": "Bare milled peat and ploughed fields both respond; the overlay does not measure peat carbon.",
    "cctti": "Greenness on one date cannot identify cover crops; lawns respond too.",
    "pcadi": "Dark paved surfaces do not reveal pavement age or condition.",
    "ecaci": "Surface reflectance does not measure temperature or canopy loss over time.",
    "ttapi": "Exposed wet ground at a thaw slump does not establish thaw rate, peat chemistry, or emissions.",
    "kcdsi": "Rough water and sun glint also respond; one date cannot measure kelp density or stress.",
    "peti": "Water reflectance alone cannot establish bloom identity or whether the bloom produces toxins.",
    "lfmpi": "The reflectance contrast does not quantify live-fuel moisture.",
    "pdsdi": "Crop type, growth stage, and moisture can each change the response.",
    "npdefi": "Crop reflectance alone cannot distinguish nitrogen from phosphorus limitation.",
    "wdacsi": "Fallow fields at a wetland edge do not measure drainage or subsidence.",
}


# Records demoted to context-only on 2026-12-14, four more on 2026-12-15, and mepsi and tfidi on 2026-12-17. Each frame shows what the
# retained script lit in place of its target. The frame is not the registry bookmark.
FAILED = {
    "tdrasi": {
        "lat": -10.69, "lng": -76.26, "zoom": 11, "date": "2021-08-01",
        "frame": "Cerro de Pasco, Peru",
        "reason": "The overlay lights nearly the whole dry landscape and leaves the mine pits and tailings dark.",
    },
    "cbsdi": {
        "lat": -23.45, "lng": 151.95, "zoom": 12, "date": "2021-08-20",
        "frame": "Heron Reef, Great Barrier Reef",
        "reason": "The overlay stays blank over a plainly visible reef. The formula needs green and red to be nearly equal, and shallow reef is much greener than red.",
    },
    "fcli": {
        "lat": 29.77, "lng": -95.64, "zoom": 12, "date": "2018-12-15",
        "frame": "Addicks Reservoir, Houston TX",
        "reason": "The overlay follows freeways and commercial strips. The reservoir floodplain stays dark.",
    },
    "ipvsi": {
        "lat": 41.9, "lng": -83.2, "zoom": 11, "date": "2021-09-01",
        "frame": "Detroit River mouth, Lake Erie",
        "reason": "The overlay lights dense crops inland as well as shoreline vegetation, so it does not single out marsh. Nothing in it is specific to Phragmites.",
    },
    "wdptzi": {
        "lat": 61.5, "lng": 69.0, "zoom": 11, "date": "2021-08-15",
        "frame": "West Siberian peatland",
        "reason": "The overlay lights most of the landscape, not the margins between wet and dry peat. The lit area also changed sharply between nearby dates.",
    },
    "epdi": {
        "lat": 36.90, "lng": -121.75, "zoom": 11, "date": "2023-04-01",
        "frame": "Pajaro River mouth CA, after the March 2023 levee breach",
        "reason": "The sediment plume is plain in True Color. The overlay lights the river channel, a few ponds, and a sliver of the plume.",
    },
    "tperi": {
        "lat": 72.35, "lng": 126.3, "zoom": 11, "date": "2021-08-10",
        "frame": "Lena Delta, Siberia",
        "reason": "The overlay lights river sandbars. The ponds in this frame stay dark, as they did at four other Arctic sites.",
    },
    "smpdi": {
        "lat": 35.7, "lng": 120.6, "zoom": 10, "date": "2021-06-25",
        "frame": "Yellow Sea off Qingdao, China, during the 2021 green tide",
        "reason": "The overlay lights open water and leaves the floating seaweed mats dark, the reverse of its purpose.",
    },
    "sabsi": {
        "lat": 67.05, "lng": -49.0, "zoom": 11, "date": "2021-08-15",
        "frame": "Greenland ice sheet dark zone",
        "reason": "The overlay lights the whitest snow. Its brightness gate excludes the darker ice where algae grow.",
    },
    "lisi": {
        "lat": 9.15, "lng": -79.85, "zoom": 12, "date": "2021-03-15",
        "frame": "Barro Colorado Island, Panama",
        "reason": "The overlay separates forest from water and clearings, as a greenness index would. Nothing in it is specific to lianas.",
    },
    "dlpehi": {
        "lat": 9.0, "lng": 42.0, "zoom": 10, "date": "2020-03-05",
        "frame": "Eastern Ethiopia, 2020 locust outbreak region",
        "reason": "The overlay is almost blank across the rangeland it was meant to describe.",
    },
    "mhssp": {
        "lat": 29.0, "lng": -89.5, "zoom": 10, "date": "2021-07-01",
        "frame": "Mississippi River Delta, Louisiana",
        "reason": "The overlay follows muddy river water. It was meant to mark oxygen-poor wetland surfaces, and it cannot measure oxygen or methane.",
    },
    "lrdvsi": {
        "lat": 42.925, "lng": -76.845, "zoom": 13, "date": "2021-06-27",
        "frame": "Seneca Meadows Landfill, New York",
        "reason": "The overlay lights ordinary ponds and the nearby river. The formula responds to any open water, so it shows nothing about leachate.",
    },
    "lfgvi": {
        "lat": 42.925, "lng": -76.845, "zoom": 13, "date": "2021-08-06",
        "frame": "Seneca Meadows Landfill, New York",
        "reason": "The overlay lights the bare surface of the landfill and bare lots in town. It was meant to mark vegetation stressed by landfill gas.",
    },
    "rrfi": {
        "lat": 35.69, "lng": -105.95, "zoom": 11, "date": "2021-05-18",
        "frame": "Santa Fe, New Mexico",
        "reason": "The overlay lights dry open ground across the frame and does not single out the river corridor.",
    },
    # The gallery frame itself: most of its lakes stay dark.
    "mepsi": {
        "lat": 62.5, "lng": 76.0, "zoom": 10, "date": "2021-09-27",
        "frame": "West Siberian Plain, thermokarst lakes",
        "reason": "The overlay lights a few lakes and leaves most dark. Against a map of permanent water at three sites it missed 62% to 98% of it, and plain NDWI did far better. Its algae gate rejects dark tundra lakes.",
    },
    # The gallery frame itself.
    "tfidi": {
        "lat": 37.76, "lng": 119.18, "zoom": 11, "date": "2021-09-08",
        "frame": "Yellow River Delta, China",
        "reason": "The overlay lights a thin fringe and leaves most intermittently flooded ground dark. Against a map of ground that is sometimes under water at three sites it missed 69% to 84% of it, and plain NDWI did far better.",
    },
}


class SceneUnavailable(ValueError):
    """A request could not establish a unique matching tile."""

    def __init__(self, reason: str, *, best_coverage: float | None = None, transient: bool = False):
        super().__init__(reason)
        self.best_coverage = best_coverage
        self.transient = transient


def load_selection(candidates: bool = False, failed: bool = False) -> list[dict[str, Any]]:
    """Return the featured records, every live Sentinel-2 record, or the demoted records."""
    export = """
import { ATLAS_INDICES } from './src/atlas-indices.js';
console.log(JSON.stringify(ATLAS_INDICES.map(({
  key, acronym, name, formula, implementedFormula, bookmark, evalscript, canRender, platformShort, evidenceLevel, evidenceNote
}) => ({ key, acronym, name, formula, implementedFormula, bookmark, evalscript, canRender, platformShort, evidenceLevel, evidenceNote }))));
"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", export],
        check=True, cwd=ROOT, capture_output=True, text=True,
    )
    records = {record["key"]: record for record in json.loads(result.stdout)}
    if failed:
        selection = []
        for key, frame in FAILED.items():
            record = records[key]
            if record["canRender"] or not record["evalscript"]:
                raise ValueError(f"The failed-page index {key} must be non-live with a retained evalscript")
            bbox = bookmark_bbox(frame["lat"], frame["lng"], frame["zoom"], SIZE)
            selection.append({
                **record,
                # The retained script runs on the review frame, not the registry bookmark.
                "bookmark": {**record["bookmark"], **{name: frame[name] for name in ("lat", "lng", "zoom", "date")}},
                "bbox": [round(value, 7) for value in bbox],
                "inferenceLimit": frame["reason"],
                "frameLabel": frame["frame"],
                "retainedFormula": record["formula"],
            })
        return selection
    chosen = FEATURED
    if candidates:
        # Candidate frames are for visual review only, so they carry no limit text yet.
        chosen = {
            key: FEATURED.get(key, "")
            for key, record in records.items()
            if record["canRender"] and record["evalscript"] and record["platformShort"] == "S2"
        }
    selection = []
    for key, limit in chosen.items():
        record = records[key]
        if not record["canRender"] or not record["evalscript"]:
            raise ValueError(f"The selected index {key} has no live evalscript")
        bookmark = record["bookmark"]
        bbox = bookmark_bbox(bookmark["lat"], bookmark["lng"], bookmark["zoom"], SIZE)
        selection.append({
            **record,
            "bbox": [round(value, 7) for value in bbox],
            "inferenceLimit": limit,
        })
    return selection


def base_entry(record: dict[str, Any]) -> dict[str, Any]:
    return {
        **{key: record[key] for key in ("key", "acronym", "name", "implementedFormula", "inferenceLimit", "bbox")},
        **{key: record[key] for key in ("frameLabel", "retainedFormula") if key in record},
        **{key: record[key] for key in ("evidenceLevel", "evidenceNote") if record.get(key)},
        "evalscriptSha256": hashlib.sha256(record["evalscript"].encode()).hexdigest(),
        "acquisitionTimestamp": None,
        "sceneId": None,
        "cloudCover": None,
        "catalogBboxCoveragePct": None,
        "trueColorValidPct": None,
        "renderDate": None,
        "images": None,
    }


def iso(moment: datetime) -> str:
    return moment.isoformat().replace("+00:00", "Z")


def datatake(product_id: str) -> str | None:
    """Identify the satellite pass a product belongs to, ignoring its MGRS tile."""
    parts = product_id.removesuffix(".SAFE").split("_")
    if len(parts) != 7 or not parts[5].startswith("T"):
        return None
    return "_".join(parts[:5])


def catalog_scene(
    session: requests.Session, record: dict[str, Any],
) -> tuple[list[dict[str, Any]], float]:
    """Choose one tile, or adjacent tiles of one pass when no single tile covers the frame."""
    from shapely.errors import ShapelyError
    from shapely.geometry import box, shape
    from shapely.ops import unary_union

    end = datetime.combine(date.fromisoformat(record["bookmark"]["date"]), time.max, timezone.utc)
    start = (end - timedelta(days=15)).replace(hour=0, minute=0, second=0, microsecond=0)
    query = {
        "collections": [COLLECTION],
        "bbox": record["bbox"],
        "datetime": f"{iso(start)}/{iso(end.replace(microsecond=0))}",
        "limit": 100,
    }
    # Use the same longitude/latitude rectangle as the CRS84 Process output.
    extent = box(*record["bbox"])
    candidates = []
    seen_pages = set()
    while True:
        response = session.post(f"{SENTINEL_HUB}/catalog/v1/search", json=query, timeout=TIMEOUT)
        response.raise_for_status()
        page = response.json()
        for item in page["features"]:
            properties = item["properties"]
            cloud = properties.get("eo:cloud_cover")
            acquired = properties.get("datetime")
            if not (item.get("id") and acquired and isinstance(cloud, (int, float)) and 0 <= cloud <= MAX_CLOUD):
                continue
            try:
                footprint = shape(item["geometry"])
                if not footprint.is_valid or footprint.geom_type not in ("Polygon", "MultiPolygon"):
                    continue
                coverage = footprint.intersection(extent).area / extent.area
            except (AttributeError, KeyError, TypeError, ValueError, ShapelyError):
                continue
            candidates.append((coverage, cloud, item["id"], item, footprint))
        cursor = page.get("context", {}).get("next")
        if cursor is None:
            break
        if cursor in seen_pages:
            raise SceneUnavailable("Catalog repeated a pagination cursor")
        seen_pages.add(cursor)
        query["next"] = cursor
    if not candidates:
        raise SceneUnavailable("Catalog found no scene with a usable footprint in the bookmark window at or below 30% cloud cover; best bbox coverage unavailable")
    # Options are single tiles that cover the frame, plus adjacent tiles of one
    # pass joined when no tile of that pass covers it alone. The clearest option
    # wins. Tile cloud cover is a whole-tile figure, so it only ranks scenes; the
    # True Color check judges the frame itself.
    options = [
        (cloud, -coverage, product, [item])
        for coverage, cloud, product, item, _ in candidates if coverage >= MIN_COVERAGE
    ]
    best = max(candidate[0] for candidate in candidates)
    passes: dict[str, list[tuple[Any, ...]]] = {}
    for candidate in candidates:
        name = datatake(candidate[2])
        if name:
            passes.setdefault(name, []).append(candidate)
    for name, tiles in passes.items():
        if len(tiles) < 2 or any(tile[0] >= MIN_COVERAGE for tile in tiles):
            continue
        joined = unary_union([tile[4] for tile in tiles]).intersection(extent).area / extent.area
        best = max(best, joined)
        if joined >= MIN_COVERAGE:
            ordered = [tile[3] for tile in sorted(tiles, key=lambda tile: tile[2])]
            options.append((max(tile[1] for tile in tiles), -joined, name, ordered))
    if options:
        _, negative_coverage, _, scenes = min(options, key=lambda option: option[:3])
        return scenes, -negative_coverage
    coverage = best
    raise SceneUnavailable(
        f"Best Catalog bbox coverage was {coverage:.2%}, below the {MIN_COVERAGE:.0%} minimum",
        best_coverage=coverage,
    )


def pin_evalscript(script: str, product_ids: list[str]) -> str:
    # Keep the original pixel math and masks. TILE supplies an array of samples
    # and exposes tile metadata, so adapt the existing single-sample function.
    # Where two tiles of one pass overlap, use the first sample that has data.
    products = json.dumps([product_id.removesuffix(".SAFE") for product_id in product_ids])
    return script + f"""
const galleryProducts = {products};
const gallerySetup = setup;
setup = function () {{
  const config = gallerySetup();
  config.mosaicking = 'TILE';
  return config;
}};
const galleryEvaluatePixel = evaluatePixel;
evaluatePixel = function (samples) {{
  if (samples.length === 0 || samples.length > galleryProducts.length) return [0, 0, 0, 0];
  return galleryEvaluatePixel(samples.find(sample => sample.dataMask !== 0) || samples[0]);
}};
function preProcessScenes(collections) {{
  collections.scenes.tiles = collections.scenes.tiles.filter(tile =>
    tile.dataPath && tile.dataPath.split('/').some(part => galleryProducts.includes(part.replace(/\\.SAFE$/, '')))
  );
  return collections;
}}
function updateOutputMetadata(scenes, inputMetadata, outputMetadata) {{
  outputMetadata.userData = {{ tiles: scenes.tiles.map(tile => ({{
    date: tile.date, dataPath: tile.dataPath, shId: tile.shId
  }})) }};
}}
"""


def process_image(
    session: requests.Session, bbox: list[float], scenes: list[dict[str, Any]], script: str,
) -> tuple[bytes, list[dict[str, Any]]]:
    products = [scene["id"].removesuffix(".SAFE") for scene in scenes]
    times = [datetime.fromisoformat(scene["properties"]["datetime"].replace("Z", "+00:00")) for scene in scenes]
    first, last = min(times), max(times)
    padding = timedelta(seconds=1)
    request = {
        "input": {
            "bounds": {"bbox": bbox, "properties": {"crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"}},
            "data": [{
                "type": COLLECTION,
                "dataFilter": {"timeRange": {"from": iso(first - padding), "to": iso(last + padding)}},
                "processing": {"upsampling": "BILINEAR", "downsampling": "BILINEAR"},
            }],
        },
        "output": {
            "width": SIZE,
            "height": SIZE,
            "responses": [
                {"identifier": "default", "format": {"type": "image/png"}},
                {"identifier": "userdata", "format": {"type": "application/json"}},
            ],
        },
        "evalscript": pin_evalscript(script, products),
    }
    response = session.post(
        f"{SENTINEL_HUB}/process/v1", json=request,
        headers={"Accept": "application/tar"}, timeout=TIMEOUT,
    )
    response.raise_for_status()
    with tarfile.open(fileobj=io.BytesIO(response.content), mode="r:*") as bundle:
        with bundle.extractfile("userdata.json") as metadata_file:
            tiles = json.load(metadata_file)["tiles"]
        if not 1 <= len(tiles) <= len(products):
            raise SceneUnavailable(
                f"Process reported {len(tiles)} matching tiles for {', '.join(products)}; expected 1 to {len(products)}",
                transient=not tiles,
            )
        used = set()
        for tile in tiles:
            matched = {part.removesuffix(".SAFE") for part in tile["dataPath"].split("/")} & set(products)
            tile_date = datetime.fromisoformat(tile["date"].replace("Z", "+00:00"))
            if len(matched) != 1 or matched & used or not first - padding <= tile_date <= last + padding:
                raise SceneUnavailable("Process tile identity or acquisition time disagrees with Catalog")
            used |= matched
        tiles = sorted(tiles, key=lambda tile: tile["dataPath"])
        with bundle.extractfile("default.png") as image_file:
            png = image_file.read()
    with Image.open(io.BytesIO(png)) as image:
        if image.format != "PNG" or image.size != (SIZE, SIZE):
            raise SceneUnavailable("Process returned an invalid PNG comparison frame")
        image.verify()
    return png, tiles


def process_with_retry(
    session: requests.Session, record: dict[str, Any], scenes: list[dict[str, Any]], script: str,
) -> tuple[bytes, list[dict[str, Any]]]:
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return process_image(session, record["bbox"], scenes, script)
        except SceneUnavailable as error:
            if not error.transient or attempt == ATTEMPTS:
                raise
            LOGGER.info("%s attempt %s: %s; retrying", record["key"], attempt, error)
            sleep(RETRY_SECONDS * attempt)
    raise AssertionError("unreachable")


def write_atomic(path: Path, data: bytes) -> None:
    # Stage alongside the destination so replace stays on the same filesystem.
    with NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as staged:
        temporary = Path(staged.name)
        try:
            staged.write(data)
            staged.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def render_entry(
    session: requests.Session, record: dict[str, Any], entry: dict[str, Any], out: Path = DOCS,
) -> None:
    scenes, coverage = catalog_scene(session, record)
    entry.update(
        acquisitionTimestamp=min(scene["properties"]["datetime"] for scene in scenes),
        sceneId=scenes[0]["id"],
        cloudCover=max(scene["properties"]["eo:cloud_cover"] for scene in scenes),
        catalogBboxCoveragePct=coverage * 100,
    )
    if len(scenes) > 1:
        # Adjacent tiles of one pass; the card lists every product.
        entry["sceneIds"] = [scene["id"] for scene in scenes]
    for attempt in range(1, ATTEMPTS + 1):
        true_color, color_tile = process_with_retry(session, record, scenes, TRUE_COLOR_EVALSCRIPT)
        overlay, overlay_tile = process_with_retry(session, record, scenes, record["evalscript"])
        with Image.open(io.BytesIO(overlay)) as frame:
            blank = frame.convert("RGBA").getchannel("A").getbbox() is None
        # A multi-tile answer can arrive with tiles missing, and an overlay can
        # arrive fully transparent for a scene that renders on the next request.
        complete = overlay_tile == color_tile and len(color_tile) == len(scenes)
        if complete and not blank:
            # An overlay has also arrived with part of its pixels missing while the
            # tile list looked complete, so accept it only when a second request
            # returns the same bytes.
            again, _ = process_with_retry(session, record, scenes, record["evalscript"])
            if again == overlay:
                break
            complete = False
        if attempt == ATTEMPTS:
            if complete:
                raise SceneUnavailable("Overlay has no visible pixels")
            raise SceneUnavailable("The overlay did not repeat, or the responses did not both return every Catalog tile")
        LOGGER.info("%s attempt %s: incomplete or blank answer; retrying", record["key"], attempt)
        sleep(RETRY_SECONDS * attempt)
    with Image.open(io.BytesIO(true_color)) as frame:
        alpha = frame.convert("RGBA").getchannel("A").histogram()
        valid = 1 - alpha[0] / sum(alpha)
    entry.update(trueColorValidPct=valid * 100, renderDate=datetime.now(timezone.utc).date().isoformat())
    if valid < MIN_COVERAGE:
        raise SceneUnavailable(f"True Color coverage was {valid:.2%}, below the {MIN_COVERAGE:.0%} minimum")

    # Derive filenames from the image pair so an interrupted run cannot
    # overwrite the images referenced by the existing manifest.
    revision = hashlib.sha256(overlay + true_color).hexdigest()[:16]
    prefix = f"img/{record['key']}-{revision}"
    image_paths = {"overlay": f"{prefix}-overlay.png", "trueColor": f"{prefix}-truecolor.png"}
    (out / "img").mkdir(parents=True, exist_ok=True)
    for label, image in (("overlay", overlay), ("trueColor", true_color)):
        write_atomic(out / image_paths[label], image)
    entry["images"] = image_paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="List selected indices and bboxes without network or file writes.")
    parser.add_argument("--only", help="Comma-separated keys to render. Other entries keep their manifest record.")
    parser.add_argument("--candidates", type=Path, help="Render every live Sentinel-2 record into this directory for visual review. docs/ is left alone.")
    parser.add_argument("--failed", action="store_true", help="Render the demoted records into docs/failed.json for the failed-overlay page.")
    args = parser.parse_args()
    if args.failed and args.candidates:
        parser.error("--failed and --candidates cannot be combined")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if not args.dry_run:
        if find_spec("shapely") is None:
            LOGGER.error(SHAPELY_INSTALL)
            return 2
        load_dotenv(ROOT / ".env", override=True)
        client_id = os.getenv("CDSE_CLIENT_ID", "").strip()
        secret = os.getenv("CDSE_CLIENT_SECRET", "").strip()
        if not client_id or not secret:
            LOGGER.error("Set CDSE_CLIENT_ID and CDSE_CLIENT_SECRET in .env before rendering.")
            return 2

    selection = load_selection(candidates=bool(args.candidates), failed=args.failed)
    out = args.candidates.resolve() if args.candidates else DOCS
    only = {key.strip() for key in args.only.split(",") if key.strip()} if args.only else None
    if only and only - {record["key"] for record in selection}:
        LOGGER.error("Unknown keys: %s", ", ".join(sorted(only - {record["key"] for record in selection})))
        return 2
    if args.dry_run:
        for record in selection:
            print(f"{record['key']}: {record['bbox']}")
        return 0

    manifest = out / ("failed.json" if args.failed else "gallery.json")
    kept = {}
    if only:
        kept = {entry["key"]: entry for entry in json.loads(manifest.read_text())}
    out.mkdir(parents=True, exist_ok=True)
    with requests.Session() as session:
        try:
            response = session.post(
                TOKEN_URL,
                data={"grant_type": "client_credentials", "client_id": client_id, "client_secret": secret},
                timeout=TIMEOUT,
            )
            response.raise_for_status()
            session.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
        except (requests.RequestException, ValueError, KeyError) as error:
            LOGGER.error("CDSE OAuth failed: %s", error)
            return 2

        entries = []
        rendered = 0
        for record in selection:
            entry = base_entry(record)
            previous = kept.get(record["key"])
            if only and record["key"] not in only and previous and previous["evalscriptSha256"] == entry["evalscriptSha256"]:
                entries.append({**entry, **previous})
                continue
            try:
                render_entry(session, record, entry, out)
                LOGGER.info("%s rendered from %s (%.2f%% valid True Color)", record["key"], entry["sceneId"], entry["trueColorValidPct"])
                rendered += 1
            except (requests.RequestException, ValueError, OSError, KeyError, tarfile.TarError) as error:
                if isinstance(error, requests.HTTPError) and error.response is not None and error.response.status_code == 401:
                    LOGGER.error("CDSE authorization failed while rendering %s", record["key"])
                    return 2
                LOGGER.warning("%s excluded: %s", record["key"], error)
                entry.update(status="excluded", skipReason=str(error))
                if isinstance(error, SceneUnavailable) and error.best_coverage is not None:
                    entry["catalogBboxCoveragePct"] = error.best_coverage * 100
            entries.append(entry)

    write_atomic(manifest, (json.dumps(entries, ensure_ascii=False, indent=2) + "\n").encode())
    LOGGER.info("Rendered %s of %s selected pairs", rendered, len(entries))
    return 0 if rendered else 1


if __name__ == "__main__":
    raise SystemExit(main())
