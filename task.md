# Tasks — Visual Alignment QC

## 2026-10-25 — Full scientific QC after commit `adb07e2`

### Contract
- Scope: 91 GSIA registry records in `src/atlas-indices.js`.
- Scope: 37 renderable GSIA index overlays in that registry.
- Scope: live Sentinel-1 and Sentinel-5P demonstrators are reported separately.
- Output: a dated scientific QC report in the task outputs folder.
- Safety: do not treat visual correspondence as independent target validation.
- Safety: do not silently replace research bookmarks or alter formulas during the audit.

### Evidence collection
- [x] The live-registry count is confirmed from source.
- [x] The 91-record registry is reconciled against the current v3 supplement.
- [x] The 37 renderable index evalscripts pass structural audit.
- [x] The 37 renderable index bookmarks receive fresh overlay/True Color image pairs.
- [x] Failed WMS responses are listed by key.
- [x] The five live Sentinel demonstrators are inventoried separately.
- [x] Every inspected image pair receives a specific observed-state note.
- [x] Existing source/evidence references are checked for unsupported validation claims.
- [x] High-risk sensor/scale/temporal assumptions are checked against primary documentation.

### Report
- [x] Each of the 37 renderable indices receives an auditable row.
- [x] Findings use P0/P1/P2 severity identifiers.
- [x] The report distinguishes visual signal from target-specific evidence.
- [x] The report identifies cases where cloud, no data, or mosaic timing prevents interpretation.
- [x] The report names the empirical tests needed for unresolved scientific claims.
- [x] The report states the exact commit audited.

### Verification
- [x] Report counts reconcile with the image manifest.
- [x] A fresh read-only reviewer checks the final report against the saved evidence.

## 2026-10-25 — Priority-graded Atlas remediation

### Contract
- Directives: existing Atlas QC scripts in `execution/`; no runtime catalog directive found.
- Runtime scripts: `server/gee_tile_server.mjs` plus a first-party catalog module.
- Output: corrected standalone Atlas implementation and a P0/P1/P2 QC report in the task outputs folder.
- Safety: never expose CDSE client secrets in browser assets or test output.
- Safety: preserve the pre-existing `knowledge/SESSION.md` edit.
- Safety: do not publish or redeploy the scientific registry.

### P0 — Credential flow
- [x] Browser code contains no CDSE client secret field.
- [x] Browser code makes no request to `corsproxy.io`.
- [x] The first-party catalog endpoint rejects unsupported collections.
- [x] The first-party catalog endpoint reads credentials only from server environment variables.
- [x] The catalog endpoint response contains no access token.
- [x] Catalog endpoint tests pass with stubbed upstream responses.

### P1 — Imagery and provenance
- [x] The default Sentinel-2 WMS carrier is L2A.
- [x] Renderable optical evalscripts reject cloud-classified pixels.
- [x] The SACI aerosol script retains its S5P-AER layer behavior.
- [x] A catalog probe filters dates for the active sensor collection.
- [x] A Sentinel-5P view leaves scene dates unverified.
- [x] A pending Sentinel-1 record showing Sentinel-2 context uses Sentinel-2 catalog dates.
- [x] A superseded catalog response cannot change the newly selected bookmark.
- [x] A date selector change updates the rendered tile search window.
- [x] A date selector change leaves the selected option equal to the active search target.
- [x] The current v3 supplement reconciles with the live registry.

### P2 — Usability and dependencies
- [x] The page has one main landmark.
- [x] A keyboard skip link reaches the main content.
- [x] The About dialog receives focus when opened.
- [x] The About dialog returns focus when closed.
- [x] Available dependency fixes are applied without downgrading Earth Engine to an unsupported generation.
- [x] The final report uses P0/P1/P2 finding identifiers.

### Verification
- [x] `npm test` passes.
- [x] `npm run test:gee` passes.
- [x] `npm run test:sentinel-toggle` passes.
- [x] `python3 execution/audit_atlas_evalscripts.py` passes.
- [x] A malformed URL returns HTTP 400 without terminating the server.
- [x] A fresh verifier reviews the final code and report.

## 2026-10-25 — Atlas QC follow-up: honest date availability

### Contract
- Target directive: none found for date-selection behavior.
- Expected output: Atlas date selector distinguishes verified scene dates from unverified search targets.
- Safety: retain the existing user changes in `knowledge/SESSION.md`.
- Safety: keep credentials out of browser test fixtures.

### Validation Contract
- [x] A failed acquisition probe leaves date options without `[S]` markers.
- [x] A failed acquisition probe displays an explanation beside the date selector.
- [x] The date selector has an accessible name.
- [x] The opacity slider has an accessible name.
- [x] The cloud slider has an accessible name.
- [x] A `#date=YYYY-MM-DD` deep link selects that date when it is present in the selector.
- [x] A renderable index under the default GEE provider identifies the map as True Color context.
- [x] `npm test` exits successfully.
- [x] `npm run test:sentinel-toggle` exits successfully.
- [x] A fresh reviewer verifies the date-selector behavior after the fix.

### Checklist
- [x] Correct the fallback presentation.
- [x] Name the visible range controls.
- [x] Add a browser assertion for the failed-probe state.
- [x] Correct the date deep-link target.
- [x] Clarify the default imagery mode in the interface.
- [x] Run the relevant checks.

## Validation Contract — Visual Alignment QC

Scope: all indices where `index.canRender === true` in `src/atlas-indices.js`
(37 records per README.md's stated M3 count, as of 2026-08-05). Each
criterion below is independently checkable.

- [x] `execution/qc_atlas_visual_alignment.py` exists and runs to completion with exit code 0
- [x] The script fetches one True Color WMS image per M3 index, using the same bbox/date/zoom as that index's bookmark
- [x] The script fetches one overlay WMS image per M3 index, using that index's own evalscript at the same bbox/date/zoom
- [x] Every fetched image pair is saved under `.tmp/visual_qc/`
- [x] A machine-readable manifest listing all 37 index keys, their bookmark metadata, and their saved image paths is written to `.tmp/`
- [x] The manifest's index count equals exactly 37
- [x] No record with `canRender !== true` appears in the manifest
- [x] A markdown report `.tmp/atlas_visual_alignment_qc.md` exists with exactly one row per M3 index
- [x] Every row states a verdict of exactly one of: `aligns`, `no-visible-correspondence`, `inconclusive`
- [x] Every row's verdict is accompanied by a one-sentence reason naming what was actually seen in each paired image
- [x] The report's verdict counts sum to exactly 37 (18 aligns, 13 no-visible-correspondence, 6 inconclusive)
- [x] The report is generated by the orchestrating agent visually reading each image pair, not by an automated pixel-similarity score standing in for judgment

## Out of scope for this pass

- Replacing or re-scoring the existing signal-strength QC (`.tmp/atlas_bookmark_qc.md`)
- Fixing any bookmark found to misalign — this pass only classifies; fixes are a follow-up decision
- The empirical benchmark tracked in `remote-sensing-research/task.md` (independent labels, hard negatives, holdouts) — that is a statistical validation project, not this visual plausibility check
