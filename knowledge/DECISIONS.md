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
