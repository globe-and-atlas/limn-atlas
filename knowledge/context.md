---
goal: showcase / credibility
confirmed_by: Daniel (review-app goal question)
confirmed_on: 2026-12-08
source: review-app QC, Claude Code
---

# Project Context

## Goal (confirmed 2026-12-08)

**Showcase / credibility, not revenue.** Limn Atlas exists so that a
remote-sensing scientist who arrives from the GSIA preprint trusts it
(formulas, band handling, masking and labels hold up to expert inspection)
and shares it. Delivery (decided 2026-12-08): a **static demo page** of
pre-rendered, scene-documented overlays for preprint readers, plus this
**open-source MIT repo** that experts can clone and run with their own
credentials. No hosted live app. The repo itself is part of the showcase:
open-source credibility in remote sensing and GIS is a stated goal.
Judge changes by three questions: would an expert trust it, can a preprint
reader see the overlays in one click, and can a stranger clone and run it?

Known gaps against that goal, as of 2026-12-08:
- No static demo page exists yet; only 11 of 37 live bookmarks were usable in the 2026-10-25 visual QC.
- `src/atlas-app.js:27` hardcodes Daniel's CDSE WMS instance as the default, so cloners spend his Processing Units.
- Every bookmark opens below the default Sentinel Z14 credit gate.
- `localhost:4185` runs the older July build from `~/Git/limn`, not this repo.

## Identity

- Name: `limn-atlas`
- Profile: static frontend (no build step) + Node WMS/GEE tile helper server
- Deploy: `node server/gee_tile_server.mjs` serves the Atlas UI, public configuration, catalog dates, and Earth Engine tiles
- Runtime: Vanilla JS ES modules, no framework, no bundler

## Purpose

Public-facing rendering surface for the Global Spectral Index Atlas (GSIA):
91 proposed environmental remote-sensing index specifications across twelve
domains. 37 of the 91 render as live Sentinel-2 evalscript overlays (M3
maturity). Registry source of truth lives in the sibling repo
`globe-and-atlas/remote-sensing-research`; this repo is the live
implementation and browsing surface, published as the reference
implementation cited from the GSIA preprint.

## Constraints

- No record has completed independent validation (V1/V2 = 0 of 91) — the
  interface must never imply otherwise.
- WMS overlays use a single public Sentinel Hub WMS endpoint/layer
  (`sh.dataspace.copernicus.eu`, layer `SENTINEL-2-L2A`) with the evalscript
  passed as a base64 query param — the layer name is a routing artifact, not
  a semantic label.
- Existing QC (`execution/qc_atlas_bookmarks.py`) measures overlay *signal
  strength* (colorful/non-blank pixels) only — it does not verify the
  overlay's pattern actually corresponds to a real, visually-confirmable
  feature (e.g. a burn scar, a turbidity plume). That is a distinct,
  unaddressed QC question.
- Each bookmark carries `{lat, lng, zoom, date, label}` plus a
  `justification` string; the True Color context evalscript is defined
  inline in `src/atlas-app.js` as `CONTEXT_TRUE_COLOR_EVALSCRIPT`.

## Out of Scope

- No build pipeline, no server-side rendering.
- Empirical/statistical accuracy validation (independent labels, hard
  negatives, holdouts) is tracked separately in
  `remote-sensing-research/task.md` under the Sentinel-2 Band-Algebra Audit
  — this repo's QC work is visual/qualitative plausibility checking, not
  that benchmark.
