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

## 2026-12-20 · Frozen scoring and component study

- Public offline checks use Python 3.13 and `requirements-replay.txt`. Follow `evidence/replay/README.md`. A fresh checkout is sufficient for these runs. Use `python3 execution/package_replay.py .tmp/disposable/atlas-replay/bundle.zip` for a minimal standalone archive. Its allowlist excludes historical archives. Do not refresh the manifest to silence a mismatch.
- Private originals in `evidence/originals-20261217/` contain 21 satellite arrays, 21 lossless previews, three USDA rasters and nine OSM responses. The separate `evidence/codex-2026-12-15/` holds the study archives. Never purge either with scratch. Run `python3 execution/preserve_research.py` for inventory verification. The one-time --capture option imports the original caches only. A public checkout does not include those caches.
- `python3 execution/score_reference_maps.py --inputs evidence/originals-20261217 --cache .tmp/disposable/atlas-replay/full` uses the exact archived inputs. Compare its reference-maps.csv with docs/evidence/reference-maps.csv. --cache alone tries the pinned tile IDs and historical OSM remotely with pystac-client. Source availability, processing and dynamic maps may change. --reselect in an empty directory is a new exploration. Never conflate this with historical recovery.
- Freeze new cases independently of the gallery. Preserve ordered tile IDs, projection, grid, decoded bands, label membership, source versions and licenses. Store masks directly on future runs. Retain the eligibility decision on excluded sites. Timestamp the rules separately before scoring new observations.
- `python3 execution/prepare_reference_replay.py` derives portable mask and band inputs from the private snapshot. The December 17 PNGs were fully invertible with the matching bands. An ambiguous pixel is a hard error. `execution/prepare_cross_site.py` uses the private fire archive and public COG windows. Public replay needs neither preparation step.
- In the Execution Loop review the disproof test is whether a fresh, credential-free process can reproduce the frozen published scores without the original workspace. Reproduction does not establish independent validation. A second human or unfamiliar lab has yet to assess usability.
