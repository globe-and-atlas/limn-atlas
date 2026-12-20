---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T13:43:20-06:00"
---

# Reproduce the soil-adjusted comparisons

Use Python 3.13 at the repository root. If needed, install [the pinned packages](../../../requirements-replay.txt) in a virtual environment first. The score and test commands run offline.

```sh
python3 -m venv .venv
.venv/bin/python3 -m pip install -r requirements-replay.txt
.venv/bin/python3 execution/cctti_rivals.py score --out .tmp/disposable/cctti-rivals-replay
.venv/bin/python3 -m unittest discover -s tests -p 'test_cctti_r*.py'
```

The score command first checks the original three Atlas sites against [the component study](../experiment-2.csv). It then verifies the [plan](protocol.md), checks [the frame inventory](scenes.json) against its 48 entries, rebuilds the class masks and recomputes AUC from [the derived inputs](../../../evidence/cctti-rivals/). The tests compare the resulting [scores](scores.csv), [summary](summary.json) and [plot](differences.svg) to the saved results. No development or earlier test sites enter the means.

## What can be verified

Each candidate pass has a list of tiles and two fractions. The first fraction is the share of the frame that is covered. The second is the share of the frame in Sentinel-2 scene classes 4, 5 or 6. The replay checks that the first eligible pass supplied the pixels, or that the recorded passes all failed. These fractions are recorded measurements. The compact files do not reconstruct the live catalog or the full image.

For each selected image, the NPZ contains the projected USDA crop grid, the Boolean image validity mask and four bands stored as integer reflectance units on the union of the two field masks, in row-major order. Dividing the integer arrays by 10,000 in float32 recovers the exact inputs. The preparation step checks this round trip. `blue_land` retains valid class 4 and 5 blue samples every fifth row and column starting at offset 2. A blue value greater than 2,000 counts toward the brightness check. The optional exclusion applies only when more than 5% exceed it.

The paired bootstrap uses 20,000 draws of location IDs. Within a draw it averages available site differences separately for each spring, then averages the two spring means. Both observations from a location move together. Leaving out one location also drops both observations when present. The annual practical counts allow one float64 epsilon for subtraction at the ±0.01 boundaries.

## Source and quality checks

- Contains modified Copernicus Sentinel data (2020–2021). Sentinel-2 L2A via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a). After read timeouts we requested smaller byte ranges of the same objects. The reader checks byte positions, size and entity tags. A control on Conrad, Montana, reproduced the six reflectance rasters and scene classification exactly. An alternative Sentinel archive used different processing and contributed no observations.
- The [USDA Cropland Data Layer](https://www.nass.usda.gov/research-and-science/cropland/sarsfaqs2) was delivered through [Planetary Computer](https://planetarycomputer.microsoft.com/dataset/usda-cdl). We merged native tiles before projecting. At Cambridge, Maryland, the coastal grid had more than 5% unclassified cells. We checked both years against direct CropScape deliveries. The 1,386 differing cells per year were confined to the outer edge of the padded source request. The projected study grids matched exactly. Planetary Computer supplied all 48 grids used by the study.
- This replicates the scoring from the saved inputs. Repeating a catalog search can return different imagery or processing. The full local captures are retained separately. A new acquisition needs pystac-client and must use a separate checkout to avoid replacing the preserved evidence.
