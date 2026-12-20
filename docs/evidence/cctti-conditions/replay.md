---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T12:30:38-06:00"
---

# Reproduce the CCTTI conditions study

From the root of this checkout with Python 3.13, install [the pinned replay dependencies](../../../requirements-replay.txt) if needed. Neither scoring nor testing contacts the source services.

```sh
python3 -m venv .venv
.venv/bin/python3 -m pip install -r requirements-replay.txt
.venv/bin/python3 execution/cctti_conditions.py score --out .tmp/disposable/cctti-condition-replay
.venv/bin/python3 -m unittest discover -s tests -p 'test_cctti_c*.py'
```

The run regenerates scores.csv, summary.json and conditions.svg. Compare with the copies here. The three original sites serve only as implementation controls. The next 23 images set the cutoff. Neither sample enters a test mean. Only the 48 predicted scenes in [the frozen inventory](predictions.json) can contribute test scores.

## What is saved

- [Land samples](../../../evidence/cctti-conditions/land/) retain the regularly spaced 200 × 200 points from each image, including omitted pixels. Reapply the optical validity check and scene classification mask to recreate the 23 development fractions, their median and the 48 test decisions. The 2020 and 2021 files contain test inputs. The 2022 and 2023 files come from the earlier study.
- [Field samples](../../../evidence/cctti-conditions/fields/) retain the projected annual crop grid, image validity, both class masks, and the four bands on their union in row-major order. The replay recreates the 60 m interiors, checks membership hashes and uses the same pixels for both formulas. Optical values in both collections are losslessly packed integers. Divide by 10,000 in float32. All annual labels stay out of the choice step.
- [Surface clay](../../../evidence/cctti-conditions/clay/) contains 24 modeled grids and a source manifest, including 33 source tile checksums. The code samples an 80 × 80 grid of evenly spaced UTM cell centers per study frame. It uses the nearest native cell, omits missing values and converts the 0–5 cm layer from g/kg to percent. A separate coordinate calculation agreed for 153,600 positions. The clay groups use the median across the 24 locations and do not affect the decisions.
- [Scoring](../../../execution/cctti_conditions.py) uses a location bootstrap. A sampled location contributes its eligible observations together. Each year gets equal weight, regardless of how many frames pass that year. The intervals describe this sample. They do not span the uncertainty in choosing regions, crop labels or particular years. The bootstrap skips draws that lack a required group. A missing class never counts as a zero or as a loss.
- [The protocol](protocol.md) fixes the primary test. [The quality note](quality-control.md) separates two additional checks. The acquisition inventory stores used IDs, frame geometry, attempted passes, pixel fractions and checksums. It does not preserve the full live catalog or its tile cloud metadata. Refetching the current catalog is a new acquisition.

## Provenance and limitations

Contains modified Copernicus Sentinel data (2020–2023) accessed through [Earth Search](https://earth-search.aws.element84.com/v1/). Crop labels come from the [USDA NASS Cropland Data Layer](https://www.nass.usda.gov/Research_and_Science/Cropland/Release/) for 2020 and 2021. The original comparison uses winter cereal codes 24, 26, 225, 236, 238, 27 versus 1, 4, 5, 23, 61. These are annual land-use labels. Some comparison fields can already be green. One scene cannot establish actual cover-crop termination or isolate the effects of soil, weather, residue, crop mix and date.

The [crop-source inventory](crop-sources.json) records 24 CropScape frames from 2020 and 24 [USDA frames via Planetary Computer](https://planetarycomputer.microsoft.com/dataset/usda-cdl) from 2021. HTTP errors and timeouts interrupted CropScape after 11 frames in 2021. A preliminary four-frame comparison found agreement on at least 99.999% of pixel labels at Altus and Great Falls in 2020, Winner and Yuma in 2021. Projecting tiles separately failed the mosaic check at four locations, so [the final reader](../../../execution/cctti_cdl_mirror.py) joins native 30 m tiles first. The 11 overlapping 2021 deliveries matched exactly after projection to the study grids. Margins outside those grids can differ. No new location, substitution of a year or relaxation of the class rules was needed. This checks two delivery routes for the same product, not the accuracy of its labels.

Surface clay samples are derived from [ISRIC – World Soil Information, SoilGrids 2.0](https://isric.org/explore/soilgrids/) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See [mapped units and masks](https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html) and [the sampling code](../../../execution/cctti_clay.py). These estimates describe mapped soil texture across the landscape. They do not measure moisture or actual exposure on a scene date.
