# Decisions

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
