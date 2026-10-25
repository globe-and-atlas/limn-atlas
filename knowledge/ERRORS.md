# Errors

Record deterministic errors, root causes, and fixes here.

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
