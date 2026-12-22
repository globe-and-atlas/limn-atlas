# Scoring an overlay against a reference map

Established 2026-12-17 with `execution/score_reference_maps.py` (MEPSI, CCTTI).

## Sources that need no account
- Sentinel-2 L2A: Earth Search STAC (`https://earth-search.aws.element84.com/v1`), COGs read with `AWS_NO_SIGN_REQUEST=YES`.
- JRC Global Surface Water (1984–2020): Planetary Computer STAC collection `jrc-gsw`. Sign each asset href by appending the anonymous token from `https://planetarycomputer.microsoft.com/api/sas/v1/token/jrc-gsw`. Occurrence nodata is 255.
- ESA WorldCover 2020–2021: Planetary Computer `esa-worldcover` (same signing).
- USDA Cropland Data Layer: Planetary Computer `usda-cdl` stops at 2021. CropScape `GetCDLFile?year=YYYY&bbox=xmin,ymin,xmax,ymax` (EPSG:5070) covers 2022 and later, but its first TLS handshake often times out, so retry.
- Dynamic World needs Google Earth Engine. The `ee` package is not installed here and there is no authenticated account.

## Method
- Write the rules (sites, scene rule, classes, edge buffer, margin) to `docs/evidence/` before computing any score. Date any amendment and say what had been seen when it was made.
- Score the displayed value (after gates and clipping), because that is what readers see. Report the share left at exactly zero, because ties at zero cost AUC.
- Join tiles of one satellite pass. A 20 km frame often straddles two tiles.
- Check a class preview over True Color before trusting a score. It catches misregistration and a wrong class code.

## 2026-12-20 · Frozen scoring and component study

- Public offline checks use Python 3.13 and `requirements-replay.txt`. Follow `evidence/replay/README.md`. A fresh checkout is sufficient for these runs. Use `python3 execution/package_replay.py .tmp/disposable/atlas-replay/bundle.zip` for a minimal standalone archive. Its allowlist excludes historical archives. Do not refresh the manifest to silence a mismatch.
- Private originals in `evidence/originals-20261217/` contain 21 satellite arrays, 21 lossless previews, three USDA rasters and nine OSM responses. The separate `evidence/codex-2026-12-15/` holds the study archives. Never purge either with scratch. Run `python3 execution/preserve_research.py` for inventory verification. The one-time --capture option imports the original caches only. A public checkout does not include those caches.
- `python3 execution/score_reference_maps.py --inputs evidence/originals-20261217 --cache .tmp/disposable/atlas-replay/full` uses the exact archived inputs. Compare its reference-maps.csv with docs/evidence/reference-maps.csv. --cache alone tries the pinned tile IDs and historical OSM remotely with pystac-client. Source availability, processing and dynamic maps may change. --reselect in an empty directory is a new exploration. Never conflate this with historical recovery.
- Freeze new cases independently of the gallery. Preserve ordered tile IDs, projection, grid, decoded bands, label membership, source versions and licenses. Store masks directly on future runs. Retain the eligibility decision on excluded sites. Timestamp the rules separately before scoring new observations.
- `python3 execution/prepare_reference_replay.py` derives portable mask and band inputs from the private snapshot. The December 17 PNGs were fully invertible with the matching bands. An ambiguous pixel is a hard error. `execution/prepare_cross_site.py` uses the private fire archive and public COG windows. Public replay needs neither preparation step.
- In the Execution Loop review the disproof test is whether a fresh, credential-free process can reproduce the frozen published scores without the original workspace. Reproduction does not establish independent validation. A second human or unfamiliar lab has yet to assess usability.

## 2026-12-20 · CCTTI transfer

- For the local 12-location study see docs/evidence/cctti-transfer/README.md. Run `python3 execution/cctti_transfer.py score --out .tmp/disposable/cctti-replay` with the pinned replay packages. The three earlier development controls must match. The 23 compact NPZ inputs are separate from the original experiment package.
- Full arrays and original CropScape clips are private in evidence/originals-cctti-20261220/. Verify with `(cd evidence/originals-cctti-20261220 && shasum -a 256 -c SHA256SUMS)`. Never add those to Git. The 72 files include one scene exclusion record.
- For new acquisition experiments use an isolated copy. Run the script's `scene`, `cdl` and `prepare` actions with the same empty-at-start `--cache` directory. Then run `recheck-exclusions` before `score`. Acquisition requires pystac-client (tested 0.9.0). Preparation and exclusion checks write to the study paths. Live catalog or USDA changes can change these files. Never use that procedure to overwrite a frozen result.
- Request an audit list from `pick_scene` when recording frame exclusions. It retains fractions and tile IDs even when no pass qualifies. The 2022 Oregon second check reproduced the exclusion. Preserve the originally observed exclusion separately from the later pass breakdown.

## 2026-12-20 · Predicting conditions

- See docs/evidence/cctti-conditions/replay.md. Use `python3 execution/cctti_conditions.py score --out .tmp/disposable/cctti-condition-replay` for offline scoring. The prior 23 images set the cutoff. Do not compute decisions on pixels chosen using crop labels. Archive full-scene subsamples first. Repeated years must travel together through the location bootstrap.
- Local private originals in evidence/originals-conditions-20261220/ include Sentinel arrays, annual CropScape clips and the 2021 native mosaics. Verify with `(cd evidence/originals-conditions-20261220 && shasum -a 256 -c SHA256SUMS)`. The public-sized replay inputs are separate. Only the latter belong in source control.
- For research acquisition in a separate checkout, the scene and cdl actions accept a cache. The predict action uses the retained previous full frames and refuses to overwrite a freeze. For 2021 use `python3 execution/cctti_cdl_mirror.py --cache .tmp/disposable/cctti-new --year 2021` if CropScape times out. The prepare step prefers native.npz in 2021. It regenerates the field inputs. Check projected grid digests against crop-sources.json before accepting a re-acquisition. The offline score command performs that check.
- ISRIC surface clay uses 80 × 80 UTM sample centers per frame and a 50% coverage minimum. `python3 execution/cctti_clay.py` verifies inputs without downloads. Only use --fetch with a separate --folder to investigate a new source version.

## 2026-12-20 · Simplified CCTTI, SAVI and MSAVI2

- The protocol at 550f1a9 defines 24 held-out locations for two springs. For offline replay use `python3 execution/cctti_rivals.py score --out .tmp/disposable/cctti-rivals-replay` and the pinned requirements. This reproduces the paired scores, bootstrap summary and chart. Use `python3 -m unittest discover -s tests -p 'test_cctti_r*.py'` to check them. The Atlas variants use 0.001 in ratio denominators. SAVI uses 0.5 and MSAVI2 uses the square root. Use reflectances throughout.
- For a new acquisition use a separate checkout with pystac-client. Run `scene`, `cdl`, then `prepare` in place of `score`, specifying the same fresh study folder with `--cache` for each action. Resume a retrieval by repeating its action. Preparation regenerates the study inputs and manifest. Check sensor processing and masks before accepting a new capture. The coastal Cambridge direct deliveries verify the Planetary Computer source. Only the latter enters the analysis.
- Keep the full arrays, audit records and source mosaics local in ignored evidence/originals-rivals-20261220/. Verify with `(cd evidence/originals-rivals-20261220 && shasum -a 256 -c SHA256SUMS)`. Derived arrays for offline scoring belong in evidence/cctti-rivals/.

## 2026-12-20 · CCTTI prediction and crop comparisons

- Use `python3 execution/cctti_predict.py score --out .tmp/disposable/cctti-predict-replay` with the existing pinned packages. See docs/evidence/cctti-predict/replay.md. The score step verifies both prediction files, the archive data, the earlier scores and the history assignments. It regenerates five outputs including the exploratory wheat screen.
- For a new capture use a separate checkout. The scene and cdl actions use a common --cache folder. The archive and return locks refuse overwrites. Historical retrieval uses history-scene and history-cdl with the same folder. After checking predictions, prepare and history-prepare write derived arrays. Keep the 66 original captures in ignored evidence/originals-predict-20261220/. Verify with `(cd evidence/originals-predict-20261220 && shasum -a 256 -c SHA256SUMS)`.
- Check the soil contribution against NDVI separately from the total gain against soil-adjusted indices. A win over both standards can still rank fields below chance. Restriction to a crop pair after seeing labels is exploratory. Keep any future test of winter versus spring wheat geographically separate from the observations in wheat.csv.

## 2026-12-20 · Multi-date Québec wheat comparison

- See docs/evidence/wheat-blind/replay.md. With the pinned replay environment, run `python3 -B execution/wheat_blind.py replay` before `python3 -B execution/wheat_score.py --out .tmp/disposable/wheat-blind-replay`. Repeat with `python3 -B execution/wheat_sensitivity.py --out .tmp/disposable/wheat-blind-replay` for the separate exploratory field-omission exercise. Compare the three CSVs, summary and chart. The 11 study-specific regression tests are in tests/test_wheat_blind.py.
- For another blinded run, freeze the field roster and answer digest before searching for images. The optical step takes pseudonymous fields and point offsets. Commit median predictions and masks before joining the answer file. Use the intersection of valid centers across dates, check field attrition by class, and resample entire sites with dates together. Preserve failed windows and reject any silent substitutions. Keep full captures in an ignored archive and test the compact replay before cleaning scratch.
- FADQ BDPPAD field declarations identify annual wheat type independently of the Sentinel scores. They cannot establish sowing or emergence date. Separate field-level effects from changes in rankings against a different formula. To investigate Q06 again, preselect another season and matched sites before inspecting images. Retain NDVI even when the scientific question concerns soil effects.

## 2026-12-20 · Q06 repeat and mapped soil

- From the repository root run `python3 -B execution/q06_predict.py replay`, `python3 -B execution/q06_score.py --out .tmp/disposable/q06-replay` and `python3 -B execution/q06_wins.py --out .tmp/disposable/q06-replay`. Check the nine outputs described in docs/evidence/q06/replay.md. Keep field-only April forecasts separate from the whole-frame score. Use year-specific keys and unchanged center membership within each matched comparison.
- FADQ 2022 uses lowercase v03 in the ZIP URL. Test release digest and archive CRC before import. IRDA series labels require both sheets and a majority of original parcel centers. The archived layers and adapted series are CC BY-NC 4.0. Preserve attribution and keep the analysis separate from commercial use.
- Before crediting a soil difference, check remaining NDVI errors in each stratum and whether the same ground is present in the next year. An SCL 4 fraction measures satellite classification. To test emergence directly seek field observations near the acquisition dates.

## 2026-12-20 · Two-date wheat replay

- Use `python3 -B execution/two_date.py replay` for the masked check, then `python3 -B execution/two_date_score.py --out .tmp/disposable/two-date-replay` and `python3 -B execution/two_date_influence.py --out .tmp/disposable/two-date-replay`. See docs/evidence/two-date/replay.md for the five expected outputs. The common wheat reader defaults still reproduce the 2021 study.
- Apply the earlier multiplier to later NDVI at the same center before taking parcel medians. Hold the two-date pixel intersection fixed even in the single-date benchmarks. Separate the per-site maximum with hindsight from the best method used throughout. Include an equal-weight mean of both NDVIs to isolate the specific formula benefit.
- The earlier frame may already separate the field groups. Report the change against later NDVI alongside the strongest early control and the number of sites where the practical margin was attainable. Recompute leaders at each omission when checking sensitivity.

## 2026-12-20 · Choosing a spring date

- Refit the prior-site model and confirm actual date selections with `python3 -B execution/wheat_timing.py replay`. Use `python3 -B execution/wheat_timing_score.py --out .tmp/disposable/timing-replay` to regenerate fields.csv, scores.csv, summary.json and dates.svg. The input credits and private source reconstruction steps are in docs/evidence/wheat-timing/replay.md.
- Fix target days before retrieving site imagery. Lock actual image choices before joining field codes. Compare a common set of centers across qualifying passes. Record the number of different picks as well as their mean scores. Calendar targets that all map to the same images cannot identify a unique optimum.
- Keep a central fixed target alongside a fitted calendar control. Here the April 19 fit always selected the earliest pass, while May 12 kept the typical weather target without varying by location. A later test should hold out a full season and consider more clear observations around mid-May.

## 2026-12-20 · Water recommendations

Open docs/water.html with a file URL. The gallery links to it. Run `python3 -B execution/build_water.py --out .tmp/disposable/water-rebuild` for the nine classification previews and data.js. Compare to docs/water/. The original MEPSI replay samples omit SWIR. evidence/water adds masked B11 in the same order and hashes. Only the initial import uses --capture evidence/originals-20261217 to recover B11 and the three true-color JPGs. Keep that archive private.
Use strict thresholds of zero for NDWI and MNDWI, one for WRI. Compute WRI sums in original integer units to preserve ties. The three priorities use equal scene weights, never pixel pooling. Recheck site dependence when increasing coverage. Run python3 -B -m unittest discover -s tests -p 'test_water.py' and node tests/test_water_browser.mjs.

## 2026-12-21 Water comparison

Run python3 -B execution/water_transfer.py and python3 -B execution/water_common.py with --out pointing to the same fresh scratch directory. Compare 108 overlays plus data.js with docs/water/seasons and scores.csv, summary.json and common.json with docs/evidence/water-seasons. Keep pilot frames separate. Resample sites as whole units. Inspect high AUC paired with low recall before interpreting a threshold as transferable. See Puno W06-Q1.

## 2026-12-21 Adaptive water

Use python3 -B execution/score_water_adaptive.py --out .tmp/disposable/adaptive-replay from the root. Compare scores.csv and summary.json to docs/evidence/water-adaptive/. Histograms must include valid class-zero pixels. The earlier seasonal samples dropped these, so the Puno diagnostic required its private raw grid. W06-Q1 in the new roster is Kivu. Use Peru-Q1 for the old Puno image.

## 2026-12-21 Water failure selector

For blind studies, separate imagery and labels as in execution/water_choice.py. Commit predictions before retrieving JRC. Replay via python3 -B execution/score_water_choice.py --out .tmp/disposable/choice-replay and compare scores.csv plus summary.json to docs/evidence/water-choice/. In predictions.json closer is the favored method. In scores.csv primary is the method called a failure, or abstain. Joint failures count against exclusive diagnosis.

## 2026-12-21 Direct SCL benchmark

Run python3 -B execution/score_water_scl.py --out .tmp/disposable/scl-replay and compare scores.csv and summary.json to docs/evidence/water-scl/. Shared water_choice helpers accept study-specific output paths and roster. SCL 6 is the direct water mask on valid pixels. Keep the pass change versus direct SCL separate from the increment versus fixed NDWI, even when ranking is correct.

## 2026-12-21 Water warning study

Replay score_water_warning.py, render_water_warning.py and water_warning_sensitivity.py as listed in docs/evidence/water-warning/README.md. Preserve separation of the post hoc unconditional control. Legacy Earth Search JP2 paths are read anonymously at the exact public object key with Rasterio JP2OpenJPEG. For diagnostic comparisons use the continuous score specific to each rule for AUROC.

## 2026-12-21 Same-day DEA reference

Use the commands in docs/evidence/water-date/README.md. Keep acquisition separate from scoring. DEA STAC timestamps are UTC, so Australian morning overpasses can straddle midnight UTC. Use exact timestamps and check local date. Score only 128 (clear wet) and 0 (clear dry), leaving 1 as no data. Catalog intersection alone did not guarantee scene coverage. Nine frames returned only no data. Keep coverage and exclusion logs. No replacement after reference access.

## 2026-12-21 — Trace water deletion through processing

Follow docs/evidence/water-loss/README.md for both offline replays. Compare identical final lost cells across native L1C, signed L2A, floored native archive and delivered 20 m grids. Exclude native no-data before offsets. Verify product time and scale per band. Keep the Sentinel interior predictor separate from the Landsat shoreline exclusion. Separate years if development and evaluation scenes share passes.
