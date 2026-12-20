"""Offline component study on six CAL FIRE perimeters and seven USGS gauges.

Uses the original study's selected scenes, masks and sampling geometry. The
intermediate scores describe these observations only. The second fire date
is an extra comparator, not a component of the post-fire-only formula.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from rasterio.features import rasterize
from rasterio.transform import from_origin
from rasterio.warp import transform_geom
from scipy.ndimage import distance_transform_edt
from scipy.stats import rankdata, spearmanr

FIRES = ("CORRAL", "RABBIT", "POST", "FAIRVIEW", "ELECTRA", "OAK")
# Station name, match count, published correlations (ratio, CD-UAI).
GAUGES = {
    "07374000": ("Baton Rouge", 18, .922, .931),
    "07381600": ("Morgan City", 23, .949, .926),
    "07374525": ("Belle Chasse", 24, .879, .827),
    "11337190": ("San Joaquin River", 24, .584, .407),
    "06934500": ("Hermann", 24, .363, .359),
    "11455495": ("Sacramento River", 24, .698, .286),
    "02035000": ("James River", 24, .183, .192),
}


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _check(actual: float, expected: float, context: str, atol: float = 1e-12) -> None:
    if not np.isfinite(actual) or abs(actual - expected) > atol:
        raise ValueError(f"{context}: got {actual}, expected {expected}")


def _nd(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return (a - b) / (a + b + .001)


def _fire_stages(arrays: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Test both paths between the rectified burn ratio and their product."""
    r, b, n, u, v, n0, v0 = [arrays[k] * .0001 for k in (
        "postred", "postblue", "postnir", "postswir16", "postswir22", "prenir", "preswir22")]
    nbr = _nd(n, v)
    base = 12 * np.maximum(0, .15 - nbr)
    soil = np.maximum(0, _nd(u + r, n + b) + .1)
    vegetation = np.maximum(0, .35 - _nd(n, r))
    raw = base * soil * vegetation
    return {
        "baseline": -nbr,
        "NBR floor": base,
        "floor + soil": base * soil,
        "floor + vegetation": base * vegetation,
        "floor + soil + vegetation": raw,
        "full": np.minimum(1, raw),
        "dNBR": _nd(n0, v0) - nbr,
    }


def _auc(inside: np.ndarray, outside: np.ndarray) -> float:
    n, m = inside.size, outside.size
    if not n or not m:
        raise ValueError("Both fire classes are required")
    ranks = rankdata(np.concatenate((inside, outside)), method="average")
    return float((ranks[:n].sum() - n*(n+1)/2) / (n*m))


def _fires(inputs: Path, docs: Path) -> list[dict]:
    controls = _read(docs / "bhdfsi-six-fires.csv")
    published = {(r["fire"], int(r["width_m"])): r for r in controls}
    features = json.loads((inputs / "fires.geojson").read_text())["features"]
    outlines = {f["properties"]["fire"]: f for f in features}
    if len(features) != 6 or set(outlines) != set(FIRES) or len(controls) != 12 or len(published) != 12:
        raise ValueError("Expected six unique fires with two comparison widths each")
    rows = []
    for name in FIRES:
        f = outlines[name]
        p = f["properties"]
        with np.load(inputs / f"{name}.npz", allow_pickle=False) as z:
            arrays = dict(z)
        inside = rasterize(
            [transform_geom("EPSG:4326", p["epsg"], f["geometry"])], out_shape=(500, 500),
            transform=from_origin(p["left"], p["top"], 20, 20)
        ) > 0
        valid = np.isin(arrays["postscl"], [4, 5]) & np.isin(arrays["prescl"], [4, 5])
        distances = [distance_transform_edt(mask) * 20 for mask in (inside, ~inside)]
        stages = _fire_stages(arrays)
        for width in (250, 1000):
            ref = published[name, width]
            if any(ref[phase] != p[phase] for phase in ("pre", "post")):
                raise ValueError(f"{name}: scene mismatch")
            masks = [valid & (d > 0) & (d <= width) for d in distances]
            for label, prefix, mask in zip(("inside", "outside"), ("in", "out"), masks):
                _check(int(mask.sum()), int(ref[label + "_n"]), f"{name} {width} {label}")
                for cutoff in (.1, .3):
                    key = f"{prefix}_{int(cutoff*10):02d}"
                    _check(float((stages["full"][mask] >= cutoff).mean()), float(ref[key]), f"{name} {key}")
            for stage, surface in stages.items():
                column = {"baseline": "AUC_negative_NBR", "full": "AUC_BH", "dNBR": "AUC_dNBR"}.get(stage)
                if width == 1000 and not column:
                    continue
                value = _auc(*(surface[m] for m in masks))
                if column:
                    _check(value, float(ref[column]), f"{name} {width} m {stage}")
                if width == 250:
                    zero_pct = 100 * np.mean(surface[masks[0]] == 0)
                    rows.append(dict(record="BH-DFSI", site=name.title(), metric="AUC", stage=stage,
                                     value=value, target_zero_pct=f"{zero_pct:.4f}"))
    return rows


def _river_stages(red: np.ndarray, green: np.ndarray, swir: np.ndarray) -> dict[str, float]:
    """Apply each intervention to identical samples before taking the median.

    The gate-only stage works on the shifted and scaled contrast before
    clipping. Suppressed pixels retain a score of zero throughout.
    """
    contrast = _nd(red, green)
    raw = 6 * (contrast + .05)
    gate = swir < red
    floor = np.maximum(0, raw)
    stages = {
        "baseline": contrast,
        "floor": floor,
        "gate": raw * gate,
        "floor + gate": floor * gate,
        "floor + cap": np.minimum(1, floor),
        "full": np.minimum(1, floor) * gate,
    }
    return {k: float(np.median(v)) for k, v in stages.items()}


def _gauges(inputs: Path, docs: Path) -> list[dict]:
    records = _read(docs / "cduai-six-gauges.csv")
    city = _read(docs / "cduai-morgan-city.csv")
    if len(records) != 138 or len(city) != 23:
        raise ValueError("Expected 138 neighborhood dates and 23 center dates")
    if any(not 0 <= float(r["delta_seconds"]) <= 1800 for r in records) or any(
            not 0 <= float(r["minutes_apart"]) <= 30 for r in city):
        raise ValueError("Gauge sample outside the 30-minute window")
    combined = records + [dict(r, station="07381600", FNU=r["USGS_07381600_FNU"], ratio=r["raw_ratio"])
                          for r in city]
    rows = []
    with np.load(inputs / "water.npz", allow_pickle=False) as samples:
        for station, (name, n, ratio_ref, full_ref) in GAUGES.items():
            station_rows = [r for r in combined if r["station"] == station]
            if len(station_rows) != n or len({r["scene"].split("_")[2] for r in station_rows}) != n:
                raise ValueError(f"{name}: unmatched scenes")
            truth = [float(r["FNU"]) for r in station_rows]
            predictions = []
            for r in station_rows:
                key = station + "-" + r["scene"]
                expected = [float(r[k]) for k in ("red", "green", "swir16")]
                if station == "07381600":
                    # Original design: native 3 × 3 band medians before scoring.
                    bands = np.array(expected)[:, None]
                    tolerance = 5.01e-7  # CSV scores rounded to six places
                else:
                    # Original design: median of per-pixel scores, not score of median bands.
                    bands = samples[key] * .0001
                    if bands.shape != (3, int(r["water_pixels"])) or bands.shape[1] < 10:
                        raise ValueError(f"{key}: unexpected water sample")
                    for b, target in zip(bands, expected):
                        _check(float(np.median(b)), target, key)
                    tolerance = 1e-12
                scores = _river_stages(*bands)
                _check(scores["baseline"], float(r["ratio"]), key, tolerance)
                _check(scores["full"], float(r["CD_UAI"]), key, tolerance)
                predictions.append(scores)
            sampling = "3x3 native band medians" if station == "07381600" else "200 m water pixel scores"
            for stage in predictions[0]:
                series = [p[stage] for p in predictions]
                value = float(spearmanr(truth, series).statistic)
                if not np.isfinite(value):
                    raise ValueError(f"{name}: undefined correlation for {stage}")
                if stage in ("baseline", "full"):
                    _check(round(value, 3), ratio_ref if stage == "baseline" else full_ref, f"{name} {stage}")
                rows.append(dict(record="CD-UAI", site=f"{name} ({station})", metric="Spearman",
                                 stage=stage, value=value,
                                 notes=f"{sampling}. {series.count(0)} of {n} dates scored zero."))
    return rows


def run(root: Path) -> list[dict]:
    """Stop on mismatched controls, then return one row per site and stage."""
    inputs = root / "evidence/replay/cross"
    docs = root / "docs/evidence"
    return _fires(inputs, docs) + _gauges(inputs, docs)
