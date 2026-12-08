#!/usr/bin/env python3
"""
Fetch paired True Color / overlay WMS images for Limn Atlas visual alignment QC.

For every M3 (canRender=true) index, this pulls a True Color image and the
index's own overlay image at the same bbox/date/zoom (the bookmark), saves
both under .tmp/visual_qc/, and writes a manifest. It does not judge whether
the overlay visually corresponds to a real feature — that judgment is made
by reading the saved image pairs (see knowledge/DECISIONS.md #1). This
uses the same operator-configured WMS endpoint as qc_atlas_bookmarks.py.
"""

from __future__ import annotations

import argparse
import io
import json
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import requests
from PIL import Image

from qc_atlas_bookmarks import WMS_SETUP_MESSAGE, build_wms_url, configured_wms_url, load_indices

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / ".tmp" / "visual_qc"
MANIFEST_OUT = ROOT / ".tmp" / "atlas_visual_alignment_manifest.json"

# Mirrored from src/atlas-app.js CONTEXT_TRUE_COLOR_EVALSCRIPT — keep in sync
# if the app's True Color rendering changes.
TRUE_COLOR_EVALSCRIPT = """//VERSION=3
function setup() {
  return { input: ['B04', 'B03', 'B02', 'dataMask'], output: { bands: 4 } };
}
function evaluatePixel(sample) {
  if (sample.dataMask === 0) return [0,0,0,0];
  return [sample.B04*2.5, sample.B03*2.5, sample.B02*2.5, 1];
}"""


@dataclass
class PairResult:
    key: str
    acronym: str
    name: str
    domain: str
    label: str
    date: str
    lat: float
    lng: float
    zoom: int
    overlay_path: str
    true_color_path: str
    status: str
    reason: str = ""


def fetch_image(session: requests.Session, url: str, params: dict[str, str], timeout: int) -> bytes:
    response = session.get(url, params=params, timeout=timeout)
    response.raise_for_status()
    content_type = response.headers.get("content-type", "")
    if "image" not in content_type.lower():
        raise ValueError(f"Expected image response, got {content_type}: {response.text[:200]}")
    return response.content


def looks_like_true_color_error(data: bytes) -> bool:
    """Catch the public WMS's transparent PNG with pure-red diagnostic text.

    Sentinel Hub can return HTTP 200 image/png for a processing-limit error.
    This signature is restricted to the True Color side: legitimate index
    overlays may intentionally contain red pixels.
    """
    pixels = Image.open(io.BytesIO(data)).convert("RGBA").tobytes()
    total = len(pixels) // 4
    if not total:
        return False
    transparent = sum(pixels[offset + 3] == 0 for offset in range(0, len(pixels), 4))
    red_text = sum(
        pixels[offset:offset + 4] == b"\xff\x00\x00\xff"
        for offset in range(0, len(pixels), 4)
    )
    return transparent / total > 0.5 and red_text / total > 0.005


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Fetch paired True Color / overlay WMS images for visual alignment QC.")
    parser.add_argument("--size", type=int, default=768, help="WMS tile width/height in pixels.")
    parser.add_argument("--window-days", type=int, default=15, help="Days before bookmark date included in WMS time range.")
    parser.add_argument("--maxcc", type=int, default=30, help="Sentinel Hub max cloud cover percentage.")
    parser.add_argument("--wms-url", default="", help="Sentinel Hub OGC WMS endpoint. Defaults to SH_WMS_URL in .env.")
    parser.add_argument("--timeout", type=int, default=30, help="HTTP timeout per WMS request in seconds.")
    parser.add_argument("--keys", nargs="*", default=[], metavar="KEY", help="Only fetch these index keys.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.wms_url = configured_wms_url(args.wms_url)
    if not args.wms_url:
        print(WMS_SETUP_MESSAGE, file=sys.stderr)
        return 2
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    indices = [idx for idx in load_indices() if idx["canRender"]]
    if args.keys:
        wanted = {key.lower() for key in args.keys}
        known = {idx["key"].lower() for idx in indices}
        unknown = wanted - known
        if unknown:
            print(f"Unknown or non-renderable index keys: {sorted(unknown)}", file=sys.stderr)
            return 2
        indices = [idx for idx in indices if idx["key"].lower() in wanted]

    session = requests.Session()
    session.headers.update({"User-Agent": "Limn-Atlas-VisualQC/1.0"})

    results: list[PairResult] = []
    for idx in indices:
        bm = idx["bookmark"]
        overlay_path = OUT_DIR / f"{idx['key']}_overlay.png"
        true_color_path = OUT_DIR / f"{idx['key']}_truecolor.png"
        status, reason = "ok", ""
        try:
            overlay_url, overlay_params = build_wms_url(idx, args.size, args.size, args.window_days, args.maxcc, args.wms_url)
            overlay_path.write_bytes(fetch_image(session, overlay_url, overlay_params, args.timeout))

            # True Color is always a Sentinel-2 product: force the default S2
            # layer even when the index's own overlay routes to a
            # different sensor's WMS layer (e.g. TROPOMI's S5P-AER), which
            # would otherwise 400 on Sentinel-2 band names.
            true_color_index = dict(idx, evalscript=TRUE_COLOR_EVALSCRIPT, wmsLayer=None)
            tc_url, tc_params = build_wms_url(true_color_index, args.size, args.size, args.window_days, args.maxcc, args.wms_url)
            true_color_bytes = fetch_image(session, tc_url, tc_params, args.timeout)
            true_color_path.write_bytes(true_color_bytes)
            if looks_like_true_color_error(true_color_bytes):
                raise ValueError("True Color WMS returned an in-image diagnostic PNG; inspect the saved image")
        except Exception as error:  # noqa: BLE001 - report exact fetch failure per record
            status, reason = "error", str(error)

        results.append(
            PairResult(
                key=idx["key"],
                acronym=idx["acronym"],
                name=idx["name"],
                domain=idx["domain"],
                label=bm["label"],
                date=bm["date"],
                lat=float(bm["lat"]),
                lng=float(bm["lng"]),
                zoom=int(bm["zoom"]),
                overlay_path=str(overlay_path.relative_to(ROOT)),
                true_color_path=str(true_color_path.relative_to(ROOT)),
                status=status,
                reason=reason,
            )
        )
        print(f"{idx['acronym']:<10} {status} {reason}")
        time.sleep(0.15)

    MANIFEST_OUT.write_text(
        json.dumps({"count": len(results), "results": [asdict(result) for result in results]}, indent=2),
        encoding="utf-8",
    )
    ok_count = sum(1 for result in results if result.status == "ok")
    print(f"\nWrote {MANIFEST_OUT}")
    print(f"{ok_count}/{len(results)} pairs fetched successfully")
    return 0 if ok_count == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
