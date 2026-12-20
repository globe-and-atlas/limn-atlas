---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T12:03:00-06:00"
---

# Does the CCTTI soil adjustment transfer?

Local prospective protocol at base 9ce43d1. The original results are known. This is not an independent preregistration. No new study scenes, classes or scores inspected before choosing the sites. The candidate is the exact “soil adjustment alone” branch in execution/replay_atlas.py. No parameter search.

NDVI = (B08 − B04) / (B08 + B04 + 0.001). BSI = ((B11 + B04) − (B08 + B02)) / ((B11 + B04) + (B08 + B02) + 0.001). Compare NDVI × (1 − max(0, BSI)) to NDVI on identical pixels. No 0.25 floor, zero rectification of NDVI, gain or final clipping. Use float32 as in the original renderer. Check the three original sites solely as implementation controls. Their mean improvement was about 0.00239 AUC.

Primary: spring 2022, spatial transfer with year held fixed. Secondary: spring 2023 at those same frames, reported separately, never additional independent sites. One qualified scene per site-year. These 12 purposively selected US agricultural regions use new locations outside the three development states. Fix the following centers and windows for both years, with no replacements. Coordinates identify the frame, not a county boundary.

| Region | Latitude | Longitude | Start MM-DD | End MM-DD |
|---|---:|---:|---|---|
| Enid OK | 36.35 | -97.75 | 03-01 | 04-15 |
| Texas Panhandle TX | 35.05 | -101.95 | 03-01 | 04-15 |
| Hopkinsville KY | 36.82 | -87.45 | 03-01 | 04-15 |
| Missouri Bootheel MO | 36.68 | -89.55 | 03-01 | 04-15 |
| Eastern Colorado CO | 39.30 | -102.48 | 03-15 | 04-30 |
| South central Nebraska NE | 40.22 | -98.15 | 03-15 | 04-30 |
| Eastern Shore MD | 39.23 | -76.02 | 03-15 | 04-30 |
| Northwest Ohio OH | 41.34 | -83.55 | 03-15 | 04-30 |
| Thumb MI | 43.78 | -83.04 | 04-01 | 05-15 |
| Central South Dakota SD | 44.12 | -100.02 | 04-01 | 05-15 |
| North central Montana MT | 48.12 | -110.05 | 04-01 | 05-15 |
| Pendleton OR | 45.60 | -118.85 | 03-15 | 04-30 |

Use the existing score_reference_maps.py frame_for, pick_scene and crop_classes rules. Earth Search Sentinel-2 L2A, roughly 20 km square on 20 m UTM grid, lowest cloud first then earliest time, combine same-pass tiles. Require 99% coverage and 80% frame SCL 4/5/6. Retain those classes and positive values in the six original optical bands. Use same-year USDA Cropland Data Layer, nearest-neighbor sampling. Winter cereal codes 24,26,225,236,238,27 versus 1,4,5,23,61. Require interiors at least 60 m from a different crop code. Skip if fewer than 500 pixels in either class. Preserve exclusions, failed retrievals and reasons. Retry service failures without changing targets. Do not replace a scene based on its score.

Use paired AUC with half credit for ties. Primary statistic is mean site difference (candidate minus NDVI), equal site weight. Report raw signs, median, leave-one-site-out range, and exploratory percentile interval from 20,000 resamples of paired sites with replacement, NumPy default_rng(20261220) reset per year. No pixel bootstrap. A positive mean repeats the direction. Require the 95% interval entirely above zero for a clear directional advantage. Apply the Atlas practical rule separately: >0.01 wins, <−0.01 loses, otherwise ties. A practical gain requires wins at two thirds or more of eligible sites. Require at least six eligible sites per year for a verdict. No population-wide inference. The CDL is an annual crop proxy, not direct observations of greenness, management or termination.
