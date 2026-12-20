"""Build portable inputs from the original fire archive and public Sentinel-2 COG windows.

This one-time materializer needs Atlas-cross-site.zip. Offline scoring does not.
Usage: python3 execution/prepare_cross_site.py --cache .tmp/disposable/atlas-evidence-20261220/cross
"""
from __future__ import annotations

import argparse
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
import io
import json
from pathlib import Path
import re
from zipfile import ZipFile

import numpy as np
from pyproj import Transformer
import rasterio as rio
from rasterio.features import bounds

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "863af1a79233a6b61307ac000f76b447c4cdd8284baf7c69747ab3f826a8090f"
DOCS = ROOT / "docs/evidence"
COGS = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs"


def water_sample(row: dict, cache: Path) -> np.ndarray:
    """Return the six-station neighborhood's three raw bands, only at eligible pixels."""
    scene = row["scene"]
    if not re.fullmatch(r"S2[ABC]_[0-9]{2}[A-Z]{3}_[0-9]{8}_[01]_L2A", scene):
        raise ValueError(scene)
    dest = cache / (row["station"] + "-" + scene + ".npy")
    if not dest.is_file():
        tile, date = scene.split("_")[1:3]
        x, y = Transformer.from_crs(4326, 32600 + int(tile[:2]), always_xy=True).transform(
            float(row["lon"]), float(row["lat"]))
        left, top = round(x / 20) * 20 - 200, round(y / 20) * 20 + 200
        prefix = f"{COGS}/{tile[:2]}/{tile[2]}/{tile[3:]}/{date[:4]}/{int(date[4:6])}/{scene}"
        arrays = []
        with rio.Env(GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR", GDAL_HTTP_TIMEOUT="24",
                     GDAL_HTTP_MAX_RETRY="2", CPL_VSIL_CURL_USE_HEAD="NO"):
            for band in ("SCL", "B04", "B03", "B11"):
                with rio.open(f"{prefix}/{band}.tif") as src:
                    window = rio.windows.from_bounds(left, top - 400, left + 400, top, src.transform)
                    method = rio.enums.Resampling.nearest if band == "SCL" else rio.enums.Resampling.average
                    arrays.append(src.read(1, window=window, out_shape=(20, 20), resampling=method))
        j, h = np.indices((20, 20))
        dist = np.hypot(left + 10 + 20*h - x, top - 10 - 20*j - y)
        arr = np.stack(arrays[1:])[:, (dist <= 200) & (arrays[0] == 6)]
    else:
        arr = np.load(dest, allow_pickle=False)
    if arr.shape != (3, int(row["water_pixels"])) or row["offset_applied"] != "True":
        raise ValueError(f"{scene}: source mask or offset differs")
    red, green, swir = arr * 0.0001
    ratio = (red - green) / (red + green + .001)
    score = np.clip(6 * (ratio + .05), 0, 1) * (swir < red)
    restored = [np.median(x) for x in (red, green, swir, ratio, score)]
    target = [float(row[key]) for key in ("red", "green", "swir16", "ratio", "CD_UAI")]
    if not np.allclose(restored, target, rtol=0, atol=1e-12):
        raise ValueError(f"{scene}: satellite sample does not reproduce archived medians")
    if not dest.exists():
        np.save(dest, arr, allow_pickle=False)
    return arr


def water(z: ZipFile, cache: Path, out: Path) -> None:
    if z.read("neighborhood.csv") != (DOCS / "cduai-six-gauges.csv").read_bytes():
        raise ValueError("gauge controls differ from archived values")
    sites = {r["station"]: r for r in csv.DictReader(io.StringIO(z.read("radius.csv").decode()))}
    offsets = {(r["station"], r["scene"]): r["offset_applied"]
               for r in csv.DictReader(io.StringIO(z.read("attempts.csv").decode()))}
    records = [dict(sites[r["station"]], **r, offset_applied=offsets[r["station"], r["scene"]])
               for r in csv.DictReader(io.StringIO(z.read("neighborhood.csv").decode()))]
    cache.mkdir(parents=True, exist_ok=True)
    data = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        tasks = {pool.submit(water_sample, r, cache): r["station"] + "-" + r["scene"] for r in records}
        for result in as_completed(tasks):
            try:
                data[tasks[result]] = result.result()
            except Exception as exc:
                print(tasks[result], exc, flush=True)
            if len(data) and len(data) % 10 == 0:
                print("Verified", len(data), "gauge scenes", flush=True)
    if len(data) != 138:
        raise ValueError(f"Only {len(data)}/138 bands recovered, retry with the same cache")
    np.savez_compressed(out / "water.npz", **dict(sorted(data.items())))
    (out / "stations.json").write_text(json.dumps(
        {k: [float(v["lon"]), float(v["lat"])] for k, v in sites.items()}, indent=2) + "\n")


def fires(z: ZipFile, out: Path) -> None:
    """Freeze grid origin, original polygons and losslessly packed fire arrays."""
    if z.read("burn.csv") != (DOCS / "bhdfsi-six-fires.csv").read_bytes():
        raise ValueError("fire controls differ from archived values")
    controls = {r["fire"]: r for r in csv.DictReader(io.StringIO(z.read("burn.csv").decode()))}
    features = json.loads(z.read("fires"))["features"]
    for feature in features:
        name = feature["properties"]["FIRE_NAME"]
        scenes = {phase: controls[name][phase] for phase in ("pre", "post")}
        post = next(s for s in json.loads(z.read(name+"post.json"))["features"] if s["id"] == scenes["post"])
        crs = post["properties"]["proj:epsg"]
        w, s, e, n = bounds(feature["geometry"])
        x, y = Transformer.from_crs(4326, crs, always_xy=True).transform((w+e)/2, (s+n)/2)
        left, top = round(x/20)*20 - 5000, round(y/20)*20 + 5000
        if name == "ELECTRA":
            edge = post["assets"]["red"]["proj:transform"][2]
            left = min(edge + 99800, max(edge, left))
        feature["properties"] = dict(scenes, fire=name, epsg=crs, left=left, top=top)
        arrays = {}
        for path in z.namelist():
            if path.startswith(name) and path.endswith(".npy"):
                band = np.load(io.BytesIO(z.read(path)), allow_pickle=False)
                if not path.endswith("scl.npy"):
                    raw = np.rint(band * 10000).astype(np.int16)
                    if not np.array_equal(raw * .0001, band):
                        raise ValueError(f"Lossy packing {path}")
                    band = raw
                arrays[path[len(name):-4]] = band
        np.savez_compressed(out / f"{name}.npz", **arrays)
    (out / "fires.geojson").write_text(json.dumps(
        dict(type="FeatureCollection", features=features), separators=(",", ":")) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument("--source", type=Path, default=ROOT / "evidence/codex-2026-12-15/Atlas-cross-site.zip")
    parser.add_argument("--out", type=Path, default=ROOT / "evidence/replay/cross")
    args = parser.parse_args()
    if sha256(args.source.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("Wrong source archive")
    args.out.mkdir(parents=True, exist_ok=True)
    with ZipFile(args.source) as z:
        fires(z, args.out)
        water(z, args.cache, args.out)


if __name__ == "__main__":
    main()
