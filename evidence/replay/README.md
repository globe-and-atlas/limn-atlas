---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T11:50:00-06:00"
---

# Limn Atlas · GSIA v4.9 offline replay

Start in the directory containing requirements-replay.txt. Tested with Python 3.13. Installation requires internet access or an existing wheel cache. Scoring requires no internet connection, accounts, GIS software, original ZIP archives or sibling repository.

```sh
python3 -m venv .venv
.venv/bin/python3 -m pip install -r requirements-replay.txt
.venv/bin/python3 execution/replay_atlas.py --experiment 1 --out results
.venv/bin/python3 execution/replay_atlas.py --experiment 2 --out results
```

Open results/components.html or inspect the two results CSVs. The package verifies 51 input checksums before scoring. A changed control, sample count, scene, published score or reported comparison verdict stops the run. On Windows use .venv/Scripts/python.exe for the interpreter.

## What is being reproduced

1. Recompute BH-DFSI and the two burn comparators at six fires, CD-UAI and the red–green contrast at seven gauges, and CCTTI and NDVI at three crop sites. The CSV shows 250 m for fires. The code checks the original 1,000 m controls as well. See [fire and river sampling](cross/README.md).
2. Compare alternative component combinations on the same sample within each case. Include MEPSI, TFIDI, HSAI, and PCADI. Asphalt-only PCADI is a separate comparison of the same formula. Five of the six asphalt sites do not qualify. A blank score is never a zero. See the [evidence tables and limitations](https://github.com/globe-and-atlas/limn-atlas/tree/main/docs/evidence).

The package starts from frozen study observations. It does not reselect sites, download tiles, recontact gauges or validate environmental hazards. The December 17 results are controls from commit e7e2649. The December 20 component comparisons are retrospective. Positive changes do not constitute independent evidence for a revised formula.

## Portable reference inputs

The scene inventory lists the ordered source tiles and projected 20 m grid for each case. For each mask NPZ the two arrays are boolean grids. Target and background are mutually exclusive. Remaining pixels are excluded. The corresponding band NPZ stores only the pixels selected by the union, in row-major order. Multiplying reflectance by 10,000 gave lossless unsigned integers. Replay divides them by 10,000 in float32. Each source value was checked after unpacking. No band file is needed for the five excluded cases.

The original runs retained full-resolution RGB8 class previews and the exact input arrays. Preparation recomputes the unmarked, cyan and magenta possibilities for each pixel. Exactly one must match the saved preview. The three crop masks were also rebuilt from their USDA rasters. This recovers historical membership without treating the apparent color of a scientific overlay as a measurement. It does not independently validate any label.

The full repository includes the private-archive preparation tools. Only the derived observations and replay code are needed here. The code license does not replace upstream data terms.

## Data credit

- Contains modified Copernicus Sentinel data (2021–2024), Sentinel-2 L2A via [Earth Search](https://earth-search.aws.element84.com/v1/).
- Water occurrence classes are derived from [EC JRC/Google Global Surface Water](https://global-surface-water.appspot.com/download), Pekel et al. (2016), 1984–2020 occurrence.
- Land cover classes derived from [ESA WorldCover](https://esa-worldcover.org/en/data-access) 2021 v200. © ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- Pavement masks contain adapted data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The derived pavement mask grids are included in evidence/replay/masks. The land-cover component retains its attribution above.
- Crop groups derived from the 2022 [USDA National Agricultural Statistics Service Cropland Data Layer](https://www.nass.usda.gov/Research_and_Science/Cropland/). Fire perimeters from CAL FIRE. Turbidity readings from USGS. The accompanying cross/README.md gives source and sampling details.
