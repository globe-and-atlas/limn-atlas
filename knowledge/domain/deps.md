---
generated_by: "OpenAI Codex (GPT-6; exact variant not exposed)"
timestamp: "2026-10-25T08:12:04-05:00"
---

# Dependency state — 2026-10-25

- `puppeteer-core` was added at `^25.16.0` so the existing Chrome smoke tests install from a clean checkout.
- `npm audit fix` refreshed the lockfile, including `@google/earthengine` 1.7.49 and transitive packages with available nonbreaking fixes. The package manifest retains the compatible Earth Engine `^1.7.30` range.
- `npm audit --omit=dev` still reports eight upstream transitive findings (two moderate, six high) in the Earth Engine / Google APIs chain. The offered `npm audit fix --force` would downgrade Earth Engine to 0.1.185; that is not a safe automatic remediation. Recheck when an upstream compatible release is available.
- Reproducible verification: `npm install`, `npm test`, `npm run test:gee`, `npm run test:sentinel-toggle`, and `npm audit --omit=dev`.

## 2026-12-08 — Catalog footprint checks

- The static gallery renderer pins Shapely 2.1.2 in the README setup. Polygon intersections preserve Catalog footprint geometry, including slanted edges, instead of using the envelope around a tile. The calculation uses the CRS84 rectangle of the output raster.
- The repository root Python test commands work in an environment with these README dependencies installed. No PYTHONPATH is needed.
