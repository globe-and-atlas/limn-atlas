---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T11:49:38-06:00"
---

# Fire and river replay inputs

These inputs support offline scoring from the study's selected samples. The comparison tables are in `docs/evidence/`. No network credentials or original study ZIPs are required for replay.

## Six California fires

`fires.geojson` stores the [CAL FIRE perimeters](https://www.arcgis.com/home/item.html?id=c3c10388e3b24cec8a954ba10458039d) and grid origins in the indicated UTM coordinate systems. Each uppercase NPZ contains a 500 × 500 grid at 20 m per cell. Multiply the reflectance integers by 0.0001. Keep scene classification values as integers. The six fire archives preserve the original array values exactly.

For both dates keep Sentinel-2 scene classes 4 and 5. Compare pixels within 250 m of the rasterized perimeter on each side. The separate 1,000 m checks verify the wider bands in the original CSV. Each AUC credits ties by half. The fire baseline uses negative post-fire NBR. The two-date comparator uses pre-fire minus post-fire NBR. These tests concern separation at the perimeter. Neither burn severity nor debris flow was measured.

## Seven USGS stations

Use the approved positive [USGS](https://waterdata.usgs.gov/) parameter 63680 readings already paired to overpasses within 30 minutes. The archived studies selected clear views and have no year-round sampling guarantee.

For the six 2023–2024 stations, `stations.json` lists longitude and latitude. `water.npz` keys join the eight-digit station ID to the scene ID with a hyphen. Each value contains B04, B03 and B11, in that order, as three rows of eligible pixels. Multiply by 0.0001. We retrieved the windows from the [Earth Search](https://earth-search.aws.element84.com/v1/) Sentinel-2 L2A cloud-optimized GeoTIFFs. The archive's offset-applied flag was true throughout this subset. The source grid used 20 m pixels with average reflectance resampling and nearest-neighbor scene classes. Pixel centers must lie within 200 m of the gauge and have scene class 6. Each date requires at least ten pixels. Calculate each score per pixel before taking its median. This matters because computing the contrast directly from the median bands can give different results.

The 23 Morgan City dates in 2022–2023 use their original native 3 × 3 band medians from `cduai-morgan-city.csv`. The published values have the reflectance correction applied. The original selection required a center water pixel with at least six of nine pixels classed as water. Apply the formula to the three medians for that date.

Correlations compare each site's ordered predictions with turbidity, using average ranks for ties. The two spatial sampling designs remain distinct. The experiment does not independently repeat station selection, download new gauge measurements or establish the source of turbidity.

## Provenance

The upstream, one-time materializer is `execution/prepare_cross_site.py`. It verifies the local 15 December study archive by hash before repacking the fire data. It checks each of the 138 recovered neighborhoods against the original pixel count, band medians, contrast median and CD-UAI median. The study archive is separate from the offline experiment bundle. The source satellite observations contain modified Copernicus Sentinel data (2022–2024).
