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

## 2026-12-20 · CCTTI transfer

- For the local 12-location study see docs/evidence/cctti-transfer/README.md. Run `python3 execution/cctti_transfer.py score --out .tmp/disposable/cctti-replay` with the pinned replay packages. The three earlier development controls must match. The 23 compact NPZ inputs are separate from the original experiment package.
- Full arrays and original CropScape clips are private in evidence/originals-cctti-20261220/. Verify with `(cd evidence/originals-cctti-20261220 && shasum -a 256 -c SHA256SUMS)`. Never add those to Git. The 72 files include one scene exclusion record.
- For new acquisition experiments use an isolated copy. Run the script's `scene`, `cdl` and `prepare` actions with the same empty-at-start `--cache` directory. Then run `recheck-exclusions` before `score`. Acquisition requires pystac-client (tested 0.9.0). Preparation and exclusion checks write to the study paths. Live catalog or USDA changes can change these files. Never use that procedure to overwrite a frozen result.
- Request an audit list from `pick_scene` when recording frame exclusions. It retains fractions and tile IDs even when no pass qualifies. The 2022 Oregon second check reproduced the exclusion. Preserve the originally observed exclusion separately from the later pass breakdown.

## 2026-12-20 · Predicting conditions

- See docs/evidence/cctti-conditions/replay.md. Use `python3 execution/cctti_conditions.py score --out .tmp/disposable/cctti-condition-replay` for offline scoring. The prior 23 images set the cutoff. Do not compute decisions on pixels chosen using crop labels. Archive full-scene subsamples first. Repeated years must travel together through the location bootstrap.
- Local private originals in evidence/originals-conditions-20261220/ include Sentinel arrays, annual CropScape clips and the 2021 native mosaics. Verify with `(cd evidence/originals-conditions-20261220 && shasum -a 256 -c SHA256SUMS)`. The public-sized replay inputs are separate. Only the latter belong in source control.
- For research acquisition in a separate checkout, the scene and cdl actions accept a cache. The predict action uses the retained previous full frames and refuses to overwrite a freeze. For 2021 use `python3 execution/cctti_cdl_mirror.py --cache .tmp/disposable/cctti-new --year 2021` if CropScape times out. The prepare step prefers native.npz in 2021. It regenerates the field inputs. Check projected grid digests against crop-sources.json before accepting a re-acquisition. The offline score command performs that check.
- ISRIC surface clay uses 80 × 80 UTM sample centers per frame and a 50% coverage minimum. `python3 execution/cctti_clay.py` verifies inputs without downloads. Only use --fetch with a separate --folder to investigate a new source version.
