#!/usr/bin/env python3
"""Render each scored or demonstrated gallery record beside its simplest rival.

Rules: docs/evidence/rivals-rules.md. Inputs: docs/gallery.json, its published images, and
public Sentinel-2 L2A COGs from Earth Search (no account, no Sentinel Hub units).
Writes docs/rivals.json and docs/img/rivals/. Notes live in docs/evidence/rivals-notes.json.

Needs numpy, Pillow, pyproj, pystac-client, rasterio.
Usage: python3 execution/render_rival_comparisons.py [--only bhdfsi cduai | --scores-only]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import re
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
SIZE = 512
LIT = 0.3
LIT_LOW = 0.15  # second look at fainter light; never sets the verdict
EPS = 0.001
MIN_AGREEMENT = 0.93
STAC = "https://earth-search.aws.element84.com/v1"
ASSETS = {"B02": "blue", "B03": "green", "B04": "red", "B05": "rededge1", "B08": "nir", "B11": "swir16",
          "B12": "swir22", "SCL": "scl"}


def nd(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return (a - b) / (a + b + EPS)


def bsi(b: dict) -> np.ndarray:
    return nd(b["B11"] + b["B04"], b["B08"] + b["B02"])


def pos(x: np.ndarray) -> np.ndarray:
    return np.maximum(0, x)


# Displayed value (0-1) of each evalscript in src/atlas-indices.js. MEPSI and TFIDI were withdrawn on 2026-12-17;
# their formulas stay here for execution/score_reference_maps.py, but they have no rival card.
OURS = {
    "bhdfsi": lambda b: 12 * pos(0.15 - nd(b["B08"], b["B12"])) * pos(bsi(b) + 0.1) * pos(0.35 - nd(b["B08"], b["B04"])),
    "cduai": lambda b: 6 * pos(nd(b["B04"], b["B03"]) + 0.05) * (b["B11"] < b["B04"]),
    "csrc": lambda b: 3 * pos(nd(b["B05"], b["B04"]) + 3 * pos(b["B08"] - 0.15))
    * (1 - np.minimum(1, pos(5 * nd(b["B04"], b["B03"])))) * (b["B03"] > b["B11"]),
    "hsai": lambda b: 6 * pos(0.3 - nd(b["B08"], b["B04"])) * pos(bsi(b) + 0.05),
    "mepsi": lambda b: 3 * pos(nd(b["B03"], b["B08"])) * ((nd(b["B03"], b["B08"]) > 0.1) & (nd(b["B08"], b["B04"]) < 0.15)
                                                       & (nd(b["B05"], b["B04"]) < 0.05)),
    "pcei": lambda b: 6 * pos(0.5 - nd(b["B08"], b["B04"])) * pos(-nd(b["B03"], b["B08"])) * (b["B12"] > 0.08),
    "cctti": lambda b: 4 * pos(nd(b["B08"], b["B04"]) - 0.25) * (1 - pos(bsi(b))),
    "tfidi": lambda b: 2 * pos(nd(b["B03"], b["B08"]) + 0.15) * ((nd(b["B03"], b["B08"]) > -0.1)
                                                                & (nd(b["B03"], b["B08"]) < 0.4) & (b["B11"] < 0.1)),
    "pcadi": lambda b: (1 - 8 * (b["B02"] + b["B03"] + b["B04"]) / 3)
    * ((np.maximum(np.maximum(b["B02"], b["B03"]), b["B04"]) < 0.15) & (nd(b["B08"], b["B04"]) < 0.05)),
    "ecaci": lambda b: 3 * pos(0.4 - nd(b["B08"], b["B04"])) * pos(b["B11"] / (b["B08"] + EPS) - 0.8),
}
NDVI = ("NDVI", "(B08 − B04) / (B08 + B04)", lambda b: nd(b["B08"], b["B04"]))
NDWI = ("NDWI", "(B03 − B08) / (B03 + B08)", lambda b: nd(b["B03"], b["B08"]))
RIVALS = {
    "bhdfsi": [("Burn ratio (NBR), low", "(B08 − B12) / (B08 + B12)", lambda b: -nd(b["B08"], b["B12"])),
               ("NBR, water removed", "NBR where the scene class is not water",
                lambda b: np.where(b["SCL"] == 6, -np.inf, -nd(b["B08"], b["B12"])))],
    "cduai": [("Red-green ratio", "(B04 − B03) / (B04 + B03)", lambda b: nd(b["B04"], b["B03"])),
              ("Red-green ratio, water only", "the same, where the scene class is water",
               lambda b: np.where(b["SCL"] == 6, nd(b["B04"], b["B03"]), -np.inf))],
    "csrc": [("NDCI", "(B05 − B04) / (B05 + B04)", lambda b: nd(b["B05"], b["B04"])),
             ("NDCI, water only", "the same, where the scene class is water",
              lambda b: np.where(b["SCL"] == 6, nd(b["B05"], b["B04"]), -np.inf))],
    "hsai": [("Bare soil index (BSI)", "((B11 + B04) − (B08 + B02)) / ((B11 + B04) + (B08 + B02))", bsi)],
    "pcei": [("NDVI, low", NDVI[1], lambda b: -NDVI[2](b))],
    "cctti": [NDVI],
    "pcadi": [("Visible brightness, low", "mean of B02, B03, B04", lambda b: -(b["B02"] + b["B03"] + b["B04"]))],
    "ecaci": [("Built-up index (NDBI)", "(B11 − B08) / (B11 + B08)", lambda b: nd(b["B11"], b["B08"]))],
}


def take_ranks(ours: np.ndarray, rival: np.ndarray) -> np.ndarray:
    """Give the rival's pixels our displayed values, in the rival's own order."""
    out = np.empty_like(ours)
    out[np.argsort(rival, kind="stable")] = np.sort(ours)
    return out


def match(ours: np.ndarray, rival: np.ndarray, lit: float = LIT) -> dict:
    """Overlap of the two equal-sized lit areas, raw and corrected for chance."""
    a, b = ours >= lit, rival >= lit
    share = float(a.mean())
    if not 0 < share < 1:
        raise ValueError("nothing to compare: the overlay is all lit or all dark")
    overlap = float((a & b).sum() / a.sum())
    return {"litPct": round(share * 100, 1), "overlapPct": round(overlap * 100, 1),
            "matchPct": round((overlap - share) / (1 - share) * 100)}


def verdict(percent: int) -> str:
    return "same" if percent >= 90 else "mostly" if percent >= 70 else "different"


def colorize(value: np.ndarray, stops: list[list[float]]) -> np.ndarray:
    at = [s[0] for s in stops]
    return np.stack([np.interp(value, at, [s[c] for s in stops]) for c in (1, 2, 3)], -1)


def same_place(recomputed: np.ndarray, published: np.ndarray, keep: np.ndarray) -> float:
    """Correlation of the two overlays in 4 x 4 pixel blocks.

    Blocks absorb the different pixel sampling of the two archives. They do not hide a
    misplaced frame: shifting any of the ten overlays by 6 pixels drops this to 0.901 or less.
    """
    blocks = []
    for values in (recomputed, published):
        image = np.zeros((SIZE, SIZE, 3))
        image[keep] = values
        blocks.append(image.reshape(SIZE // 4, 4, SIZE // 4, 4, 3).mean((1, 3)).ravel())
    return float(np.corrcoef(*blocks)[0, 1])


def live_stops(key: str) -> list[list[float]]:
    code = ("import {ATLAS_INDICES as a} from './src/atlas-indices.js';"
            f"process.stdout.write(a.find(x=>x.key==='{key}').evalscript)")
    script = subprocess.run(["node", "--input-type=module", "-e", code], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    return json.loads(re.search(r"var s=(\[\[.*?\]\]);", script).group(1))


def read_bands(record: dict, bands: set[str]) -> tuple[dict, list[str]]:
    """Reflectance on the gallery frame, mosaicked from the tiles of the same satellite pass."""
    import rasterio
    from pyproj import Transformer
    from pystac_client import Client
    from rasterio.enums import Resampling
    from rasterio.vrt import WarpedVRT
    from rasterio.transform import from_bounds

    os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
    os.environ.setdefault("AWS_NO_SIGN_REQUEST", "YES")
    west, south, east, north = record["bbox"]
    to = Transformer.from_crs("EPSG:4326", "EPSG:3857", always_xy=True)
    frame = (*to.transform(west, south), *to.transform(east, north))
    # A fixed grid, so a tile that covers part of the frame is never stretched over all of it.
    grid = from_bounds(*frame, SIZE, SIZE)
    when = datetime.fromisoformat(record["acquisitionTimestamp"].replace("Z", "+00:00"))
    span = [(when + timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M:%SZ") for m in (-5, 5)]
    tile = re.search(r"_T(\w{5})_", record["sceneId"]).group(1)
    items = Client.open(STAC).search(collections=["sentinel-2-l2a"], bbox=record["bbox"], datetime="/".join(span)).items()
    # The named tile first; where the archive holds several versions, the latest processing first.
    items = sorted(items, key=lambda i: i.properties.get("created", ""), reverse=True)
    items = sorted(items, key=lambda i: tile not in i.id)
    out = {b: np.zeros((SIZE, SIZE), "float32") for b in bands | {"SCL"}}
    used = []
    for item in items:
        need = out["SCL"] == 0
        if not need.any():
            break
        got = {}
        try:
            for band in out:
                with rasterio.open(item.assets[ASSETS[band]].href) as src, WarpedVRT(
                        src, crs="EPSG:3857", transform=grid, width=SIZE, height=SIZE, nodata=0,
                        resampling=Resampling.nearest if band == "SCL" else Resampling.bilinear) as vrt:
                    got[band] = vrt.read(1).astype("float32")
        except (rasterio.errors.RasterioIOError, KeyError) as exc:
            print(f"  skipped {item.id}: {type(exc).__name__}", flush=True)
            continue
        fill = need & np.all([got[b] > 0 for b in got], axis=0)
        if not fill.any():
            continue
        offset = 0.0
        if float(item.properties.get("s2:processing_baseline") or 0) >= 4 and not item.properties.get("earthsearch:boa_offset_applied"):
            with rasterio.open(item.assets["blue"].href) as src:
                sample = src.read(1, out_shape=(src.height // 32, src.width // 32))
            # The archive flag is sometimes wrong. Land below 1000 means the offset is already removed.
            offset = 0.0 if (sample[sample > 0] < 1000).mean() > 0.001 else 1000.0
        for band in out:
            out[band][fill] = got[band][fill] if band == "SCL" else (got[band][fill] - offset) / 10000
        used.append(item.id)
    return out, used


def _evidence_csv(name: str) -> list[dict[str, str]]:
    with (DOCS / "evidence" / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _reference_scores() -> dict:
    """Keep the CSV verdicts. Rounded display values cannot resolve a 0.01 margin."""
    by_record: dict[str, list[dict]] = {}
    for row in _evidence_csv("reference-maps.csv"):
        key = row["record"].lower()
        skipped = row["result"] == "too few pixels"
        by_record.setdefault(key, []).append({
            "place": row["site"], "result": row["result"],
            "ours": None if skipped else float(row["auc_ours"]),
            "rival": None if skipped else float(row["auc_rival"]),
            "targetPixels": int(row["target_px"]),
        })
    notes = {
        "hsai": "WorldCover 2021 groups built and bare ground together. Houston imagery dates from 2023. "
                "In a check added after scoring, low NDVI outscored HSAI at all three sites. The original comparison used BSI.",
        "cctti": "The 2022 Cropland Data Layer compares winter cereals with fields expected to be bare. "
                 "It cannot confirm cover crops or termination dates.",
        "pcadi": "The OpenStreetMap pavement test includes bright concrete. PCADI scored near chance "
                 "even where it beat low brightness. The narrower test below keeps only tagged asphalt.",
    }
    result = {key: {"unit": "Site", "metric": "AUC", "rows": by_record[key], "note": note}
              for key, note in notes.items()}
    result["pcadi"]["asphalt"] = by_record["pcadi-asphalt"]
    return result


def scores() -> dict:
    """Outside measurements, from the published evidence tables."""
    fires = [{"place": r["fire"].title(), "ours": round(float(r["AUC_BH"]), 3), "rival": round(float(r["AUC_negative_NBR"]), 3)}
             for r in _evidence_csv("bhdfsi-six-fires.csv") if r["width_m"] == "250"]

    def spearman(rows: list[dict], truth: str, score: str) -> float:
        def ranks(values: list[float]) -> np.ndarray:
            v = np.array(values)
            return np.array([((v < x).sum() + (v <= x).sum() + 1) / 2 for x in v])
        return float(np.corrcoef(ranks([float(r[truth]) for r in rows]), ranks([float(r[score]) for r in rows]))[0, 1])

    names = {"07374000": "Baton Rouge, LA", "07374525": "Belle Chasse, LA", "11337190": "San Joaquin River, CA",
             "06934500": "Hermann, MO", "11455495": "Sacramento River, CA", "02035000": "James River, VA"}
    six = _evidence_csv("cduai-six-gauges.csv")
    gauges = [{"place": name, "ours": round(spearman(rows, "FNU", "CD_UAI"), 3), "rival": round(spearman(rows, "FNU", "ratio"), 3)}
              for station, name in names.items() for rows in [[r for r in six if r["station"] == station]]]
    city = _evidence_csv("cduai-morgan-city.csv")
    gauges.append({"place": "Morgan City, LA", "ours": round(spearman(city, "USGS_07381600_FNU", "CD_UAI"), 3),
                   "rival": round(spearman(city, "USGS_07381600_FNU", "raw_ratio"), 3)})
    order = lambda rows: sorted(rows, key=lambda r: -r["ours"])
    return {"bhdfsi": {"unit": "Fire", "metric": "AUC", "rows": order(fires),
                       "note": "The test compares pixels just inside and outside the mapped fire perimeter within 250 m. It uses low NBR. The pictures show another fire."},
            "cduai": {"unit": "River gauge", "metric": "Spearman rank correlation", "rows": order(gauges),
                      "note": "Correlation with gauge turbidity. The test uses the plain ratio. Morgan City used a 3 × 3 sample. The six other gauges used water pixels within 200 m."},
            **_reference_scores()}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--only", nargs="+", choices=RIVALS, default=list(RIVALS))
    mode.add_argument("--scores-only", action="store_true", help="Refresh the existing cards from the evidence tables offline.")
    parser.add_argument("--cache", type=Path, help="folder for downloaded bands, to make reruns quick")
    args = parser.parse_args()
    gallery = {r["key"]: r for r in json.loads((DOCS / "gallery.json").read_text())}
    target = DOCS / "rivals.json"
    previous = {r["key"]: r for r in json.loads(target.read_text())} if target.exists() else {}
    if args.scores_only and previous.keys() != RIVALS.keys():
        parser.error("--scores-only requires a complete matching set of rendered rivals in docs/rivals.json")
    notes_file = DOCS / "evidence/rivals-notes.json"
    notes = json.loads(notes_file.read_text()) if notes_file.exists() else {}
    measured = scores()
    folder = DOCS / "img/rivals"
    folder.mkdir(parents=True, exist_ok=True)
    for key in ([] if args.scores_only else args.only):
        record = gallery[key]
        saved = args.cache / f"{key}.npz" if args.cache else None
        if saved and saved.exists():
            with np.load(saved) as data:
                bands, used = {b: data[b] for b in ASSETS}, [str(i) for i in data["used"]]
        else:
            bands, used = read_bands(record, set(ASSETS))
            if saved:
                saved.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(saved, used=used, **bands)
        published = np.array(Image.open(DOCS / record["images"]["overlay"]).convert("RGBA"))
        keep = (published[..., 3] > 0) & (bands["SCL"] > 0)
        picked = {b: v[keep] for b, v in bands.items()}
        stops = live_stops(key)
        ours = np.clip(OURS[key](picked).astype("float64"), 0, 1)
        agreement = same_place(colorize(ours, stops), published[keep][:, :3], keep)
        if agreement < MIN_AGREEMENT:
            raise RuntimeError(f"{key}: recomputed overlay does not match the published one ({agreement:.2f})")

        def save(name: str, value: np.ndarray) -> str:
            image = np.zeros((SIZE, SIZE, 4), "uint8")
            image[keep] = np.column_stack([colorize(value, stops).round(), np.full(len(value), 255)])
            path = folder / f"{key}-{name}.png"
            Image.fromarray(image).save(path, optimize=True)
            return str(path.relative_to(DOCS))

        rivals = []
        for n, (label, formula, function) in enumerate(RIVALS[key], 1):
            shown = take_ranks(ours, function(picked).astype("float64"))
            result = match(ours, shown)
            rivals.append({"label": label, "formula": formula, "image": save(f"rival{n}", shown), **result, "verdict": verdict(result["matchPct"]),
                           "matchLowPct": match(ours, shown, LIT_LOW)["matchPct"]})
        previous[key] = {
            "key": key, "acronym": record["acronym"], "name": record["name"], "evidenceLevel": record["evidenceLevel"],
            "implementedFormula": record["implementedFormula"], "acquisitionTimestamp": record["acquisitionTimestamp"],
            "scenes": used, "usedPixelPct": round(float(keep.mean()) * 100, 1), "publishedCorrelation": round(agreement, 3),
            "trueColor": record["images"]["trueColor"], "ours": save("ours", ours), "rivals": rivals,
        }
        print(key, used, f"pixels {keep.mean():.2f} vs published {agreement:.3f}", [(r["label"], r["litPct"], r["matchPct"], r["matchLowPct"]) for r in rivals], flush=True)
    result = []
    for key in RIVALS:
        if key in previous:
            entry = previous[key]
            entry.pop("scores", None), entry.pop("note", None)
            if key in measured:
                entry["scores"] = measured[key]
            if key in notes:
                entry["note"] = notes[key]
            result.append(entry)
    target.write_text(json.dumps(result, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
