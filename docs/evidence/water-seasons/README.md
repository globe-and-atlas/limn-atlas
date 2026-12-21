---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T10:30:30-06:00"
---

# Do the three water recommendations travel?

Only NDWI's lead on separation held on average. None of the three leaders met the [robustness rule](protocol.md) frozen locally in fc7f0a9 before acquisition. Keep these as starting points for local testing. The [guide](../../water.html) lets you switch between the separate three-image pilot and each calendar quarter.

| Goal | Pilot lead | NDWI | MNDWI | WRI | New leader | Quarters led | Site omissions still first |
|---|---|---:|---:|---:|---|---:|---:|
| Higher AUC | NDWI | 0.9964 | 0.9928 | 0.9892 | NDWI | 3/4 | 8/9 |
| More mapped water found | WRI | 96.07% | 96.50% | 95.05% | MNDWI | 1/4 | 8/9 |
| Less mapped land flagged | NDWI | 0.538% | 0.496% | 0.368% | WRI | 4/4 | 9/9 |

## Where the choices change

- Dropping Lake Nasser, Egypt puts MNDWI first on AUC. It also led in April–June. The paired 95% interval for NDWI minus MNDWI spans −0.0026 to +0.0128 AUC.
- MNDWI led on water found only in January–March. Dropping Puno Bay, Peru puts NDWI first. On February 10 at Puno, NDWI had 0.996 AUC yet passed only 3,166 of 37,044 mapped water pixels at its fixed cutoff. MNDWI passed 33,999. As a post hoc check, omitting just that image while keeping equal site weights gives NDWI 98.38% versus MNDWI 96.49%. The full comparison gives MNDWI a 0.43 percentage point lead over NDWI with a 95% interval of −4.38 to +6.43 points.
- WRI consistently minimized average false alarms across quarters. Its reduction relative to NDWI spans −0.031 to +0.506 percentage points. It missed the most water on average.

The [intervals](summary.json) resample nine whole sites in pairs across methods 20,000 times. They are descriptive. In a supplementary [same-pixel comparison](common.json), retaining only eligible pixels shared across four dates preserved the three leaders. This checks changing coverage. It cannot explain the Puno result.

## Scope

We acquired 40 windows in 2021. Lake Mead, Lake Geneva, Lake Nasser, Kisumu, Lake Paranoá, Puno Bay, Lake Biwa, Sydney Harbour and Lake Taupō qualified in four quarters each. Hyderabad had only 393 reference water pixels in each window, below the 500 minimum. No replacements. The 36 images span six continents. Each site has equal weight after averaging its dates. Calendar quarters represent different local seasons across hemispheres.

Contains modified Copernicus Sentinel data (2021) from [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a). We checked the 20 m grid against [JRC Global Surface Water](https://global-surface-water.appspot.com/) historical occurrence through 2020. We excluded intermediate occurrence and pixels within 40 m of a valid opposite-class pixel. We used the pilot's NDWI and MNDWI > 0 and WRI > 1. See [acquisitions](inventory.json) and [individual results](scores.csv). The labels cannot establish same-day extent, flooding, seasonal inundation or performance in another year. These selected locations do not represent a worldwide sample.

## Offline replay

From the repository root with Python 3.13 and requirements-replay.txt installed, use a fresh output directory.

```sh
python3 -B execution/water_transfer.py --out .tmp/disposable/seasonal-replay
python3 -B execution/water_common.py --out .tmp/disposable/seasonal-replay
```

Compare scores.csv, summary.json and common.json with this folder and data.js plus 108 PNGs with docs/water/seasons. The sealed samples in evidence/water-seasons reproduce scoring from aligned bands and masks. Acquisition and true-color rendering are separate. A second agent recomputed the scores and masks from the private grids. Neither check independently verified the historical labels.
