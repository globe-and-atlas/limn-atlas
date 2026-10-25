# Session Log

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
