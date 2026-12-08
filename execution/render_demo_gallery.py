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
LOGGER = logging.getLogger(__name__)

# Exactly the context-visible keys from the 2026-10-25 visual screen.
FEATURED = {
    "bhdfsi": "Hillside reflectance cannot establish debris-flow susceptibility.",
    "lfmpi": "The reflectance contrast does not quantify live-fuel moisture.",
    "peti": "Water reflectance alone cannot establish bloom identity or whether the bloom produces toxins.",
    "csrc": "Scum, turbidity, and wind-driven patterns can produce similar water-surface contrast.",
    "rrfi": "Riparian vegetation loss requires a temporal baseline.",
    "npdefi": "Crop reflectance alone cannot distinguish nitrogen from phosphorus limitation.",
    "pdsdi": "Crop type, growth stage, and moisture can each change the response.",
    "ecaci": "Surface reflectance does not measure temperature or canopy loss over time.",
    "hsai": "Low vegetation and bare surfaces do not measure access to shade.",
    "mepsi": "Open-water reflectance does not measure methane release from ponds.",
    "dlpehi": "Sparse vegetation and bare soil do not establish locust egg-laying habitat.",
}


class SceneUnavailable(ValueError):
    """A request could not establish a unique matching tile."""

    def __init__(self, reason: str, *, best_coverage: float | None = None):
        super().__init__(reason)
        self.best_coverage = best_coverage


def load_selection() -> list[dict[str, Any]]:
    export = """
import { ATLAS_INDICES } from './src/atlas-indices.js';
console.log(JSON.stringify(ATLAS_INDICES.map(({
  key, acronym, name, implementedFormula, bookmark, evalscript, canRender
}) => ({ key, acronym, name, implementedFormula, bookmark, evalscript, canRender }))));
"""
    result = subprocess.run(
        ["node", "--input-type=module", "-e", export],
        check=True, cwd=ROOT, capture_output=True, text=True,
    )
    records = {record["key"]: record for record in json.loads(result.stdout)}
    selection = []
    for key, limit in FEATURED.items():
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


def catalog_scene(
    session: requests.Session, record: dict[str, Any],
) -> tuple[dict[str, Any], float]:
    from shapely.errors import ShapelyError
    from shapely.geometry import box, shape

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
            candidates.append((coverage, cloud, item["id"], item))
        cursor = page.get("context", {}).get("next")
        if cursor is None:
            break
        if cursor in seen_pages:
            raise SceneUnavailable("Catalog repeated a pagination cursor")
        seen_pages.add(cursor)
        query["next"] = cursor
    if not candidates:
        raise SceneUnavailable("Catalog found no scene with a usable footprint in the bookmark window at or below 30% cloud cover; best bbox coverage unavailable")
    coverage, _, _, item = min(candidates, key=lambda candidate: (-candidate[0], candidate[1], candidate[2]))
    if coverage < MIN_COVERAGE:
        raise SceneUnavailable(
            f"Best Catalog bbox coverage was {coverage:.2%}, below the {MIN_COVERAGE:.0%} minimum",
            best_coverage=coverage,
        )
    return item, coverage


def pin_evalscript(script: str, product_id: str) -> str:
    # Keep the original pixel math and masks. TILE supplies an array of samples
    # and exposes tile metadata, so adapt the existing single-sample function.
    product = json.dumps(product_id.removesuffix(".SAFE"))
    return script + f"""
const gallerySetup = setup;
setup = function () {{
  const config = gallerySetup();
  config.mosaicking = 'TILE';
  return config;
}};
const galleryEvaluatePixel = evaluatePixel;
evaluatePixel = function (samples) {{
  return samples.length === 1 ? galleryEvaluatePixel(samples[0]) : [0, 0, 0, 0];
}};
function preProcessScenes(collections) {{
  collections.scenes.tiles = collections.scenes.tiles.filter(tile =>
    tile.dataPath && tile.dataPath.split('/').some(part => part.replace(/\\.SAFE$/, '') === {product})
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
    session: requests.Session, bbox: list[float], scene: dict[str, Any], script: str,
) -> tuple[bytes, dict[str, Any]]:
    acquired = datetime.fromisoformat(scene["properties"]["datetime"].replace("Z", "+00:00"))
    padding = timedelta(seconds=1)
    request = {
        "input": {
            "bounds": {"bbox": bbox, "properties": {"crs": "http://www.opengis.net/def/crs/OGC/1.3/CRS84"}},
            "data": [{
                "type": COLLECTION,
                "dataFilter": {"timeRange": {"from": iso(acquired - padding), "to": iso(acquired + padding)}},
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
        "evalscript": pin_evalscript(script, scene["id"]),
    }
    response = session.post(
        f"{SENTINEL_HUB}/process/v1", json=request,
        headers={"Accept": "application/tar"}, timeout=TIMEOUT,
    )
    response.raise_for_status()
    with tarfile.open(fileobj=io.BytesIO(response.content), mode="r:*") as bundle:
        with bundle.extractfile("userdata.json") as metadata_file:
            tiles = json.load(metadata_file)["tiles"]
        if len(tiles) != 1:
            raise SceneUnavailable(f"Process reported {len(tiles)} matching tiles for {scene['id']}; expected one")
        tile = tiles[0]
        product_parts = {part.removesuffix(".SAFE") for part in tile["dataPath"].split("/")}
        tile_date = datetime.fromisoformat(tile["date"].replace("Z", "+00:00"))
        if scene["id"].removesuffix(".SAFE") not in product_parts or abs(tile_date - acquired) > padding:
            raise SceneUnavailable("Process tile identity or acquisition time disagrees with Catalog")
        with bundle.extractfile("default.png") as image_file:
            png = image_file.read()
    with Image.open(io.BytesIO(png)) as image:
        if image.format != "PNG" or image.size != (SIZE, SIZE):
            raise SceneUnavailable("Process returned an invalid PNG comparison frame")
        image.verify()
    return png, tile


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
    session: requests.Session, record: dict[str, Any], entry: dict[str, Any],
) -> None:
    scene, coverage = catalog_scene(session, record)
    entry.update(
        acquisitionTimestamp=scene["properties"]["datetime"],
        sceneId=scene["id"],
        cloudCover=scene["properties"]["eo:cloud_cover"],
        catalogBboxCoveragePct=coverage * 100,
    )
    true_color, color_tile = process_image(session, record["bbox"], scene, TRUE_COLOR_EVALSCRIPT)
    with Image.open(io.BytesIO(true_color)) as frame:
        alpha = frame.convert("RGBA").getchannel("A").histogram()
        valid = 1 - alpha[0] / sum(alpha)
    entry.update(trueColorValidPct=valid * 100, renderDate=datetime.now(timezone.utc).date().isoformat())
    if valid < MIN_COVERAGE:
        raise SceneUnavailable(f"True Color coverage was {valid:.2%}, below the {MIN_COVERAGE:.0%} minimum")
    overlay, overlay_tile = process_image(session, record["bbox"], scene, record["evalscript"])
    if overlay_tile != color_tile:
        raise SceneUnavailable("The overlay and True Color responses came from different tiles")
    with Image.open(io.BytesIO(overlay)) as frame:
        if frame.convert("RGBA").getchannel("A").getbbox() is None:
            raise SceneUnavailable("Overlay has no visible pixels")

    # Derive filenames from the image pair so an interrupted run cannot
    # overwrite the images referenced by the existing manifest.
    revision = hashlib.sha256(overlay + true_color).hexdigest()[:16]
    prefix = f"img/{record['key']}-{revision}"
    image_paths = {"overlay": f"{prefix}-overlay.png", "trueColor": f"{prefix}-truecolor.png"}
    (DOCS / "img").mkdir(exist_ok=True)
    for label, image in (("overlay", overlay), ("trueColor", true_color)):
        write_atomic(DOCS / image_paths[label], image)
    entry["images"] = image_paths


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="List selected indices and bboxes without network or file writes.")
    args = parser.parse_args()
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

    selection = load_selection()
    if args.dry_run:
        for record in selection:
            print(f"{record['key']}: {record['bbox']}")
        return 0

    manifest = DOCS / "gallery.json"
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
            try:
                render_entry(session, record, entry)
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
