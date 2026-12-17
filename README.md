# Limn Atlas

A browser-based registry and rendering surface for **91 proposed environmental remote-sensing index specifications** across twelve domains, organized into 24 capability families.

Atlas is not a detector catalogue. It is a **hypothesis registry**: every record states what it actually computes, what it cannot establish, how mature the implementation is, and what evidence would be required to promote it. Records that fail, get superseded, or are retired stay visible rather than disappearing.

Atlas is published as a preprint — *The Global Spectral Index Atlas (GSIA)*, [current version 3](https://doi.org/10.22541/essoar.15004217/v3). This repository includes the [static gallery](docs/index.html) and a viewer you can run locally. Registry source and the machine-readable supplement live at [globe-and-atlas/remote-sensing-research](https://github.com/globe-and-atlas/remote-sensing-research).

**Live formula overlays require the Sentinel WMS switch.** The default Earth Engine view shows True Color context for every entry. When Sentinel WMS is armed, 18 of the 91 records can execute a per-index evalscript; the remaining 73 are documented as non-live or specified concepts. CI runs the static band-declaration and output-shape audit on pushes and pull requests and fails if the audit flags a script.

---

## What an Atlas output means

Three statements must be kept distinct, and the interface is built around that separation:

1. **Direct observation** — what the input product and formula actually calculate: a reflectance ratio, a band-index value, a backscatter difference.
2. **Proxy interpretation** — the physical condition hypothesized to influence that calculation: canopy dryness, suspended material, surface change.
3. **Environmental inference** — the target condition a user may want: toxicity, pollutant attribution, structural failure, pH, carbon stock.

Most records connect 1 and 2 through physical reasoning. **The step from 2 to 3 is generally uncalibrated and untested.** A colored overlay is not a concentration map, a causal diagnosis, or a regulatory finding.

The info panel pairs **Observable**, which includes the limits of inference, with **Intended use**.

**No record has completed independent validation.** All 91 read `Not independently evaluated (below V1)`.

---

## What it does

- **Renders 15 Sentinel-2 overlays and 1 Sentinel-5P overlay**, with per-record evalscripts and 10 distinct shared domain palettes across the 16 live records. The Sentinel-5P layer, SACI, uses the TROPOMI UV Absorbing Aerosol Index.
- **Separates proposed from implemented formulas** — where a record's concept requires terrain, rainfall, time series, or a sensor the live layer does not read, the interface says so instead of implying the full method runs
- **Organizes by capability family**, so algebraic variants, supporting components, and future workflows are not presented as 91 independent inventions
- **Publishes authorship and priority per record** — explicit claims where they exist, and the registry-wide "priority not established" default elsewhere
- **Provides sources for 55 of 91 records**, including all 16 live records and 39 of 75 non-live records. The bookmark map includes 90 source-reviewed event references across 18 records and distinguishes the imagery search window from the event date.
- **Demonstrates three Sentinel-1 and two Sentinel-5P products** (S1-OWF, S1-URB, S1-VVS, S5P-NO2, S5P-SO2), deliberately excluded from the 91 because they demonstrate sensor access rather than propose a formulation

---

## Registry structure

### Implementation maturity

| Code | State | Count | Meaning |
|---|---|---:|---|
| M3 | Demonstrated | 16 | Renders live; reviewed example with date, location, provenance |
| M2 | Executable | 37 | Entry-specific code runs, but is not exposed as a live layer |
| M1 | Specified / retired | 38 | Documented research object or retired formula; not a live calculation |
| V1 | Independently evaluated | 0 | Requires labels, hard negatives, holdouts, uncertainty, baselines |
| V2 | Externally replicated | 0 | Independent data or team reproduces useful performance |

**M3 does not imply accuracy.** A record can regress if a dependency becomes unavailable.

### Evidence level

Each live record also carries an evidence level from the 2026-12-15 review. MEPSI and TFIDI were withdrawn on 2026-12-17 after reference-map tests. It is separate from display QC, which only says whether an overlay is easy to see.

| Level | Count | Meaning |
|---|---:|---|
| Cross-site tested | 2 | Compared with outside measurements at several places: BH-DFSI and CD-UAI |
| Demonstrated | 6 | Follows a surface visible in True Color; nothing measured |
| Experimental | 8 | Responds, but what it responds to is unresolved |

No level reaches V1. Simpler standard methods did as well or better overall on both cross-site records. The tables are in [`docs/evidence/`](docs/evidence/README.md).

### Method roles

Each record carries exactly one role, so redundancy is inspectable rather than hidden:

| Role | Count | Meaning |
|---|---:|---|
| Primary | 15 | Clearest current representative of its family — not a validated winner |
| Variant | 10 | Alternate formulation or target interpretation in the same family |
| Component | 12 | Useful context or input; weak as a standalone decision product |
| Reference | 1 | Established sensor product retained for interpretation |
| Research model | 51 | Requires retrieval, calibration, temporal, spatial, or fusion operations not implemented |
| Retired | 2 | Preserved for traceability, removed from live scientific use |

### Contribution class

Neutral descriptors that **do not assert scientific priority**: **C1** proposed formulation (68), **C2** adapted formalization (22), **C3** sensor-enabled implementation concept (1). All carry `Provisional; entry-level prior-art review pending`.

Targeted prior-art review found related earlier work in several domains, so catalogue-wide "first formula" claims are not made.

### Domain coverage

| Domain | Records | Live (M3) |
|---|---:|---:|
| Wildfire & Post-Fire | 7 | 3 |
| Water Quality & Freshwater | 11 | 2 |
| Marine & Coastal | 10 | 2 |
| Agriculture & Food | 7 | 4 |
| Mining & Industrial | 8 | 0 |
| Urban & Infrastructure | 8 | 3 |
| Permafrost & Arctic | 7 | 3 |
| Tropical Forest | 6 | 0 |
| Dryland & Arid | 6 | 0 |
| Wetland & Peatland | 6 | 1 |
| Hyperspectral-Enabled | 8 | 0 |
| Cross-Sensor Fusion | 7 | 0 |
| **Total** | **91** | **18** |

Hyperspectral and fusion domains have no live layers by design — they specify workflows requiring EMIT, EnMAP, PACE, InSAR, or NISAR that a single-scene Sentinel-2 evalscript cannot perform.

---

## Formula schema v2

The distinction that makes the registry honest:

| Field | Meaning |
|---|---|
| `proposedFormula` | The full method, including sensors and operators not yet implemented |
| `implementedFormula` | Documented live calculation, including gates, coefficients, thresholds, and documented display gains |
| `formulaStatus` | Live screening proxy / Executable but non-live / Not implemented / Rebuild required |
| `requiredInputs` | What the **live** layer needs — not the aspiration |
| `temporalOperator` / `spatialOperator` | Single-scene and per-pixel unless stated |
| `units`, `calibrationStatus`, `validationStatus` | Uncalibrated dimensionless screening score, below V1 |

`FORMULA_V2_OVERRIDES` in `src/atlas-indices.js` carries the corrections. Where a record's name or description once implied more than the code does, the override supplies honest text and the original stays in `legacyFormula` for traceability.

Every live Sentinel-2 formula runs after the clear-pixel mask (CLM 0 and SCL 4, 5, or 6). The retained, non-live SABSI script also allows SCL 11. The v4 correction records previously omitted display gains for `bhdfsi`, `csrc`, `smpdi`, `kcdsi`, `cctti`, `pcei`, `pdcsi`, and `lisi`. The archived v4.2 `owsi` script uses a display ramp from 1.18 to 1.40. In v4.3 the record is context-only.

A worked example — a dryland index advertised an `NDTI > −0.2` term that was never implemented, because NDTI needs a band the script never loaded:

```javascript
dlpehi: {
  name: 'Sparse-Vegetation and Bare-Soil Dryland Context',
  implementedFormula: 'I[0.05<NDVI<0.35] × I[−0.3<NDWI<0.1] × max(0, BSI + 0.1) × 5',
  proposedFormula: 'Oviposition-habitat model combining soil moisture, sparse-vegetation
                    cover, and soil texture with a rainfall gate (e.g. GPM) and validated
                    against ground locust survey records',
  requiredInputs: ['Sentinel-2 L2A'],
}
```

---

## Running it

1. Run `npm install` and copy `.env.example` to `.env`.
2. Create a [Copernicus Data Space Ecosystem account](https://dataspace.copernicus.eu/).
3. In the Sentinel Hub Dashboard, open **User Settings → OAuth clients** and create a client. Save the ID and secret as `CDSE_CLIENT_ID` and `CDSE_CLIENT_SECRET` in your local `.env`. These power the acquisition-date lookup and the gallery renderer. [OAuth instructions](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/Overview/Authentication.html)
4. In the Dashboard's **Configuration Utility**, create a configuration from the Simple WMS template. Add a layer with ID `SENTINEL-2-L2A`, choose Sentinel-2 L2A as the data source, and verify that the layer accepts evalscripts requesting SCL and CLM. Set `SH_WMS_URL` to the instance's full WMS endpoint. [WMS configuration instructions](https://documentation.dataspace.copernicus.eu/APIs/SentinelHub/OGC.html)
5. Run `npm start`, open `http://127.0.0.1:4177/atlas.html`, and switch Sentinel on for live formula overlays. The server keeps the OAuth secret and token out of browser responses. Keep service-account JSON, private keys, and tokens out of Git.

The default Earth Engine True Color view also uses a service account. See `readServiceAccount()` in `server/gee_tile_server.mjs` for the accepted environment variables.

### Regenerate the static gallery

```bash
python3 -m pip install python-dotenv requests Pillow Shapely==2.1.2
python3 execution/render_demo_gallery.py --dry-run
python3 execution/render_demo_gallery.py
python3 execution/render_demo_gallery.py --failed
```

The `--failed` run writes `docs/failed.json` for the [What failed](https://globe-and-atlas.github.io/limn-atlas/failed.html) page. It renders one frame for each of the seventeen records withdrawn from the live set, using the retained script, to show what the script lit in place of its target.

Run from the repository root with Node installed. Dry-run lists the selected extents without Shapely or CDSE credentials. Full renders use Shapely for footprint intersections and CDSE OAuth values from `.env`. Catalog supplies the product ID and acquisition time. The renderer requires both Process API responses to report the same Sentinel-2 L2A tiles before saving the pair. When no single tile covers 90% of a frame, it joins adjacent tiles from one satellite pass and the card lists every product. It never mixes passes. Process sometimes returns no tiles for a scene Catalog has just listed, so each request is retried. `--only key,key` renders the named records and keeps the others. `--candidates DIR` renders every live Sentinel-2 record into a scratch directory for visual review and leaves `docs/` alone. The search uses each bookmark's 15-day window, with a 30% tile cloud-cover ceiling. Among scenes that cover 90% of the frame, the one with the lowest tile cloud cover is used. An overlay is saved only when a second request returns identical bytes. Per-card limits are part of the gallery selection, and the manifest records the SHA-256 of the unmodified registry evalscript.

The renderer reselects within each existing bookmark window. It ranks Catalog footprints by bbox coverage, then by cloud cover and product ID. A scene must cover at least 90% of the bbox in Catalog. At least 90% of the rendered True Color pixels must also be non-transparent. The manifest records exclusions, the best available Catalog coverage, and measured True Color coverage wherever a frame was rendered. Review regenerated image pairs before publishing.

Serve `docs/` with `python3 -m http.server --directory docs 8080` to preview the static page.

---

## Bookmarks and evidence

Each record links to reviewed incident or domain sources. Two things are deliberately **not** conflated:

- **`eventDate`** — when the documented incident occurred
- **`date`** — the end of the Sentinel-2 **search window**, never an acquisition timestamp

Of 90 source-reviewed event references, 21 predate Sentinel-2A's launch (2015-06-23) — the earliest by seventeen years. Those carry `date: null` and `sentinelObservable: false`: the site stays inspectable, the event does not. Nine more falling before the dense L2A archive are flagged `sparse`.

An event source establishes that something happened in a place and period. It **cannot** establish pixel labels, causal correspondence, absence of confounders, or detector accuracy. Display QC measures visibility, brightness, and coverage — those are rendering properties, not true-positive rates.

---

## Key files

```text
atlas.html                    # App entry point (no build step)
src/
  atlas-indices.js            # 91 records, evalscripts, FORMULA_V2_OVERRIDES, reconcileAtlasIndex()
  atlas-app.js                # Map, info panel, capability navigation, authorship rendering
  atlas-evidence.js           # Evidence packs and citation-counting rules
  atlas-verification.js       # Verification tiers
  atlas-sar-demos.js          # Three Sentinel-1 demonstrations
  atlas-s5p-demos.js          # Two Sentinel-5P demonstrations
  authorshipClaims.js         # Per-record claim / doNotClaim / why
  verifiedBookmarks.js        # Source-reviewed event references
  sentinel-catalog.js         # First-party scene-date client
server/gee_tile_server.mjs    # Google Earth Engine tile server (true-color rendering)
server/catalog_dates.mjs      # Server-side CDSE OAuth and scene-date search
execution/
  audit_atlas_evalscripts.py            # Band-declaration and output-shape audit
  audit_atlas_evidence.py               # Evidence-pack source coverage
  qc_atlas_bookmarks.py                 # WMS pixel QC (--keys for targeted re-runs)
  qc_atlas_candidate_bookmarks.py       # Candidate bookmark screening
  capture_atlas_articles.py             # Article-lead capture workflow
  enrich_atlas_indices.py               # Registry enrichment tooling
  reconcile_preprint_supplement.py      # Registry vs published supplement (needs a
                                         # sibling checkout of remote-sensing-research)
  generate_preprint_supplement.py       # Regenerate the supplement CSV
```

---

## Tests

```bash
npm test                                        # registry, formulas, dates, catalog, cloud masks
node tests/test_atlas_capability_families.mjs   # Family membership, method-role counts, no orphans
node tests/test_atlas_formula_v2.mjs            # v2 schema, retirement rules, live-formula reconciliation
node tests/test_atlas_gee_smoke.mjs             # GEE provider smoke test
node tests/test_atlas_sentinel_toggle.mjs       # Sentinel Hub WMS toggle
node tests/test_atlas_lfmpi.mjs                 # Water rejection and live-vegetation gate
node tests/test_atlas_smpdi.mjs                 # Floating-material gates
node tests/test_verified_bookmark_dates.mjs     # No bookmark offers a pre-Sentinel-2 date
node tests/test_atlas_catalog_service.mjs       # Server-side token and catalog pagination
node tests/test_atlas_cloud_mask.mjs            # Optical cloud rejection and S5P isolation

python3 execution/audit_atlas_evalscripts.py    # Must report 18 audited, 0 flagged
```

The static audit flags Sentinel-2 band references such as `sample.Bxx` when the script omits the band from `setup()`. An undeclared input can silently corrupt the calculation.

---

## Citing

- **Preprint:** *The Global Spectral Index Atlas*, version 3 — [ESS Open Archive](https://doi.org/10.22541/essoar.15004217/v3)
- **Registry source and supplement:** [globe-and-atlas/remote-sensing-research](https://github.com/globe-and-atlas/remote-sensing-research)
- **Current viewer supplement:** GSIA v4.7 dated 2026-12-15. It withdraws MHSSP, LRD-VSI, LFGVI and RRFI from the live set and corrects the SACI wording. Eleven v4.5 demotions stand (TDR-ASI, CBSDI, FCLI, IPVSI, WDPTZI, EPDI, TPERI, SMPDI, SABSI, LISI and DLPEHI). KCDSI stays live, classed as experimental. Renamed records retain their exact preprint v3 names as aliases.
- **Current implementation snapshot:** this repository, at the latest `demo-v*` tag; cite the tag and its commit hash.
- **Historical audit snapshot:** tag `gsia-v3-audit` (`dd12f3c`, 2026-07-25) predates the 2026-10-25 scientific QC and server-side credential security fix.

Counts are properties of a versioned snapshot, not permanent properties of the project. Check drift with `reconcile_preprint_supplement.py` (needs a sibling checkout of `remote-sensing-research`) before citing a specific figure.

---

## Contributing corrections

The registry is designed to be corrected. Useful contributions include: a record whose `implementedFormula` does not match its evalscript; a stated input the code never samples; a physical rationale that misattributes a spectral feature; prior art that should change a contribution class; or a confounder that should be documented.

Corrections are recorded, not quietly applied — see the preprint's version history for the correction pathway in practice. A registry that records its own failures is doing its job.

## License

MIT — see `LICENSE`.
