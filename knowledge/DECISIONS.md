# Decisions

## 2026-10-25. Keep catalog OAuth on the Atlas server

- **Decision:** The browser calls `/api/catalog/dates`; only the local Node server reads CDSE client credentials and calls the token and STAC endpoints. The server serves a public configuration allowlist and UI files only.
- **Reason:** The prior browser flow exposed a client secret and sent it through a third-party CORS proxy. A public configuration script cannot safely contain an OAuth secret.
- **Alternatives considered:** Continue a browser-side proxy or request a browser token directly. Both expose the credential to viewers.
- **Boundary:** The server must be deployed with the Atlas UI for verified scene dates. Without CDSE credentials, the selector explicitly labels dates as unverified search targets.

## 2026-10-25. Use L2A classification for optical overlay QA

- **Decision:** Render optical Sentinel-2 overlays through `SENTINEL-2-L2A` and reject pixels outside clear vegetation, bare soil, and water SCL classes, with snow retained only for SABSI. Reject CLM cloud and unavailable-mask values.
- **Reason:** Earlier paired imagery review identified cloud-shaped overlay signals; the old L1C carrier could not supply the L2A scene classes used by this gate.
- **Alternatives considered:** L1C CLM alone. Its 160 m cloud mask is too coarse to serve as the only screen for these bookmarks.
- **Boundary:** This gate reduces obvious contamination; it does not validate an index or establish target specificity. Scene-matched visual QC and independent labels remain necessary.

## 1. Visual-alignment QC is a separate check from signal-strength QC

- **Decision**: Build a new check (`execution/qc_atlas_visual_alignment.py`)
  that pairs each live index's overlay image with a True Color image of the
  same bbox/date, and have the orchestrating agent visually judge whether the
  overlay pattern corresponds to a real feature — rather than extending the
  existing `qc_atlas_bookmarks.py` signal-strength script.
- **Rationale**: Signal strength (colorful, non-blank pixels) and visual
  plausibility (does the pattern match a real burn scar / plume / dieback
  boundary) are independent questions. A record can have strong signal that
  is pure noise, or weak signal that is a real, small, correctly-located
  feature. Conflating them into one script and one verdict would hide which
  failure mode a given bookmark has.
- **Alternatives considered**: Fully automated pixel-correlation scoring
  (overlay hotspot vs. True Color edge/contrast regions) — rejected as the
  sole method because a purely statistical proxy cannot distinguish a real
  burn scar from a cloud shadow or a sensor artifact; kept visual judgment
  by the orchestrating agent as the actual arbiter, with the script doing
  only the deterministic fetch/pairing/output work (per the orchestrator
  boundary in the workspace root CLAUDE.md).
- **Impact**: Two independent QC reports exist going forward:
  `.tmp/atlas_bookmark_qc.md` (signal strength) and
  `.tmp/atlas_visual_alignment_qc.md` (visual plausibility). A bookmark is
  only trustworthy as a "proof target" if it passes both.

## 2026-12-08 — Limn Atlas goal is showcase / credibility
- Decision: Daniel confirmed the goal as showcase/credibility for the GSIA preprint and Globe & Atlas (not revenue, not craft).
- Consequence: review priority is expert trust (formulas, masking, labels) and reach (a preprint reader can see a live overlay without setup).
- Source: review-app QC session, Claude Code. Recorded in `knowledge/context.md` frontmatter.

## 2026-12-08 — Static demo page plus open-source repo; no hosted live app
- Decision: Daniel chose a static demo page for preprint readers, with the MIT repo for anyone who wants to run it. No hosted live Atlas on his credentials.
- Why: the open-source repo is part of the credibility goal; hosting would add cost, a spend cap and abuse surface for little gain.
- Alternatives considered: hosting live with a server-side key and spend cap (rejected).
- Consequence: priority shifts to curated, scene-documented static images and to clone-and-run quality (setup docs, own-credential defaults).

## 2026-12-08 — Bring-your-own Copernicus instance; Codex builds, Claude reviews
- Decision: remove both hardcoded CDSE WMS instance defaults. Cloners configure their own via `.env`.
- Why: cloners were spending Daniel's Processing Units, and a stranger's clone would fail silently once the quota ran out.
- Follow-up for Daniel: the IDs remain in public git history, so retire or regenerate the instance in the Copernicus dashboard after demo renders finish.
- Workflow: Codex implements the static demo (tag `demo-v1`); Claude Code reviews the commit and screenshots.

## 2026-12-08 — Public-claims audit: ship README/CI fixes; record-text rewrites go to a v4 correction
- Decision: ship the README/CI corrections (commit e26b549 plus citing-line fix, tag demo-v1.2). For the 46 overclaim and 33 missing-limit record rewrites drafted in `.tmp/claims_rewrite_draft.md`: keep each hypothesized mechanism, labelled "Hypothesis:", followed by the limit sentence; do not strip mechanisms.
- Renames (PDCSI, CCTTI, PCEI, APRI, PCSII, SLSDI, AFCDI and any others) ship as a dated v4 supplement correction with the v3 names kept as aliases, not as a silent sync.
- Why: hypotheses are the registry's scientific value; renaming records cited from preprint v3 is a revision readers must be able to trace.
- Order: change `remote-sensing-research` supplement first, regenerate its catalog, then sync Limn Atlas and rerun reconciliation (0 drift).

## 2026-12-08 — GSIA v4 record correction approved
- Approved: all record-text rewrites in `.tmp/claims_rewrite_draft_v2.md` (labelled hypotheses, limits, 8 implementedFormula corrections, CDUAI mask fix), including the 20 mechanism corrections (AFCDI, DTPSI, FGDCI included).
- Renames limited to 7 records whose names overclaim: PCSII, SLSDI, AFCDI, APRI, PDCSI, CCTTI, PCEI. v3 names kept in a `v3_name` alias column. The other 22 draft renames are dropped; those records keep their v3 names.
- Viewer label "Intended use & inference limit" becomes "Intended use"; limits live in Observable.
- Apply order: v4 supplement CSV in remote-sensing-research, regenerate catalog, sync limn-atlas, strict 0-drift reconciliation (extended to physics, intended use and v3_name), tests, audit. Codex applies; Claude reviews; Daniel pushes and submits the v4 supplement to ESS Open Archive.

## 2026-12-20 — Separate publication state from experiment identity
Keep frozen projected grids, ordered tile IDs, masks and selected observations independent of live-gallery membership. Re-querying mutable archives and retaining only the first tile could change historical cases. Publishing complete original archives would expose unnecessary data. The repository therefore distributes an allowlisted derived subset with source credit, checksums, executable controls and component plots. Retain the private full captures locally outside temporary cleanup. The 2026-12-20 comparisons reuse earlier observations and confer no new validation level.
