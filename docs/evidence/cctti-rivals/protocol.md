---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T13:17:34-06:00"
---

# Simplified CCTTI against SAVI and MSAVI2

Freeze at base 95dc330 before acquiring the new frames. This is a local prospective plan. Earlier CCTTI results are known. The following purposive locations are held out from the 39 prior locations. We reuse the 2020 and 2021 seasons to test geographic transfer. No outcome-driven choice of places, windows, formulas, masks or parameters. One qualifying observation per spring per location. No replacements.

| Key | Nearby place | Latitude | Longitude | Start MM-DD | End MM-DD |
|---|---|---:|---:|---|---|
| RIT | Ritzville WA | 47.12 | -118.50 | 03-15 | 04-30 |
| WAL | Walla Walla WA | 46.12 | -118.31 | 03-15 | 04-30 |
| LEW | Lewistown MT | 47.16 | -109.52 | 04-01 | 05-15 |
| CON | Conrad MT | 48.15 | -111.96 | 04-01 | 05-15 |
| GET | Gettysburg SD | 45.06 | -99.83 | 04-01 | 05-15 |
| ALL | Alliance NE | 42.02 | -102.91 | 04-01 | 05-15 |
| LIM | Limon CO | 39.23 | -103.54 | 03-15 | 04-30 |
| COL | Colby KS | 39.35 | -101.14 | 03-15 | 04-30 |
| GRE | Great Bend KS | 38.29 | -98.70 | 03-15 | 04-30 |
| DOD | Dodge City KS | 37.82 | -99.92 | 03-15 | 04-30 |
| WEA | Weatherford OK | 35.58 | -98.64 | 03-01 | 04-15 |
| HRE | Hereford TX | 34.84 | -102.46 | 03-01 | 04-15 |
| WAC | Waco TX | 31.47 | -97.02 | 03-01 | 04-15 |
| STU | Stuttgart AR | 34.47 | -91.64 | 03-01 | 04-15 |
| CAP | Cape Girardeau MO | 37.16 | -89.54 | 03-01 | 04-15 |
| OWB | Owensboro KY | 37.77 | -87.24 | 03-01 | 04-15 |
| EFF | Effingham IL | 39.18 | -88.45 | 03-15 | 04-30 |
| FRA | Frankfort IN | 40.31 | -86.58 | 03-15 | 04-30 |
| FRE | Fremont OH | 41.34 | -83.00 | 03-15 | 04-30 |
| WIL | Wilmington OH | 39.44 | -83.77 | 03-15 | 04-30 |
| ADR | Adrian MI | 41.92 | -84.10 | 04-01 | 05-15 |
| LAN | Lansing MI | 42.92 | -84.65 | 04-01 | 05-15 |
| CAM | Cambridge MD | 38.56 | -75.99 | 03-15 | 04-30 |
| TAR | Tarboro NC | 35.92 | -77.62 | 03-01 | 04-15 |

## Acquisition and scoring

Apply the [previous study](../cctti-conditions/protocol.md) frame, pass, valid pixel, crop and buffer rules. For clarity, use 20 km frames snapped out to 20 m UTM pixels, Earth Search Sentinel-2 L2A, lowest tile cloud then earliest time. Combine same-pass tiles. Require 99% coverage and 80% SCL 4, 5 or 6. Retain those classes with positive blue, green, red, red edge 1, NIR and SWIR1. Use same-year USDA CDL via Planetary Computer, mosaic on the native grid before nearest-neighbor reprojection. Winter cereal codes 24, 26, 225, 236, 238, 27 versus 1, 4, 5, 23, 61. Keep interiors with a 60 m disk of the same code. Require 500 pixels in each class. Report excluded frames, retry service errors, never score a missing input as zero.

Use reflectances, float32 as in the original study, B=B02, R=B04, N=B08 and S=B11. No display threshold, gain or clipping. Compute all scores on identical pixels. Tied ranks get half credit.

- Atlas NDVI = (N − R)/(N + R + 0.001).
- BSI = ((S + R) − (N + B))/((S + R) + (N + B) + 0.001).
- Simplified CCTTI = Atlas NDVI × (1 − max(0, BSI)). Reproduce both scores from the three original controls before scoring.
- SAVI = 1.5 × (N − R)/(N + R + 0.5).
- MSAVI2 = (2N + 1 − sqrt((2N + 1)² − 8(N − R)))/2.

[USGS SAVI](https://www.usgs.gov/landsat-missions/landsat-soil-adjusted-vegetation-index) and [MSAVI2, equation 4](https://edcintl.cr.usgs.gov/downloads/sciweb1/shared/co/nli_pecora/pecora_21/manuscript_proceedings/From_Pixel_to_Yield_Forecasting_Potato_Productivity_in_Lebanon_and_Idaho.pdf#page=3) define the rivals. Use the square-root definition throughout.

## Decision rules

Primary effects are paired AUC differences, simplified CCTTI minus SAVI and minus MSAVI2. Give each eligible location equal weight within year, then average the two years equally. Require at least 12 eligible sites per year. Resample sorted eligible location IDs 20,000 times with replacement, NumPy default_rng(20261220), carrying their available years together. Report two-sided 97.5% percentile intervals for the two primary contrasts (Bonferroni, 1.25th and 98.75th percentiles), annual means, positive counts, leave-one-location-out range and practical counts. A clear advantage over either rival requires a positive interval lower bound and positive mean differences in both years for that rival. Require both comparisons to pass for a claim against both. A consistently negative upper bound and both negative yearly means favor the rival. Otherwise the direction is unresolved. Do not interpret a failure to detect a difference as proof of equivalence.

For a practical win require a difference greater than 0.01 AUC. Below −0.01 is a loss. Anything between, including endpoints, is a practical tie. A practical advantage requires wins in at least two thirds of eligible cases per year per rival. Reverse for practical disadvantage. Also report the Atlas NDVI control (95% interval, descriptive only). As sensitivity checks repeat the contrasts without scenes where more than 5% of valid SCL 4/5 land sampled at rows and columns 2,7,12,… exceeds 0.20 blue reflectance, and repeat on the original memberships with no denominator stabilizers in either Atlas ratio. No switching formulas by condition. No post hoc retuning.

This tests ranking of annual land-use classes. It cannot validate cover-crop management, termination dates or scientific priority. No geographic population inference.
