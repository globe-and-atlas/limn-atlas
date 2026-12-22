# Errors

Record deterministic errors, root causes, and fixes here.

## 2026-12-21 — Native no-data and signed reflectance

Subtracting offsets from native zero no-data contaminated signed block means. Mask zero before applying offsets or averaging. Preserve valid negative values for diagnosis. Fixed in water_loss_diagnosis.on_grid with test_water_loss coverage. See procedural/reference_map_scoring.md.

## 2026-12-21 — Component ranking checks

A common score field produced identical AUROCs for the two individual signals and the combined rule even though the threshold counts were correct. Use the individual ratios for their own rankings. A regression test now reverses their order on two observations. Independent review confirmed the recomputed ranks. See procedural/reference_map_scoring.md.

## 2026-12-21 — Public Sentinel-2 JP2 in a COG search

The Barataria Bay W02-Q1 search failed on a legacy Earth Search asset with an s3://sentinel-s2-l2a/tiles/ path. The equivalent COG was absent. execution/cctti_ranges.py now accepts the exact public JP2 key via the anonymous HTTPS endpoint after validating bucket, tile and band. Rasterio read the SCL grid at 20 m in EPSG:32616. The retry preserved pass order and selected pass four. See tests/test_cctti_ranges.py and procedural/reference_map_scoring.md.

## 2026-12-20 — Sentinel-2 reads and coastal grid checks

- Earth Search range reads for some compressed blocks stalled or returned a RasterioIOError. An alternate archive held a different processing of the same scene. Keep the intended object, read smaller ranges with version and length checks, then use the original Rasterio warp. The 2020 Conrad scene matched all seven earlier arrays. See `execution/cctti_ranges.py` and `tests/test_cctti_ranges.py`.
- The 95% nonzero mosaic check in `execution/cctti_cdl_mirror.py` rejected Cambridge where the map includes substantial unlabeled water. With a second delivery of the annual USDA map, verify grid alignment, nonzero labels and the entire native interior. CropScape supplied 1,386 extra zero cells in the outermost row or column each year. Verify the final projected study grid exactly. Without a cross-check keep the existing 95% requirement.
- Subtracting 0.74 from 0.75 in float64 can put a true boundary tie narrowly above 0.01. `execution/cctti_rivals.py` uses one float64 epsilon of slack in the paired and annual classifications. Both signs are covered in `tests/test_cctti_rivals.py`.

## 2026-12-08 — Scene selection favored clear tile edges

- **Error:** The first static gallery paired correctly matched scenes with severe no-data gaps inside the bookmark extent.
- **Cause:** Catalog selection minimized tile-wide cloud cover without intersecting each footprint with the requested bbox. Prior product IDs also pinned the sliver tiles during regeneration.
- **Fix:** Rank the actual footprint intersection first. Require 90% Catalog coverage and separately require 90% non-transparent True Color pixels. Record which check excluded each scene.
- **Graduated to:** `execution/render_demo_gallery.py` and `tests/test_render_demo_gallery.py`.

## 2026-10-25 — WMS diagnostic PNG counted as valid science imagery

- **Error:** The paired-image QC fetcher counted SACI's True Color WMS response as a successful PNG even though its pixels displayed a red provider message about an oversized S2 request.
- **Cause:** The fetcher checked HTTP status and image content type, but Sentinel Hub returned the diagnostic as HTTP 200 `image/png`.
- **Fix:** Detect the provider's transparent, pure-red diagnostic signature on the True Color side and flag the pair as an error; retain the PNG for inspection.
- **Graduated to:** `execution/qc_atlas_visual_alignment.py` and `tests/test_atlas_visual_qc_errors.py`.

## 2026-10-25 — Catalog credential exposed in browser path

- **Error:** A browser module accepted the CDSE client secret and posted it through `corsproxy.io` to the identity endpoint.
- **Cause:** OAuth client-credentials flow was implemented in frontend code.
- **Fix:** Remove `src/auth.js`; use a server-only token exchange and STAC proxy; expose only an allowlisted public config and public UI files.
- **Graduated to:** `knowledge/DECISIONS.md` server-side catalog boundary and `server/catalog_dates.mjs` tests.

## 2026-10-25 — Catalog pagination token read from wrong field

- **Error:** The new first-party catalog service would stop after page one when CDSE returned its documented `context.next` token.
- **Cause:** The initial implementation checked a top-level `next` field and STAC link body, but not `context.next`.
- **Fix:** Read `context.next` first and exercise that response shape in the catalog unit test.
- **Graduated to:** `server/catalog_dates.mjs` pagination contract and `tests/test_atlas_catalog_service.mjs`.

## 2026-10-25 — Stale catalog response after bookmark change

- **Error:** An in-flight scene-date response could reapply dates from the previous area during the new bookmark's debounce interval.
- **Cause:** The probe sequence advanced only when the replacement timer fired, not when the old result became obsolete.
- **Fix:** Invalidate the current probe immediately on scheduling and ignore a response with an old sequence.
- **Graduated to:** `src/atlas-app.js` probe sequencing and the held-response browser smoke.

## 2026-10-25 — Malformed URL could stop the local server

- **Error:** A path such as `/%ZZ` threw during `decodeURIComponent` and terminated the Node process.
- **Cause:** The async request listener had no guard around URL parsing and decoding.
- **Fix:** Return HTTP 400 for malformed URL text before route dispatch.
- **Graduated to:** `server/gee_tile_server.mjs`; local HTTP check confirmed 400 followed by a successful 200 on `/`.

## 2026-10-25 — Optical evalscripts admitted cloud pixels

- **Error:** Optical overlays could produce opaque values on pixels classified as cloud.
- **Cause:** The scripts did not request or gate on L2A `SCL` and `CLM`, while the default WMS carrier was L1C.
- **Fix:** Use L2A and reject cloud/no-mask pixels before evaluating each optical formula.
- **Graduated to:** `knowledge/DECISIONS.md` L2A boundary and `tests/test_atlas_cloud_mask.mjs`.

## 2026-10-25 — Older bookmark dates absent from selector

- **Error:** A 2018 FCLI bookmark could not remain selected after the date control was rebuilt.
- **Cause:** The generic date-option range began in 2020 despite older bookmarks and Sentinel-2 history.
- **Fix:** Begin the option range at Sentinel-2A launch in 2015 and re-render when a verified catalog probe snaps the selection.
- **Graduated to:** `src/atlas-app.js` date-selector behavior and browser smoke checks.

## 2026-10-25 — Fabricated Sentinel scene dates after catalog failure

- **Error:** When authentication failed or the catalog returned no dates, Atlas inserted every fifth calendar date into the selector and labeled each `[S]` as though a Sentinel acquisition had been found.
- **Cause:** `probeAtlasAcquisitions()` used a synthetic revisit-cadence fallback and passed that set to the verified-date renderer.
- **Fix:** Keep the unfiltered dates as explicitly unverified search targets. Reserve `[S]` for dates returned by the catalog and show the verification state beside the selector.
- **Graduated to:** `src/atlas-app.js` date-selector behavior and the GEE browser smoke assertion in `tests/test_atlas_gee_smoke.mjs`.

## 2026-10-25 — Date deep link ignored

- **Error:** `#date=YYYY-MM-DD` links did not select the requested date.
- **Cause:** The hash handler targeted the removed `atlas-date-select` element instead of the current `date-input` selector.
- **Fix:** Target the live selector and exercise a date hash in the GEE browser smoke test.
- **Graduated to:** `src/atlas-app.js` hash handling and `tests/test_atlas_gee_smoke.mjs`.

## 2026-12-20 — Publishing a withdrawal broke historical scoring
- Error: default scoring raised KeyError for MEPSI. TFIDI also failed in isolation.
- Cause: the program required a live gallery card even for a withdrawn historical study. Summary CSVs also omitted adjacent tile IDs.
- Fix: reference-scenes.json records immutable scene selection, grid, tile order and checksums. The scorer isolates new results from published controls. CI covers the withdrawn cases and replay tables.
- Graduated to: procedural/reference_map_scoring.md.

## 2026-12-20 — CropScape stalls and tile seams

- The public CropScape delivery timed out repeatedly. An initial fallback that warped the separate USDA tiles before merging failed the mosaic checks for four multi-tile windows. Independent warps can disagree where pixels are near a boundary.
- Join the native 30 m EPSG:5070 grid at its actual 15 m offset, then warp once. The 11 overlapping 2021 projected crop arrays matched CropScape exactly. Projected equality does not imply identical download margins.
- Graduated to execution/cctti_cdl_mirror.py and knowledge/procedural/reference_map_scoring.md.

## 2026-12-20 · WRI threshold ties
Float32 addition of equal reflectance sums produced 207 extra hits on reference water pixels that should have been threshold ties. The strict WRI threshold excludes ties. Reconstruct integer reflectance units before summing. Covered by test_water.py and procedural/reference_map_scoring.md.
