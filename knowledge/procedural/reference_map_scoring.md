# Scoring an overlay against a reference map

Established 2026-12-17 with `execution/score_reference_maps.py` (MEPSI, CCTTI).

## Sources that need no account
- Sentinel-2 L2A: Earth Search STAC (`https://earth-search.aws.element84.com/v1`), COGs read with `AWS_NO_SIGN_REQUEST=YES`.
- JRC Global Surface Water (1984–2020): Planetary Computer STAC collection `jrc-gsw`. Sign each asset href by appending the anonymous token from `https://planetarycomputer.microsoft.com/api/sas/v1/token/jrc-gsw`. Occurrence nodata is 255.
- ESA WorldCover 2020–2021: Planetary Computer `esa-worldcover` (same signing).
- USDA Cropland Data Layer: Planetary Computer `usda-cdl` stops at 2021. CropScape `GetCDLFile?year=YYYY&bbox=xmin,ymin,xmax,ymax` (EPSG:5070) covers 2022 and later, but its first TLS handshake often times out, so retry.
- Dynamic World needs Google Earth Engine. The `ee` package is not installed here and there is no authenticated account.

## Method
- Write the rules (sites, scene rule, classes, edge buffer, margin) to `docs/evidence/` before computing any score. Date any amendment and say what had been seen when it was made.
- Score the displayed value (after gates and clipping), because that is what readers see. Report the share left at exactly zero, because ties at zero cost AUC.
- Join tiles of one satellite pass. A 20 km frame often straddles two tiles.
- Check a class preview over True Color before trusting a score. It catches misregistration and a wrong class code.
