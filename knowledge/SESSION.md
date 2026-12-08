# Session Log

## 2026-12-08 — Static Limn Atlas showcase

**Goal:** Show scene-documented index comparisons alongside a cloneable MIT repository.
**Agent:** OpenAI Codex
**Handoff-from:** Claude Code CLI
**Handoff-type:** continuation
**Status:** Static page and credential-free checks complete. CDSE renders and the final `demo-v1` tag are pending.
**Verdict:** pending

- The October visual screen is preserved in `.tmp/science_observations.json`. The 11 context-visible keys are the selection.
- The isolated decision commit is `2d6e558`. Both legacy instance identifiers were removed from tracked content in the implementation. The browser and CLI paths now give setup instructions when no WMS is configured.
- Selection from the October screen: BH-DFSI, LFMPI, PETI, CSRC, RRFI, NPDefI, PDSDI, EC-ACI, HSAI, MEPSI, DLPEHI. The source registry is unchanged.
- Tests run: `npm test`, `node tests/test_atlas_gee_smoke.mjs`, `node tests/test_atlas_sentinel_toggle.mjs`, `PYTHONPATH=execution python3 -B -m unittest discover -s tests -p test_render_demo_gallery.py -v`, `node tests/test_demo_gallery_browser.mjs --screenshots`, `python3 -B execution/audit_atlas_evalscripts.py`, and `git diff --check`. The real local public-config endpoint returned the WMS URL from a disposable synthetic .env fixture. Both existing WMS capture CLIs exited 2 with instructions when config was absent.
- Dry-run listed all 11 bboxes. The gallery captures in `.tmp/demo_qc/gallery-1280.png` and `.tmp/demo_qc/gallery-390.png` total about 576 KiB and show the pre-render state without overflow or external requests. Replace them with captures of the rendered gallery once credentials are available.
- Renders: all 11 are pending. No remote scenes were requested because `.env` is absent. Add CDSE_CLIENT_ID and CDSE_CLIENT_SECRET to the checkout’s ignored .env, run `python3 execution/render_demo_gallery.py`, review each pair and provider skip reason, rerun the browser capture and hash checks, commit the image assets and final manifest, then tag that commit `demo-v1`. The independent Claude review is pending.
- Copernicus pins are verified by comparing Catalog product identity and time to both Process tile metadata responses. The unchanged registry formula runs through a TILE adapter that admits one matching product.

S.D.G.: Preprint readers get a direct comparison, with the registry and acquisition provenance available for expert inspection.
Feynman gap: Live CDSE product-path matching, the image pairs, and visible per-card acquisition provenance remain unverified until an authenticated render succeeds.

## 2026-10-25 — Scientific QC of committed Atlas

**Goal:** Audit 91 proposed specifications, 37 live overlays, and separate Sentinel demonstrators after commit `adb07e2`.
**Agent:** OpenAI Codex
**Handoff-from:** OpenAI Codex
**Handoff-type:** continuation
**Status:** Scientific QC complete as a bounded visual and source audit; independent target validation remains open.

- Commit `adb07e2` contains the prior Atlas remediation. The commit hook appended its record to this session log after committing; retain that line in the QC handoff.
- Source counts and the v3 supplement reconcile 91/91; the evalscript structural audit is 37/37 with zero flagged.
- Fresh paired WMS images were fetched for 37/37 live indices at 512 pixels. Visual review found two wholly empty pairs (LRD-VSI, LISI), a thin pre-L2A OWSI strip, and a Sentinel Hub error drawn inside SACI's True Color PNG.
- The bookmark-signal script graded three blank, four weak, four moderate, and 26 strong; these labels measure colored pixels, not target specificity.
- The evidence audit found 33/37 live indices with at least three reachable context citations; four fell below that threshold. Non-live M1 specifications remain largely unsourced in the app.
- Corrected the reusable paired-image QC script to flag the provider's in-image True Color diagnostic. A full rerun returned 36 valid pairs and flagged SACI, as expected. The new regression test passed.
- The user-facing scientific report, 91-row ledger, ten paired-image sheets, and five-demo sheet are in the task `outputs/` folder. The report gives a specific observation for all 37 live indices and separates 11 context-visible, 21 compromised, and 5 unusable comparisons.
- Scientific claim checks identified CCTTI's single-scene termination-timing mismatch and PDCSI's unsupported 6–18 month prospective warning. OWSI's old L1C carrier gives 100% coverage at its bookmark versus 6.67% under current L2A; the NOAA source documents the 2010 incident, not oil at that 2016 scene.
- `npm test`, the evalscript audit, the new diagnostic-image test, `git diff --check`, and the report/CSV/link integrity check passed. A fresh read-only verifier found no blocker in the final artifacts and sampled image classifications.
- Next scientific gates: scene-matched acquisitions, validated replacements for unusable bookmarks, labeled hard negatives, geographic/time holdouts, calibration, and measured uncertainty. No detector accuracy or target specificity has been established.

S.D.G.: This gives Atlas readers and research collaborators an auditable view of what each live image can and cannot support.
Feynman gap: No independent target labels or held-out scenes yet explain how often a colored response is the intended phenomenon rather than cloud, land cover, or another confounder.


## 2026-10-25 — Priority-graded QC remediation

**Goal:** Correct the first QC report's v2/v3 mistake and remediate verified Atlas findings in P0/P1/P2 order.
**Agent:** OpenAI Codex
**Handoff-from:** OpenAI Codex
**Handoff-type:** continuation
**Status:** Local remediation complete; scientific validation and deployment remain separate follow-ups.

- Corrected the publication baseline: the current v3 supplement reconciles 91/91 records with **zero** field drift. The earlier 37-field result came from the superseded v2 supplement.
- Confirmed the public default WMS capabilities list a `SENTINEL-2-L2A` layer in the configured instance; switched the source from the former `AGRICULTURE` L1C carrier.
- Implemented server-side catalog OAuth, a public-file static allowlist, L2A optical cloud masking, date/tile synchronization, keyboard landmarks and dialog focus, and available dependency updates.
- `npm test`, both browser smokes, the 37-script audit, v3 reconciliation, and `git diff --check` passed. Local HTTP checks confirmed private-path 404s, invalid-collection 400, and malformed-URL 400 without a server crash.
- A real L2A WMS GetMap returned PNG; six formerly cloud-sensitive bookmarks were recaptured. OWSI and LISI are blank at their current bookmarks; SMPDI and TPERI retain possible cloud-edge signals. Full 37-pair adjudication remains open.
- A fresh read-only verifier found no remaining blocker after correcting carrier-based catalog selection, stale probe invalidation, catalog pagination, and malformed URL handling.
- The corrected P0/P1/P2 report is in the task outputs folder. Eight transitive production audit findings remain; no real CDSE credential, deployed server, screen reader, or independent target benchmark was tested.

S.D.G.: This serves Atlas readers and research collaborators by protecting credentials and making the limits of scene dates and rendered overlays explicit.
Feynman gap: The cloud gate and six recaptured bookmarks do not explain whether the full 37-overlay set responds specifically to its proposed environmental targets.


## 2026-10-25 — Limn Atlas QC follow-up

**Goal:** Review the standalone Atlas implementation for scientific claims, rendering behavior, engineering risks, accessibility, and publication consistency.
**Agent:** OpenAI Codex
**Handoff-from:** Claude Code CLI
**Handoff-type:** cold-eyes
**Status:** Bounded date-selector and control-label fixes verified; broader QC findings recorded in the user-facing report. Live scientific validation remains open.

- Baseline `npm test`, GEE browser smoke, Sentinel toggle smoke, and the 37-evalscript static audit passed.
- Correction: the 37 field differences were against superseded v2. The current v3 supplement reconciles 91/91 with zero field drift.
- Corrected the synthetic `[S]` fallback; unverified dates remain selectable as search targets and carry a visible explanation.
- Corrected the stale date deep-link element ID; the GEE browser smoke now exercises `#date=2021-07-01`.
- Added accessible labels to Date, Opacity, and Cloud controls. A fresh read-only reviewer found no blocking regression in the date fix.
- Clarified default GEE True Color context in the interface and README; Sentinel toggle tests verify that the note follows provider changes.
- Live WMS pixel review was not repeated because this pass did not use Copernicus credentials; previous visual-alignment findings remain a follow-up, not a new validation result.
- Next: move CDSE OAuth off the browser and third-party CORS proxy; verify cloud behavior with scene-matched image pairs; reconcile the next publication supplement with current registry fields.

S.D.G.: This gives Atlas readers a clearer boundary between a search date, a rendered signal, and evidence of an environmental condition.
Feynman gap: The current live overlays still lack independent labels and hard negatives to explain which visual responses are specific to their proposed targets.

## Current Session

**Goal:** QC whether Limn Atlas's live index overlays visually align with real features in True Color imagery at the same bookmark location/date — a check distinct from the existing signal-strength QC, which only measures whether an overlay is non-blank.
**Agent:** Claude Code CLI
**Handoff-from:** none
**Handoff-type:** QC
**Status:** In Progress

## Validation Contract

See `task.md` for the atomic pass/fail criteria this session is scored against.

---
## Checkpoints
- 2026-08-05 — Scaffolded `knowledge/` (this repo had none) and wrote the Validation Contract in `task.md` before touching code, per the workspace orchestrator boundary and Erotetic Filter (task was ambiguous in scope/method until user confirmed: all 37 M3 indices, script fetches paired images and the agent visually judges each).
- 2026-08-05 — Built `execution/qc_atlas_visual_alignment.py`, fetching a paired True Color + overlay WMS image per M3 index at its bookmark's bbox/date/zoom. Found and fixed a bug during the first full run: True Color must always request the default Sentinel-2 WMS layer, not the index's own `wmsLayer` — SACI (a TROPOMI/S5P index) 400'd because its S5P-AER layer rejected Sentinel-2 band names. Re-ran clean: 37/37 pairs fetched.
- 2026-08-05 — Visually reviewed all 37 paired images against each index's stated physics/justification and wrote `.tmp/atlas_visual_alignment_qc.md`: 18 aligns, 13 no-visible-correspondence, 6 inconclusive. Headline finding: 5-6 records (FCLI, SMPDI, OWSI, PDCSI, TPERI, partially LISI) show overlay "signal" that is actually cloud contamination — blob shapes/positions match clouds in the True Color pair almost exactly, not the claimed phenomenon. This is a distinct, mechanically-fixable defect (missing cloud mask) separate from the deeper question of whether an index's physics is sound. All 12 Validation Contract criteria in `task.md` met.
- 2026-08-05 — Follow-up not done this session: fixing the cloud-contamination evalscripts, or re-siting the bad bookmarks found (RRFI, TDR-ASI, NPDefI, LFGVI, MHSSP, IPVSI, WVTDI). This report only classifies; it does not fix.

## Checkpoint Log

- 2026-10-05 21:51 — commit: feat: add visual alignment QC script and knowledge base for Limn Atlas indices | execution/qc_atlas_visual_alignment.py,knowledge/DECISIONS.md,knowledge/ERRORS.md,knowledge/INDEX.md,knowledge/SESSION.md
- 2026-10-25 08:18 — commit: fix: secure Atlas catalog and clarify imagery provenance | .env.example,README.md,atlas.html,config.example.js,execution/capture_atlas_articles.py
- 2026-10-25 08:32 — commit: test: document Atlas scientific QC and detect WMS error imagery | execution/qc_atlas_visual_alignment.py,knowledge/ERRORS.md,knowledge/INDEX.md,knowledge/REFLECTIONS.jsonl,knowledge/SESSION.md
- 2026-12-08 06:29 — commit: docs: record showcase goal and static demo decision | knowledge/DECISIONS.md,knowledge/context.md
- 2026-12-08 06:38 — commit: feat: prepare scene-pinned static atlas showcase | .env.example,README.md,config.example.js,docs/gallery.css,docs/gallery.js
