# Session Log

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
