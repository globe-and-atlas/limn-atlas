# Session Log

## 2026-12-21 — Consolidate Atlas
Agent: OpenAI Codex
Goal: close research expansion, finish guide, draft Globe & Atlas case study.
Status: research expansion closed. Guide and gallery updated locally. npm, 30 water tests, HTTP and file browser checks at 390 and 1280 passed. Fresh review corrections applied. Temporary previews removed.
Handoff: editorial/globe-and-atlas-limn.md is a private first-person draft outside docs. Confirm voice and public links before publication. No changes to raw inputs, findings or live site. This supersedes suggestions below to expand the trials.
S.D.G.: Gives map readers a clear starting point and the evidence to question it.
Feynman gap: No field validation. The draft and guide have not been published.

## 2026-12-21 — Predict water loss
Agent: OpenAI Codex
Goal: diagnose Derwent and St Georges losses and test advance warnings.
Status: 9ba6499 frozen before new search. aa3b802 sealed 47 forecasts before DEA reference retrieval. Both original L1C and L2A acquisitions recovered. Temporal replication f31f9eb and 1c182a8 sealed 42 forecasts. Independent checks matched. 178 tests passed. Eight replay outputs matched bytewise. Alignment reviewed. Local only.
Handoff: docs/evidence/water-loss/README.md. Removed duplicate grids and inspected captures. Retain evidence/originals-water-loss-20261221/ (206 MiB private) for acquisition audits. The archived minimum explains most Derwent losses. St Georges mostly failed earlier. Dark warning caught 3/4 then 3/6. Freeze the distance-only comparator as primary on fresh sites before considering use.
S.D.G.: Helps water mappers recognize when a correction could erase mapped water.
Feynman gap: What drove the low signed surface values, and will the distance warning transfer outside southern Australia?

## 2026-12-21 — Matched water
Agent: OpenAI Codex
Goal: compare SCL and both corrections with Landsat DEA water within one hour.
Status: Local only. Protocol fcd8c97 and predictions 74bf37f. 30 eligible pairs at 19 sites. Neither correction cleared the criteria. Independent raw-grid check matched. 174 tests passed, three replay files identical. Previews reviewed, scratch duplicates removed.
Handoff: docs/evidence/water-date/README.md and evidence/originals-water-date-20261221/ (123 MiB, private). Only two warnings scored. Site-weighted pass gain for unconditional removal was zero with the 40 m buffer.
S.D.G.: Helps mapmakers avoid discarding water that a second satellite also detected.
Feynman gap: Did the lost pixels represent actual water at Derwent and St Georges Basin? A separate optical classifier cannot settle that.

## 2026-12-21 — Predict SCL failures
Agent: OpenAI Codex
Goal: predict when the supplied SCL water mask fails on fresh sites.
Status: Local only. Protocol fe0d2a9, predictions 99f50e5. 28/35 failures caught, seven false warnings. Conditional removal improved 49 to 69 passes. Unconditional removal 75, post hoc. Independent raw-grid review confirmed results including corrected component AUROCs. Alignment and chart checked, four outputs byte-matched. Scratch duplicates removed.
Handoff: docs/evidence/water-warning/README.md and private evidence/originals-water-warning-20261221/. No deployment.
S.D.G.: Helps map users prioritize images likely to flag historically dry land as water.
Feynman gap: Does unconditional removal still help when reference labels reflect the actual date?

## 2026-12-21 — Direct SCL benchmark
Agent: OpenAI Codex
Goal: measure added value over SCL on fresh sites.
Status: Local. Protocol 3370a88. Predictions f3a6374 before JRC. Direct SCL passed 67/71, selector 66/71. Higher balanced accuracy on 8/8 flagged index comparisons. Independent review confirmed counts and intervals. 164 Python tests passed. Both replays byte-identical. Checked reference alignment, removed scratch copies.
Handoff: docs/evidence/water-scl/README.md. Private originals in evidence/originals-water-scl-20261221/. No deployment.
S.D.G.: Gives water mappers a tested reason to start with the supplied Sentinel-2 classification.
Feynman gap: SCL failed only at Manzala. Can we identify errors at new sites before switching away from SCL?

## 2026-12-21 — Water failure prediction
Agent: OpenAI Codex
Goal: identify NDWI or MNDWI failures from new imagery before reference access.
Status: Local only. Protocol fad421e, forecasts aac1ec4 before references. Four of eight calls diagnosed the sole failure. Three rescues, zero lost passes. No deployment. Fresh review confirmed 62 scenes. Offline replay byte-identical. 160 Python tests passed. Scratch duplicates removed.
Handoff: docs/evidence/water-choice/README.md and private evidence/originals-water-choice-20261221/. The 8/8 higher balanced accuracy preference is post hoc, with four Dal Lake images.
S.D.G.: Helps water mappers tell a preference between maps from evidence that a map passes.
Feynman gap: Can a new sample confirm the ranking and detect when both indices fail together?

## 2026-12-21 — Adaptive water
Agent: OpenAI Codex
Goal: test Peru rescue separately from generalization.
Status: Local only. Protocol 2a2a48c, scoring ffcc3ec. Ten new sites × four quarters. Adaptive NDWI lost 2.11 points balanced accuracy. Independent verification matched 287 rows. Replay matched byte for byte. 155 Python tests passed. Duplicate scratch removed.
Handoff: docs/evidence/water-adaptive/README.md. Private acquisition in evidence/originals-water-adaptive-20261221/. Keep guide defaults unchanged.
S.D.G.: Helps water mappers avoid accepting a dramatic recall gain that floods the map with false positives.
Feynman gap: Can image-only disagreement identify which fixed index failed before inspecting reference labels?

## 2026-12-21 — Water transfer
Agent: OpenAI Codex
Goal: test the three water recommendations outside the pilot.
Status: Local guide at docs/water.html. Protocol fc7f0a9. Nine sites qualified in four quarters. Hyderabad failed the class minimum. The original NDWI AUC lead repeated. No robust lead. Independent raw-grid check matched 108 scores and masks. Offline replay matched 112 files. Browser checks passed at 390 and 1280 px. Scratch duplicates removed.
Handoff: docs/evidence/water-seasons/README.md. Private grids in evidence/originals-water-seasons-20261221/.
S.D.G.: Helps mapmakers see how local cutoffs change which water pixels they miss.
Feynman gap: February at Puno changed the recall lead. We lack date-matched labels to explain why.

## 2026-12-20 — Water recommendation prototype
Agent: OpenAI Codex
Goal: help users choose a method for persistent surface water.
Status: preserved locally in 3dc1355. Open docs/water.html directly or use the loopback preview on port 4319. No publication.
NDWI leads on mean AUC. WRI finds more mapped water at fixed thresholds. NDWI has fewer mean false alarms but loses that lead without Alaska. The archived JRC classes do not establish same-day extent.
Independent review checked the nine comparisons. Fixed 207 WRI cutoff ties using integer sums. Offline replay matched ten outputs. Three Python checks, npm test, 1280 and 390 Chrome runs passed. Direct file and preview slider and CSV verified. Only the marker remains under .tmp/disposable/water-guide/.

S.D.G.: Atlas readers can inspect the misses behind a water recommendation.
Feynman gap: Three selected landscapes cannot resolve transfer to new regions or flooding.

## 2026-12-20 — Predicting the observation date
Agent: OpenAI Codex
Handoff-from: OpenAI Codex
Handoff-type: continuation
Verdict: use mid-May as the next benchmark. Local spring temperature failed the predeclared switch test.
Goal: predict the best observation date for simplified CCTTI on new terrain.
Status: complete locally. No publication or gallery change.
- d0d6794 froze the 18-site roster, 22-site fit and forecast before retrieval. 99911a3 froze choices and field rankings before opening crop codes. Independent checks reproduced site selection, temperature targets and the archived-grid arithmetic for 4,914 scores and 86 AUCs.
- 989 fields across 17 eligible sites. Weather picked a best date at 9 (0.90274 mean AUC), earliest at 8 (0.89369), May 12 at 12 (0.91839). Only three disagreements between May 12 and weather. The hazy early image at D16 merits caution. The effect of removing D16 is documented in docs/evidence/wheat-timing/README.md.
- Reproduced four files byte for byte. 147 Python tests and five npm tests passed. Reused previous declaration ZIPs. Private evidence/originals-wheat-timing-20261220/ holds 88 verified captures (318.2 MiB). Removed 387,724,758 scratch bytes from .tmp/disposable/wheat-timing-20261220/. Only the cleanup marker remains.

S.D.G.: Atlas readers can choose a simple spring schedule and see where it fails.
Feynman gap: May 10–15 produced the same images. More clear dates in a future season are needed to resolve the peak or separate residual haze from emergence.

## 2026-12-20 — Two-date blind trial
Agent: OpenAI Codex
Handoff-from: OpenAI Codex
Handoff-type: continuation
Verdict: the earlier multiplier improved later NDVI on average but did not meet the switching rule.
Goal: compare the earlier soil multiplier applied to later NDVI with eight single-date controls at new wheat sites.
Status: complete locally. No live change, push or publication. See docs/evidence/two-date/README.md. Protocol 9b539eb preceded scene search, forecasts f049ed6 preceded the answer join. Independent reconstruction from eight FADQ releases matched all 16 sites and 120,123 original centers.
- 1,027 retained fields across 12 new sites. Average AUC 0.92240 against early simplified CCTTI 0.93739, later NDVI 0.90829 and the mean of both NDVIs 0.93150. T06 alone cleared both margins. Leave-one-field check retained 93 of 116 joint wins there. Both planned comparison intervals included zero.
- Independent archived-grid arithmetic matched 10,270 field values, 120 AUCs, bootstrap, chart and omission checks. Five saved outputs reproduced byte for byte. 135 Python tests and npm passed. Live catalog ordering and upstream raster warping were not independently repeated.
- Archived 32 capture records (200.1 MiB) in ignored evidence/originals-two-date-20261220/. Reused previous FADQ originals. Removed 244,078,532 bytes of verified duplicates and diagnostics from .tmp/disposable/two-date-20261220/. Only its cleanup marker remains.

S.D.G.: Atlas readers can compare a two-image calculation with the value of just using the early image.
Feynman gap: Date choice and field condition remain entangled. Each location contributed one season and seven of twelve qualifying sites came from 2026.

## 2026-12-20 — Q06 repeated springs
Agent: OpenAI Codex
Handoff-from: OpenAI Codex
Handoff-type: continuation
Verdict: inconclusive for recurrence and attribution. Keep NDVI as the default.
Goal: test repeatability of the 2021 Q06 signal and distinguish stable soil from changing crop conditions.
Status: complete locally, no push or live change. See docs/evidence/q06/README.md. The primary plan b2ff560 preceded the satellite search. Coverage gaps motivated paired windows 7308e38 and field-only April diagnostics 0f2bea8. Commit f5153ac sealed 698 main plus 66 supplementary field dates before joining the annual keys.
- The 2021 control matched. In seven other years only 2026 met the three-date and field-count criteria. No practical gains there. The May 7, 2020 gain over NDVI was +0.01212. A separate April 25, 2020 field screen gave +0.02796. Soil series comparisons had little room to improve and the implicated ground could not be followed across both years. A fixed earlier multiplier helped in 2020 and hurt in 2026. Keep the field-linked emergence question open.
- Independent computation from stored frames and rosters verified the predictions, 24 rows, matched dates, series, chart and winning-pair diagnostics. Nine replay outputs identical. 126 Python tests and npm passed. The independent calculation did not re-import source polygons.
- The 40 original inputs (1.23 GiB) are in ignored evidence/originals-q06-20261220/. Reused 2021 files in evidence/originals-wheat-20261220/. IRDA soil derivatives carry CC BY-NC 4.0. Removed 1,341,848,645 bytes of verified duplicates and diagnostics from .tmp/disposable/q06-years-20261220/, leaving the cleanup marker. The soil lookup also removed 1,099,675 bytes of interim source files.

S.D.G.: Atlas readers can see which spring observations add information beyond NDVI and how missing dates limit a practical claim.
Feynman gap: No dated emergence observations or repeated eligible winning parcels separate crop development from moisture, soil or management.

## 2026-12-20 — Independent wheat labels
Agent: OpenAI Codex
Handoff-from: OpenAI Codex
Handoff-type: continuation
Verdict: neither planned criterion passed. Keep NDVI as the reference.
Goal: test simplified CCTTI against three references at new sites over multiple spring dates using independent records.
Status: complete locally. No publication or live change. See docs/evidence/wheat-blind/README.md. Commit 17348b6 froze the plan and roster before scene search. FADQ 2021 client declarations provide wheat season and parcel boundaries. An independent reconstruction matched 715 fields and 76,547 centers at 11 sites, at least 656 km from the earlier locations.
- Commit c697047 sealed 1,816 prediction rows before opening the key. 29 of 33 windows qualified. Eight complete sites with 465 fields gave two wins in 24 comparisons, both Q06. The gain over NDVI was +0.00056 with an interval from −0.00395 to +0.00772. Exploratory single-field removal left 51/51 April wins and 49/51 May wins at Q06. Neither index ranked winter wheat above spring wheat reliably there in June.
- A separate AI reconstruction verified the full-scene inputs against sampled arrays, 6,796 field scores, 116 AUCs, intervals, figure and sensitivity table. All five outputs reproduced byte for byte. 113 Python tests and the npm suite passed. Live catalog order and upstream resampling were not independently repeated.
- Retained 34 verified originals (369.2 MiB) under ignored evidence/originals-wheat-20261220/. Removed 421,962,270 bytes of duplicates, reader and inspection outputs under .tmp/disposable/wheat-blind-20261220/. Only its cleanup marker remains.

S.D.G.: Atlas readers can compare three dates on the same declared fields and see exactly how much the soil term contributes.
Feynman gap: The declarations do not tell us when the crops emerged or whether the two Q06 wins recur in another season.

## 2026-12-20 — Can we predict the CCTTI advantage?
Agent: OpenAI Codex
Handoff-from: OpenAI Codex
Handoff-type: continuation
Verdict: pending
Goal: explain Conrad, Lewistown and Limon and evaluate a rule that could be used without crop labels.
Status: complete locally. No publication or live change. See docs/evidence/cctti-predict/README.md. The image rule c3e0a0c missed 13 wins in 69 archive cases and both wins on six returns. Frozen decisions 9495abc and ea56868 preceded their scores. Switching underperformed always using simplified CCTTI.
- Site history c39c100 predicted 5 wins in 8 vs 2 in 8 across 16 new images. The 653 km match explains two of the three extra wins. Among these seven wins over SAVI and MSAVI2 only Winner SD 2023 also beat NDVI by more than 0.01.
- Exploratory winter vs spring wheat result 4/29 over all three, confined to Conrad 2020 and Lewistown 2021–23. Independent AI calculations checked masks, scores and the main intervals. 102 Python and 5 JS tests passed. All five offline replay artifacts matched byte for byte.
- Kept 66 checksummed originals (261.5 MiB) in ignored evidence/originals-predict-20261220/. Removed 315,755,599 bytes of duplicates and diagnostics from .tmp/disposable/cctti-predict-20261220/, leaving the cleanup marker.

S.D.G.: Atlas readers can distinguish a gain from the soil term from a weak showing by the competing reference.
Feynman gap: Independently labeled wheat fields at new locations are needed to tell whether Lewistown's repeated advantage transfers.

## 2026-12-20 — Simplified CCTTI versus soil-adjusted standards
Agent: OpenAI Codex
Handoff-from: OpenAI Codex
Handoff-type: continuation
Verdict: pending
Goal: assess prior art and compare the threshold-free variant against SAVI and MSAVI2 at unseen locations.
Status: verified locally, no push or live formula change. The protocol commit 550f1a9 preceded acquisition. See docs/evidence/cctti-rivals/README.md and novelty.md. Prior art includes NDVIc and positive BSI. No independent exact match located. Priority remains open.
- 45 usable images across 24 new locations, 3 exclusions in 2020. Mean AUC differences +0.00429 vs SAVI and +0.00622 vs MSAVI2. Both 97.5% intervals included zero. Only Conrad 2020 and Lewistown 2021 beat both by more than 0.01. NDVI control +0.00265, descriptive. Retain experimental status.
- All 48 planned Planetary Computer grids were used. Both Cambridge study grids matched CropScape. A bounded reader reproduced the seven Conrad arrays before resuming stalled Earth Search reads. A separate AI calculation reproduced 270 AUCs, intervals and the chart. 94 Python tests and 5 JavaScript tests passed. Offline replay matched all three outputs byte for byte.
- Preserved 148 verified files (546 MiB) in ignored evidence/originals-rivals-20261220/. Removed 657,123,650 bytes of duplicates and checks from .tmp/disposable/cctti-rivals-20261220/, leaving the cleanup marker.

S.D.G.: Atlas readers can see how much the soil adjustment earns against two established alternatives at new locations.
Feynman gap: The two largest gains occurred in Montana in different springs. We cannot yet predict their return or confirm the actual crop cover on those dates.

## 2026-12-20 — CCTTI condition prediction
Agent: OpenAI Codex
Handoff-from: OpenAI Codex
Handoff-type: continuation
Verdict: pending
Goal: test whether soil and vegetation conditions predict when the adjustment helps.
Status: verified locally, no publication or change to displayed CCTTI. The protocol a25bfc7 and predictions a04444c precede evaluation. Ohio brightness concern recorded in 89d1b48. See docs/evidence/cctti-conditions/README.md.
- 46 eligible comparisons across 24 new locations in 2020–21. High-minus-low gain +0.00209 AUC, interval −0.00194 to +0.00587. Always adjusting beat the condition rule by 0.00122. Removing the flagged Ohio frame changes evidence for the group difference but leaves the strategy ranking unchanged.
- CropScape stalled after 35 deliveries. All 24 replacement 2021 grids came from the same USDA product on Planetary Computer. The 11 overlapping scoring grids were identical. Independent AI verification reproduced scores, intervals and chart. 78 Python tests and 5 JS tests passed.
- 166 checksummed files in ignored evidence/originals-conditions-20261220/ (591 MiB). Task scratch cleared, marker only.

S.D.G.: Atlas readers can check whether the extra soil term earns its place before choosing a formula.
Feynman gap: Annual crop labels and mapped clay cannot explain the cause of a gain or establish actual surface cover on the acquisition date.

## 2026-12-20 — CCTTI spatial transfer
Agent: OpenAI Codex
Handoff-from: OpenAI Codex
Handoff-type: continuation
Verdict: pending
Goal: test the exact soil-only branch on unseen locations versus NDVI.
Status: verified locally. c58d529 froze the protocol before acquisition. See docs/evidence/cctti-transfer/README.md for the figure, paired scores and offline replay. No push or change to the live formula.
- Spring 2022 mean AUC difference +0.00554, 2 practical wins in 11. Spring 2023 +0.00091, 0 in 12. Only the first interval clears zero. Keep NDVI as the default. Texas and Montana contributed 80% of the 2022 net improvement.
- Independent AI review reproduced 23 paired scores, checked the excluded Oregon passes and verified the figure. 58 Python tests with Shapely and 5 JS tests passed. Retained 72 verified files in ignored evidence/originals-cctti-20261220/ (277 MiB). Cleared duplicate scratch in .tmp/disposable/cctti-transfer-20261220/.

S.D.G.: Atlas readers can check the soil adjustment on unseen locations before deciding whether to adopt it.
Feynman gap: Annual crop labels cannot establish actual green cover or termination on the acquisition date.

## 2026-12-20 — Preserve and replay Atlas evidence
Agent: OpenAI Codex
Handoff-from: Claude Code CLI
Handoff-type: pickup
Verdict: pending
Goal: preserve original inputs, fix replay and public statements, reproduce the published comparisons, then analyze formula components.
Status: 556b0a8 pushed. GitHub description and Pages verified. CI 50659924101 reproduced both experiments on Linux. Pages deployment 50659922477 succeeded. Seven files fetched from Pages matched the verified gallery, failed page, input manifests for the gallery and rivals, experiment CSVs and plot. Starting from e7e2649. Round 3 was committed there, superseding the local-only status below.
- 54 original files are verified under evidence/originals-20261217/ outside cleanup. 13 archived study artifacts verify separately. Neither directory goes to GitHub.
- Recovered class labels by losslessly reversing the preview tint. The three CDL rasters reproduced identical masks. 21 class counts match. Frozen scenes resolve both withdrawn records.
- User approved GitHub corrections and replay materials. Public input scope is cropped or derived observations, no originals or credentials.


- Experiment 1 reproduced 38 main values in a fresh Python environment. The full offline historical replay also matched 21 CSV rows byte for byte. Experiment 2 produced 201 scores across 29 site comparisons. Three mechanisms are visible in the data: ties, gate suppression and context-dependent multiplication. No formula or validation level changed.
- Independent verification reproduced the tables and plots. Corrected gallery coverage, perimeter language and the offline gallery link. The originally published rules were self-attested, not independently registered. Network regeneration is separate from successful offline replay.

- The portable offline ZIP is evidence/packages/limn-atlas-v4.9-replay.zip (78.4 MB local). Its derived inputs and packaging command are in Git. The original research archives remain private. The task-specific SSD scratch was removed except for its cleanup marker. No credentials needed for replay.
- Tests passed on 51 Python cases with Shapely, npm test, 16 evalscripts, 91-record reconciliation, local mock-provider toggle and desktop and phone-width gallery, failed, rivals and plot checks. The first viewer runner remained open after passing and was stopped. A second run exited successfully.

S.D.G.: Researchers can inspect the actual samples and reproduce what changed the scores.
Feynman gap: No prospective site test or independent human lab replication has taken place.

## 2026-12-17 — Reference-map test round 3: PCADI on asphalt only (local)

**Agent:** Claude Code
**Status:** Run locally. Not committed. Waiting for Daniel's review. No record changed.

- Rules: "Round 3" in `docs/evidence/reference-maps-rules.md`, written before scoring. Target: OSM areas and runways tagged `surface=asphalt`. Sites were taken in a fixed order of six until three qualified.
- Only Las Vegas qualified (952 asphalt pixels). PCADI lost there to low brightness (0.572/0.699). Phoenix had 438 pixels, Dallas 66, Houston Hobby 10, Denver 57, Atlanta 12. The test is inconclusive by its own rule.
- Surface tags are sparse on US parking lots. A future pre-written round could use cities with denser surface tagging (much of Germany and the Netherlands), but that is untried.
- Script: key `pcadi-asphalt`, `QUALIFYING`, `surface_matches`, `asphalt_classes`. The CSV writer now takes the union of fields, so round-3 columns sit beside older rows. 14 unit tests pass.
- Scratch: `.tmp/disposable/reference-maps-3/`.

S.D.G.: Serves Atlas readers. The last untested claim got a fair, pre-written test, and the write-up says plainly that it was mostly inconclusive.
Feynman gap: PCADI's dark-asphalt claim has one site of evidence, and it lost there. Whether it would beat brightness where asphalt is well mapped is unknown.

## 2026-12-17 — TFIDI withdrawn; GSIA v4.9

**Agent:** Claude Code
**Status:** Daniel approved the withdrawal, commit and push on 2026-12-17.

- Same pattern as MEPSI. Counts: 16 live (15 Sentinel-2 plus SACI), M2 37, gallery 15 pairs, failed page 17, demonstrated 6, 15 of 16 strong. The failed card reuses the gallery pair (same bbox and script hash). The TFIDI rival card was removed.
- The TFIDI override needed `requiredInputs: ['Sentinel-2']`. Without it, a demoted record inherits its "proof target pending" platform text as its input.
- `reference-maps.csv` now uses plain newlines. Python's csv default (CRLF) failed `git diff --check`.
- Checks: npm test exit 0; Python OK (8 skipped); audit 16, 0 flagged; strict reconciliation v4.9, 0 drift; browser tests clean on all three pages at both widths.

## 2026-12-17 — Reference-map test round 2: HSAI, TFIDI, PCADI (local)

**Goal:** Score the three records that drew a different picture from their rival, to see whether any formula adds something over a standard index.
**Agent:** Claude Code
**Status:** Reviewed by Daniel on 2026-12-17. TFIDI withdrawn (see the v4.9 entry). HSAI and PCADI unchanged.

- Rules: "Round 2" section of `docs/evidence/reference-maps-rules.md`, written before scoring. References: ESA WorldCover 2021 (HSAI), JRC water occurrence 10–89% (TFIDI), OpenStreetMap parking, aprons and runways (PCADI). Results are appended to `docs/evidence/reference-maps.csv`, with a write-up in `docs/evidence/README.md`.
- HSAI: beats BSI in Houston (0.954/0.761) and Fresno (0.727/0.531) and loses in Atlanta, so it meets the 2-of-3 bar. A post-hoc check shows plain low NDVI beats HSAI at all three sites (0.973, 0.998, 0.848). The win comes from HSAI's NDVI term.
- TFIDI: loses at all three to NDWI (0.58–0.66 against 0.82–1.00). Its gates zero 69–84% of the target. In the Wadden Sea, JRC counts most mudflat as permanent water.
- PCADI: "wins" at all three, but its own AUC is near chance (0.52–0.56) and the rival is worse than chance. The mapped pavement is mostly bright concrete, and the test cannot judge a dark-asphalt claim. Untried option: limit the target to OSM `surface=asphalt`. That would need a new pre-written rule.
- Overpass was at capacity. The script retries across two mirrors, and the OSM answers are cached in scratch.
- Checks: 10 unit tests plus the rival tests pass; npm test passes. All nine class previews were checked over True Color and line up. In the Yellow River Delta the target is mostly aquaculture ponds and river margin.
- Scratch: `.tmp/disposable/reference-maps-2/` (166 MB). Keep it until Daniel has reviewed.

S.D.G.: Serves Atlas readers. Across all five records scored against outside maps, no custom formula has beaten the best standard index, and the one formal win (HSAI) is explained by its NDVI term.
Feynman gap: PCADI's dark-asphalt claim is still untested. TFIDI's gallery-site target is mostly ponds, not tidal flats; the two European bays are the cleaner test, and it lost there by the widest margin.

## 2026-12-17 — MEPSI withdrawn; GSIA v4.8

**Goal:** Move MEPSI to the "What failed" page after it lost to NDWI at all three reference-map sites.
**Agent:** Claude Code
**Status:** Verified locally in limn-atlas and remote-sensing-research. Not committed or pushed. Daniel approved the demotion on 2026-12-17.

- Registry: MEPSI follows the v4.7 pattern (SWRI status, `implementedFormula: null`, added to `EXECUTABLE_NONLIVE_KEYS`, no evidence level, removed from the strong and scene-pinned QC sets). Evalscript bytes unchanged. Its retained formula now spells out the gate instead of "PondGate".
- Counts: 17 live (16 Sentinel-2 plus SACI), M2 36, gallery 16 pairs, failed page 16, demonstrated 7. 16 of 17 live records are strong; PCADI is moderate.
- The failed card reuses the gallery image pair. `--failed --dry-run` gives the same bbox, and the script hash is unchanged, so nothing was re-rendered and no Copernicus units were spent.
- Rivals page (still local): MEPSI card and images removed. `OURS["mepsi"]` stays for `execution/score_reference_maps.py`. The rules file has a dated note.
- `remote-sensing-research/preprint/gsia_preprint_v4.8_status_supplement_2026-12-17.csv` changes only the MEPSI row (the same 16 fields as RRFI in v4.7). The sidecar is a copy of v4.7. The catalog was regenerated. Both READMEs were updated.
- Checks: npm test exit 0; Python tests OK (8 Shapely tests skipped); evalscript audit 17, 0 flagged; strict reconciliation against v4.8, 0 drift; gallery, failed and rivals browser tests clean at 1280px and 390px.

S.D.G.: Serves Atlas readers. The live set no longer includes a pond index that misses most ponds, and the failed page shows the frame where that is visible.
Feynman gap: Whether a corrected gate (for example, dropping NDCI on dark water) would beat NDWI is untested. Plain NDWI already scores 0.98 to 1.00, so there is little room.

## 2026-12-17 — MEPSI and CCTTI against reference maps (local)

**Goal:** Turn "looks right" into a number for two demonstrated records, each beside its simpler rival.
**Agent:** Claude Code
**Status:** Run and verified locally. Not committed or published. Waiting for Daniel's review. No record or evidence level changed.

- Rules written before scoring: `docs/evidence/reference-maps-rules.md`. One dated amendment: tiles of one pass are joined, because the Alaska frame lies across two tiles. Made after the Siberian score and before any new-site score.
- Dynamic World (the original plan for CCTTI) needs Earth Engine, which is not set up. Used the USDA Cropland Data Layer instead (winter cereals against fields not yet planted). Water reference: JRC Global Surface Water occurrence (90%+ against never).
- Results (`docs/evidence/reference-maps.csv`, AUC ours / rival): MEPSI loses at all 3 sites (0.688/0.978 Siberia, 0.614/0.993 Alaska, 0.511/1.000 North Dakota). CCTTI loses at 2 and ties at 1 (0.923/0.948, 0.955/0.968, 0.985/0.988).
- Cause for MEPSI: the NDCI < 0.05 gate rejects dark tundra lakes (red and red-edge both near 0.007–0.008), and the NDVI gate rejects green prairie lakes. It shows nothing over 62–98% of permanent water. The published gallery overlay agrees: a few lakes lit, most dark. The gallery note "Ponds and lakes stand out" overstates it.
- Neither record meets the scale-up bar (wins at 2 of 3 sites). By the pre-set rule, both stay demonstrated with a note that a standard index does the same job. Daniel decided to demote MEPSI (see the v4.8 entry above).
- Checks: 7 new unit tests plus the rival tests pass; npm test passes; class previews checked over True Color at Siberia, Kansas and North Dakota.
- Retained scratch: `.tmp/disposable/reference-maps/` (134 MB: band arrays, CDL clips, previews). Remove once Daniel has reviewed.

S.D.G.: Serves Atlas readers and Daniel's public credibility. Two "demonstrated" records now have a measured answer against outside maps, and the answer is that the standard index does as well or better.
Feynman gap: Both reference maps are 30 m and not made on the scene date (water is a 36-year summary; the crop map has no cover crops). The North Dakota target is only the few permanent lakes. Each site has one scene.

## 2026-12-15 — Rival comparisons page (local)

**Goal:** Show each scored or demonstrated index beside the simplest standard index for the same surface.
**Agent:** Claude Code
**Status:** Built and verified locally. Not committed or published. Waiting for Daniel's review.

- `docs/rivals.html` reads `docs/rivals.json`, written by `execution/render_rival_comparisons.py`. Rules: `docs/evidence/rivals-rules.md`. Notes: `docs/evidence/rivals-notes.json`.
- Same picture: BH-DFSI/NBR, CSRC/NDCI, PCEI/low NDVI, CCTTI/NDVI. Mostly: CD-UAI/red-green ratio, MEPSI/NDWI, EC-ACI/NDBI. Different: HSAI/BSI, TFIDI/NDWI, PCADI/brightness.
- The BH-DFSI, CSRC and CD-UAI verdicts use rivals limited by the scene class (water removed or water only). Plain versions look very different.
- The simpler rival wins both measured comparisons (5 of 6 fires, 5 of 7 gauges).
- Checks: `npm test`, `npm run test:rivals-browser` (1280px and 390px) and the gallery browser test pass. Eight older Python tests skipped because Shapely is not in the environment used.
- Retained scratch: `.tmp/disposable/rivals/` (34 MB, saved bands), removable once the page is approved. `.tmp/disposable/failed-page/` (33 MB) is from 2026-12-14.

S.D.G.: Serves Atlas readers, who can see when a standard index already does the job.
Feynman gap: Whether HSAI, TFIDI or PCADI is better than its rival, or only different, is unmeasured. Each match rests on one scene.

## 2026-12-15 — Codex review applied; evidence levels; GSIA v4.7

**Goal:** Apply Codex's 2026-12-14 review of the 22 live records.
**Agent:** Claude Code
**Status:** Verified; Daniel approved commit and push to both repos on 2026-12-15. v4.6 and the failed page were pushed on 2026-12-14 (3930dbd).

- Daniel asked for the review to be applied. Withdrawn: mhssp, lrdvsi, lfgvi, rrfi. Claude looked at all four image pairs and agreed. Live count is 18 (17 Sentinel-2 plus SACI), M2 is 35, gallery 17 pairs, failed page 15. Existing images were reused; nothing was re-rendered.
- New `evidenceLevel` and `evidenceNote` on live records: cross-site tested (bhdfsi, cduai), demonstrated (8), experimental (8). Separate from display QC. No record reaches V1.
- Codex's later tests override its first scorecard: peti (first rated standout) failed its chlorophyll comparison and ttapi was sensitive to the cutoff, so both are experimental. Experimental records are no longer article leads (lfmpi, peti).
- `docs/evidence/` holds the tables. Claude recomputed the seven station correlations and the fire averages from them. The KCDSI, TT-API and PETI figures come from Codex's saved output and were not recomputed.
- Not done from the review: a separate "environmental relevance" rating (the evidence level covers it), a valid SACI True Color comparison, and closer-zoom re-tests of the eleven earlier demotions.
- Full Codex evidence: `evidence/codex-2026-12-15/` (local only, excluded through `.git/info/exclude`).

S.D.G.: Serves Atlas readers, who can now tell the two records checked against outside measurements from the eight that only look right and the eight still unresolved.
Feynman gap: Neither cross-site record beats a simpler standard method overall, so what its extra terms add is unexplained.

## 2026-12-14 — "What failed" page; KCDSI restored; GSIA v4.6

**Goal:** Show, for each record withdrawn from the live set, the frame that explains why.
**Agent:** Claude Code
**Status:** Local changes verified. Not committed or pushed. v4.5 and the twelve demotions were pushed earlier the same day (c9e06ae).

- Daniel asked for a "what failed" page for the twelve demoted records (2026-12-14).
- `docs/failed.html` reuses `gallery.js` and `gallery.css` with `data-manifest="./failed.json"`. `execution/render_demo_gallery.py --failed` renders the `FAILED` frames (retained script on a review frame, not the registry bookmark) into `docs/failed.json`. The gallery and failed pages link to each other.
- The page holds eleven records, not twelve. Re-rendering KCDSI at zoom 12 and 13 on the Monterey Peninsula showed the overlay marking patches off the rocky headlands of Pebble Beach and Carmel Bay, where kelp canopy grows. The patches repeat in October 2020 and October 2021. A March 2021 heavy-swell scene lit open water across the frame. The demotion had judged only the bay-wide zoom-10 bookmark frame.
- KCDSI is live again (Claude's decision, not yet reviewed by Daniel): bookmark 36.565/-121.965 zoom 13, window end 2021-10-20, strong, added to the gallery (21 pairs). Live count is 22; M2 is 31. Supplement v4.6 changes that one row.
- Fairness check for the same error: TPERI was re-run at zoom 13 at Tuktoyaktuk and the Mackenzie Delta and stayed blank. The other ten were not re-run at closer zoom.
- Checks: `npm test` exit 0; Python tests OK with Shapely; evalscript audit 22 audited, 0 flagged; strict reconciliation against v4.6 clean; browser test clean on both pages at 1280px and 390px.

S.D.G.: Serves readers judging the Atlas's credibility, who can now see the eleven formulas that did not hold up and the scene that shows why, beside the 21 that did.
Feynman gap: The KCDSI miss shows a demotion can come from a badly framed test. Only TPERI was re-checked at closer zoom; the other ten demotions rest on frames at the original bookmark scale or one alternative site.

## 2026-12-14 — Twelve demotions, wider search, gallery at 20 pairs; GSIA v4.5

**Goal:** Stop listing records as live when no real scene shows them working, and find working examples for the rest.
**Agent:** Claude Code
**Status:** Verified in limn-atlas and remote-sensing-research. The 17-pair gallery and v4.4 were committed and pushed earlier the same day (6e299b5).

- Daniel approved demoting seven records and running a wider search on eight (2026-12-14). His reasoning: a band ratio with no demonstrable scene should not sit beside ones that have one.
- Demoted to context-only, following the 2026-12-08 pattern (SWRI status, evalscript bytes unchanged, `implementedFormula: null`, added to `EXECUTABLE_NONLIVE_KEYS`): tdrasi, cbsdi, fcli, ipvsi, kcdsi, wdptzi, epdi. tdrasi and epdi were also removed from `ARTICLE_LEADS`.
- Wider search: 86 site and date candidates for hsai, lisi, sabsi, cduai, dlpehi, tperi, pcei, smpdi; 68 rendered, each with the repeat-render check. Judged by Claude against True Color.
  - Clear match, bookmark moved, added to the gallery: hsai (Houston, window end 2023-08-20), pcei (County Offaly milled-peat bogs, 53.30/-7.90 zoom 12, window end 2018-06-30), cduai (Atchafalaya Bay, 29.45/-91.40 zoom 10, window end 2022-02-20; now strong).
  - Generic response only: lisi (separates forest canopy from clearings at Barro Colorado and Tapajós; nothing liana-specific), dlpehi (lights bare sandy plains at Marsabit; blank in Ethiopia).
  - Wrong surface at every candidate: tperi (river sandbars, blank over thermokarst ponds), smpdi (speckle, cloud edges and shallows; dark over visible Ulva mats off Qingdao), sabsi (all bright snow; the brightness gate excludes dark algae-bearing ice).
- Daniel then approved demoting those five as well (tperi, smpdi, sabsi, lisi, dlpehi). Live count is 21 (20 Sentinel-2 plus SACI); M2 is 32. Every live Sentinel-2 record now has a gallery pair.
- Strong display set is 19 of 21; pcadi and lrdvsi are moderate.
- `execution/reconcile_preprint_supplement.py` defaults to v4.5. Strict reconciliation: 0 count problems, 0 field drift.
- Checks: `npm test` exit 0; Python tests OK with Shapely; evalscript audit 21 audited, 0 flagged; gallery browser test clean at 1280px and 390px.
- Scratch `.tmp/disposable/wider-search/` was removed after the decision.

S.D.G.: Serves readers of the Atlas showcase, who now see 21 live records, 20 of them with a scene pair that lands on the named surface, instead of 33 where 15 did not.
Feynman gap: One reviewer judged every match by eye. No overlay has been scored against a mapped outline of its target, so "follows the surface" is a visual judgement, not a measured one.

## 2026-12-14 — Gallery expansion from 5 to 17 pairs; GSIA v4.4 bookmarks

**Goal:** Grow the public static gallery with pairs whose overlay follows something visible in True Color, and move bookmarks that showed the wrong thing.
**Agent:** Claude Code
**Status:** Local changes verified in limn-atlas and remote-sensing-research. Not committed or pushed.

- All 32 live Sentinel-2 records were rendered from one pinned scene and judged against True Color by Claude. Ten matched at their bookmark. A search of up to four alternative dates (22 records) and 15 alternative sites (8 records) rescued seven more.
- Daniel approved adding all seven and updating their bookmarks (2026-12-14).
  - New window end, same frame: mepsi 2021-09-27, tfidi 2021-09-08 (also in its override block), cctti 2022-03-15 (pinned scene 2022-03-09; the later end keeps a snowy 2022-02-27 scene out of the window).
  - New site: lfgvi and lrdvsi to Seneca Meadows landfill NY, pcadi to Phoenix Sky Harbor, wdacsi to the Everglades Agricultural Area boundary. Sources and `atlas-verification.js` entries follow the new sites.
- Gallery: 17 pairs, hsai still excluded (84.98% coverage). dlpehi was dropped from the featured list; its overlay is nearly empty on every tested date.
- Renderer changes: adjacent tiles of one pass are joined when no single tile covers 90% of a frame; among covering options the lowest tile cloud cover wins (this moved rrfi from 2021-05-13 to 2021-05-06); empty answers are retried; an overlay is saved only when a second request returns identical bytes. New flags `--only` and `--candidates DIR`.
- Sentinel Hub Process API returned 200 with zero tiles on about half of requests, sometimes a fully transparent overlay, and once an overlay with a third of its pixels missing (lfmpi). All 17 published overlays were confirmed byte-identical on a repeat request.
- GSIA v4.4 supplement (`remote-sensing-research/preprint/gsia_preprint_v4.4_status_supplement_2026-12-14.csv`) changes those seven rows only. Display values for them come from the scene-pinned render. pcadi and lrdvsi score moderate, so the strong set is 27 of 33. Strict reconciliation: zero drift against v4.4, 23 field differences against v4.3.
- Still not matching at any tested date or site: tdrasi, cbsdi, sabsi, ipvsi, fcli, kcdsi, cduai, epdi, wdptzi, dlpehi, tperi, pcei, smpdi, hsai, lisi. Several are in the strong display set, which measures brightness only. No maturity status was changed.
- npm test, 16 Python renderer tests, the 33-script audit (zero flags) and the gallery browser test at 1280px and 390px pass.
- Review evidence: `.tmp/disposable/gallery-expansion/` (about 130 MB: candidate, date and site renders, review sheets, `review.html`). Keep until Daniel has finished reviewing; no `.cleanup-complete.json` yet.

S.D.G.: A preprint reader sees 17 scene-pinned pairs they can check by eye, and each moved bookmark says what the earlier frame got wrong.
Feynman gap: One reviewer judged the matches. Failed verdicts from the date and site searches were not repeat-rendered, so a partial answer from the service could have hidden a real response in a few of them.

## 2026-12-08 — GSIA v4.3 context-only demotions

**Goal:** Keep OWSI, MP-PDI, PDCSI, and WVTDI as documented candidates pending credible visual proof targets.
**Agent:** OpenAI Codex
**Status:** Registry, supplement, and current display counts verified locally.

- The four records follow SWRI as M2 executable non-live specifications. Their bookmarks, sources, aliases and evalscripts survive. The measured rejection reasons are stored in their justifications and the v4.3 preprint note. The accepted TT-API record is byte-identical to the preceding GSIA v4.3 implementation.
- The inventory is 33 M3, 20 M2 and 38 M1. All 29 strong article keys and the five existing gallery image pairs remain in place.
- Strict v4.3 reconciles at zero drift. Historical v4.2 reports five TT-API bookmark differences and six fields per demoted record, with two aggregate maturity differences. Only the four target rows changed in the editing of the existing v4.3 supplement.
- npm, the 33-script audit with zero flags, and all ten Python tests passed. The 1280px and 390px gallery checks showed five image pairs, zero page errors, and no horizontal overflow.

S.D.G.: Readers can distinguish current display examples from unresolved environmental screening candidates.
Feynman gap: A future promotion requires a sourced match in True Color and comparison with relevant negative controls.

## 2026-12-08 — GSIA v4.3 wider bookmark search

**Goal:** Find sourced, visually defensible bookmarks for five unresolved overlays.
**Agent:** OpenAI Codex
**Status:** TT-API bookmark synced locally. Four other records remain unresolved.

- Across 58 candidate frames, only TT-API at the documented FM2 Peel Plateau slump qualified. The zoom 14 August 5, 2021 search window scored 5.387% visible and 2.361% high. Bright response followed the exposed scar and part of the debris tongue. The script was unchanged.
- Both strong Durban MP-PDI cases were dominated by background and shoreline artefacts. Six strong PDCSI cases missed the INPE degradation polygons. WVTDI did not reach strong on the tested wetland scenes.
- No OWSI candidate visually matched a slick. A temporary glint-aware trial failed held-out Baniyas and reached 1.467% visibility on the cloudy Atlantic, so the v4.2 evalscript was retained.
- v4.3 reconciliation reports zero field differences across 91 records. v4.2 shows five TT-API bookmark field differences. The 37-script audit flagged zero. npm and all ten Python tests passed.
- The source and score ledger and retained scene pairs are in `.tmp/gsia-v43/` (about 10.9 MB). Preserve them for review. The disposable runner, downloaded test install and excess captures were removed.

S.D.G.: Readers can inspect a documented thaw slump without equating automatic brightness with a successful spatial example.
Feynman gap: TT-API shows visual correspondence with exposed terrain. It still lacks independent performance or peat-condition measurements.

## 2026-12-08 — GSIA v4.2 OWSI surface contrast

**Goal:** Suppress clean-water tint in the OWSI proxy and check whether documented slick scenes produce a meaningful local contrast.
**Agent:** OpenAI Codex
**Status:** Local clean-water correction verified. Positive-scene correspondence remains unresolved.

- The March 2016 Gulf sample had median B02/B11/B12 reflectance of 0.03514/0.02158/0.01983 and a median stabilized ratio of 1.03548. The old median score was 0.14379 before colouring. The palette painted modest positive values across the frame even though the calculation did not saturate.
- OWSI now requires water-class pixels, positive MNDWI above 0.05, both SWIR bands at or above 0.008, B08 below 0.035, and a stabilized SWIR ratio above 1.18. The original palette now maps the interval from 1.18 to 1.40. Clean-water visibility across the three chosen controls was 0.006%, 0%, and 0%.
- Six sourced positive attempts did not produce a matching slick shape. The existing May 15, 2016 date was retained. Its targeted QC returned blank with 0% visible and high from a sparsely covered frame.
- The v4.2 CSV changes only OWSI. Strict reconciliation found zero drift against v4.2 and three OWSI fields against v4.1. npm and all ten Python tests passed. The 37-script audit flagged zero.
- The sampling report and 29 evidence PNGs are in `.tmp/owsi-v42/` (about 5.9 MB). Preserve them through review. The disposable test install, runner and surplus captures were removed.

S.D.G.: Atlas readers can inspect water-surface contrast without treating broad background colour as evidence of a slick.
Feynman gap: None of the six positive attempts established a scene-matched sheen response. This pass verifies background suppression only.

## 2026-12-08 — GSIA v4.1 bookmark follow-up

**Goal:** Find visually supported WMS bookmarks and reconcile bookmark metadata with the supplement.
**Agent:** OpenAI Codex
**Status:** Local QC and reconciliation complete.

- Tested six alternatives per unresolved record. MP-PDI’s October 26, 2017 Durban candidate scored strong but lit urban land, shore edges, and cloud-adjacent areas. TT-API, PDCSI, and WVTDI had no strong alternative. All four bookmark objects were retained.
- OWSI scored 99.88% visible and 55.56% high. The open-water overlay has a sharp seam and no distinct slick footprint. It remains an automated strong display result and provides a useful negative control for a future oil-signal study.
- The candidate matrix and retained PNGs are under `.tmp/atlas-v41-bookmarks/` (about 1.6 MB). Preserve them through review. The disposable runner and surplus captures were removed.
- Strict reconciliation now compares five bookmark fields. Frozen v4 reports four date-only differences. v4.1 reports zero drift across 91 records. The strong article set agrees with the 30 automated strong verdicts.

S.D.G.: Atlas readers can trace search-window dates and distinguish usable example scenes from bright but misleading overlays.
Feynman gap: The WMS scores measure display intensity. A matched slick reference and clean-water controls are still needed to explain OWSI’s response.

## 2026-12-08 — GSIA v4 local sync and scene evidence review

**Goal:** Apply the approved source-first v4 record corrections and check the historical and raster evidence.
**Agent:** OpenAI Codex
**Handoff-from:** Claude Code CLI
**Handoff-type:** continuation
**Status:** Local v4 sync, tests, and evidence audit passed. Independent final review pending.
**Verdict:** pending

- Applied 46 labelled mechanisms and intended uses, eight display formula clarifications, and the seven approved renamed records with their v3 aliases. PCSII and CSDEI now specify independent AOD, SPEI uses a visible-band proposal, and the PCEI and SGDCI wording follows the actual spectral terms. The interactive viewer exposes former names in search and in the selected record.
- The research-first CSV is `remote-sensing-research/preprint/gsia_preprint_v4_status_supplement_2026-12-08.csv`. Viewer reconciliation checks Observable, intended use, and v3 aliases. The viewer generator emits aliases and a script sidecar for reproducibility.
- Strict v4 reconciliation reported 91/91 and zero drift. The 37-script audit flagged zero. Verified all 91 original bookmark objects and evalscripts, all 90 historical date rows, and all ten unchanged gallery PNGs. Copernicus returned all five pinned products with matching times and tile cloud cover. Independent synthetic checks matched 2,048 display formula inputs and 6,144 clear-pixel mask outcomes.
- The evidence review and repair list are in `.tmp/gsia_v4_evidence_review.md` (about 12 KiB). Fifty-one of 81 unique historical source URLs were reachable. One gallery location needs a clearer label: Natural Earth places the Rio Grande main stem outside the RRFI frame, which remains useful as Santa Fe-area dry-surface context. Regional sources do not identify nutrient stress, pesticide damage, or an exact bloom peak in the other examples.
- The gallery PNGs, coordinates, search dates, and scripts were preserved. Legacy v3 display QC values were withheld where script hashes changed. Neither repository was pushed.

S.D.G.: Readers can trace current viewer labels to the governed local supplement and inspect scene provenance without inferring target validity.
Feynman gap: Named event and place context does not establish independent accuracy. Remaining source repairs and field validation are listed in the evidence review.


## 2026-12-08 — Public claims correction

**Goal:** Match the public README to the executable registry and prepare source-first wording for approval.
**Agent:** OpenAI Codex
**Handoff-from:** Claude Code CLI
**Handoff-type:** continuation
**Status:** README corrections and CI verified locally. Per-record draft awaiting Daniel’s approval.
**Verdict:** pending

- Counted 36 Sentinel-2 overlays and one Sentinel-5P overlay (SACI). Counted 55 sourced records, split 37 live and 18 non-live. The bookmark map has 90 event references across 18 records. Live overlays use 12 distinct palettes.
- The common SCL/CLM gate retains SCL 4, 5, and 6. SABSI also retains SCL 11. The live formula audit confirmed the six nominated missing display gains and found two more: KCDSI ×3 and PDCSI ×4.
- Added the README sensor reconciliation test to `npm test` and an Actions workflow for pushes and pull requests. Local `npm ci`, `npm test`, `python3 execution/audit_atlas_evalscripts.py` (37 audited, zero flagged), the standalone sensor test, and `git diff --check` passed. The hosted workflow is pending a future push. The existing npm dependency tree reported six advisories during install.
- The ignored approval draft is `.tmp/claims_rewrite_draft.md` (about 90 KiB). Counts by section B1–B4 are 46, 33, 3, and 8. B1 includes a broader set of operational and specificity claims plus the CDUAI mask-description discrepancy. The source fields of all 91 records match the authoritative v3 supplement. The draft maps each proposed change to that supplement’s file and column. Retain it until Daniel accepts, revises, or rejects the draft.
- The approval draft revised per Daniel’s decision is `.tmp/claims_rewrite_draft_v2.md` (about 70 KiB). It consolidates 51 records (9 live, 42 non-live) into 46 Observable rewrites, 46 intended-use rewrites, eight unchanged implemented-formula proposals, and 29 renames with exact v3 aliases. The original draft and its revision are retained for review.
- The v4 plan proposes `remote-sensing-research/preprint/gsia_preprint_v4_status_supplement_2026-12-08.csv`. Existing reconciliation covers name and formula but must be extended to compare rationale, benefit, and the v3 alias during the approved v4 work. Read-only `gh repo view` confirmed the research repository is public and active. The local research checkout already has a remote named `public` pointing there.
- Registry files in Limn Atlas and remote-sensing-research are unchanged. No push, tag, or repository settings changed.

S.D.G.: Readers can compare the README with the actual sensor inputs and evidence coverage. Daniel can approve field-specific draft changes against the governed source.
Feynman gap: The hosted CI run and independent target validation remain open. The proposed record language is awaiting approval.


## 2026-12-08 — Gallery renderer dependency check

**Goal:** Allow gallery dry-runs and dependency-free tests before Shapely is installed.
**Agent:** OpenAI Codex
**Handoff-from:** Claude Code CLI
**Handoff-type:** continuation
**Status:** Packaging fix verified for the local `demo-v1` tag.
**Verdict:** pending

- The README keeps the `Shapely==2.1.2` pin. The renderer imports it inside the footprint calculation. A full run without the dependency exits 2 before opening a network session.
- In a clean venv without Shapely, dry-run listed 11 candidates, the full CLI returned the install hint, and pytest reported five passed and four skipped. With Shapely 2.1.2 installed, both pytest and unittest passed all nine tests.
- `npm test`, the registry/hash tests, the 1280px and 390px browser smoke, and `git diff --check` passed. No rerender was performed. The five featured pairs, including RRFI, and their manifest are unchanged.
- The local tag follows this packaging fix. The published tag on origin remains at `16946d281bc5403f0bbdbd987da72f1aacf5ba3e`.


## 2026-12-08 — Gallery footprint correction

**Goal:** Feature scene-pinned pairs whose Sentinel-2 coverage supports a full-frame comparison.
**Agent:** OpenAI Codex
**Handoff-from:** Claude Code CLI
**Handoff-type:** continuation
**Status:** Coverage correction verified locally for `demo-v1`.
**Verdict:** pending

- Reselected all 11 original candidates from Catalog without using the prior manifest’s product IDs. The original bookmark coordinates, extents, search windows, 30% cloud ceiling, formulas, and masks were preserved. Improved products were selected only from those same windows.
- Ranked footprints by their intersection with the CRS84 output extent, then by cloud cover and product ID. A separate True Color alpha check measured raster coverage. Both checks required at least 90% coverage.
- Featured after inspecting all five available pairs, with valid True Color coverage: BH-DFSI 100.00%, CSRC 100.00%, RRFI 93.77%, NPDefI 98.12%, PDSDI 100.00%. NPDefI has scattered clouds and 74.1% non-transparent overlay pixels. The overlay remains readable across most of the scene.
- Six exclusions had no Catalog footprint meeting 90%. Best footprint coverage: LFMPI 48.02%, PETI 73.33%, EC-ACI 66.88%, HSAI 63.15%, MEPSI 79.84%, DLPEHI 51.18%. True Color coverage is unset for those entries because they did not reach Process rendering.
- Passed `npm test`, GEE smoke, Sentinel toggle smoke, standalone registry/hash verification, gallery browser verification at 1280px and 390px, both Python runners with eight tests each, the 37-script audit, and `git diff --check`. Chrome confirmed visible acquisition times and product IDs for the five featured pairs.
- Final gallery screenshots are retained in `.tmp/demo_qc/gallery-1280.png` and `.tmp/demo_qc/gallery-390.png`. Claude reviewed the original tag. This correction received focused automated tests and direct visual review.

S.D.G.: Preprint readers can compare five scene pairs with enough raster coverage to inspect the conditions shown.
Feynman gap: The 90% rules establish scene completeness. They leave target validity, false positives, and transfer across scenes untested.


## 2026-12-08 — Static Limn Atlas showcase

**Goal:** Show scene-documented index comparisons alongside a cloneable MIT repository.
**Agent:** OpenAI Codex
**Handoff-from:** Claude Code CLI
**Handoff-type:** continuation
**Status:** Final static gallery verified locally for tag `demo-v1`.
**Verdict:** pending

- Decision commit `2d6e558` records the showcase goal. Claude reviewed the credential-free scaffold at `73bc459`. The tracked registry source, formulas, masks, and maturity labels were preserved.
- The October visual screen identified 11 candidates. The authenticated Process API rendered all 11 using matched single-acquisition Sentinel-2 L2A tiles. Catalog and both Process responses agreed on the scene identity. Regeneration retained the same three featured filenames and preserved eight review exclusions.
- Featured: CSRC, HSAI, and MEPSI. HSAI and MEPSI have visible partial tile edges, with 62.3% and 80.1% True Color coverage respectively. CSRC has full True Color coverage. Each card displays the matched UTC acquisition and product ID.
- Excluded BH-DFSI: the overlay is only 13.8% visible, concentrated in a narrow hillside strip.
- Excluded LFMPI: the tile footprint covers 42.1% of True Color and 31.7% of the overlay.
- Excluded PETI: both frames contain only a tile-edge sliver covering 7.8% of the extent.
- Excluded RRFI: both frames show only a western strip covering 36.1% of the extent.
- Excluded NPDefI: the tile reaches only the southern edge, with 17.4% True Color coverage.
- Excluded PDSDI: the tile forms a narrow bottom strip with 10.9% True Color coverage.
- Excluded EC-ACI: both frames show a clipped lower rectangle covering 34.5% of the extent.
- Excluded DLPEHI: the tile covers only the lower-left corner, 13.0% of each frame, and the overlay is very faint.
- Passed `npm test`, the standalone registry/hash test, `node tests/test_atlas_gee_smoke.mjs`, `node tests/test_atlas_sentinel_toggle.mjs`, `node tests/test_demo_gallery_browser.mjs --screenshots`, both Python unit runners without PYTHONPATH, `python3 -B execution/audit_atlas_evalscripts.py` (37 checked, zero flagged), and `git diff --check`. Chrome verified all three acquisition timestamps and scene IDs, directory-local loading, and no overflow or console errors at 1280px and 390px.
- Final captures: `.tmp/demo_qc/gallery-1280.png` (727 KiB) and `.tmp/demo_qc/gallery-390.png` (379 KiB). Removed the rejected candidate PNGs and temporary contact sheets. The final captures have been checked directly and await independent Claude review.

S.D.G.: Preprint readers can inspect three paired comparisons with acquisition provenance and inference limits.
Feynman gap: The displayed reflectance patterns still lack independent target validation. Eight candidate extents did not yield a visually usable pair under the pinned acquisitions.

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
- 2026-12-08 12:02 — commit: docs: cite the latest demo tag and record claims-audit decisions | README.md,knowledge/DECISIONS.md
- 2026-12-08 16:29 — commit: data: re-date four context bookmarks and refresh strong-QC set | src/atlas-indices.js
- 2026-12-08 16:34 — commit: fix: reconcile GSIA bookmark snapshot fields | execution/qc_atlas_bookmarks.py,execution/reconcile_preprint_supplement.py,knowledge/SESSION.md,task.md,tests/test_reconcile_preprint_supplement.py
- 2026-12-08 16:36 — commit: data: keep KCDSI and OWSI on their v4 bookmark dates | src/atlas-indices.js
- 2026-12-08 16:51 — commit: fix: gate OWSI surface contrast over clear water | README.md,execution/reconcile_preprint_supplement.py,knowledge/SESSION.md,src/atlas-indices.js,task.md
- 2026-12-08 19:46 — commit: data: select the FM2 thaw-slump bookmark for GSIA v4.3 | README.md,execution/reconcile_preprint_supplement.py,knowledge/SESSION.md,src/atlas-indices.js,task.md
- 2026-12-08 23:09 — commit: data: demote four unresolved Atlas overlays to context | README.md,atlas.html,docs/index.html,execution/reconcile_preprint_supplement.py,knowledge/SESSION.md
- 2026-12-14 20:44 — commit: feat: grow the gallery to 17 scene pairs and move seven bookmarks | README.md,docs/gallery.js,docs/gallery.json,docs/img/cctti-d053ad52a528e2d5-overlay.png,docs/img/cctti-d053ad52a528e2d5-truecolor.png
- 2026-12-14 22:11 — commit: data: demote twelve unproven overlays and move three bookmarks for GSIA v4.5 | README.md,atlas.html,docs/gallery.json,docs/img/cduai-e14ecc4b6431bd56-overlay.png,docs/img/cduai-e14ecc4b6431bd56-truecolor.png
- 2026-12-14 22:58 — commit: feat: add the What failed page and restore KCDSI for GSIA v4.6 | README.md,atlas.html,docs/failed.html,docs/failed.json,docs/gallery.js
- 2026-12-15 08:27 — commit: data: withdraw four overlays and add evidence levels for GSIA v4.7 | README.md,atlas.html,docs/evidence/README.md,docs/evidence/bhdfsi-six-fires.csv,docs/evidence/cduai-morgan-city.csv
- 2026-12-17 11:49 — commit: feat: add rival comparisons, score two records on reference maps, withdraw MEPSI | README.md,atlas.html,docs/evidence/README.md,docs/evidence/reference-maps-rules.md,docs/evidence/reference-maps.csv
- 2026-12-17 13:19 — commit: feat: score HSAI, TFIDI and PCADI on reference maps and withdraw TFIDI | README.md,atlas.html,docs/evidence/README.md,docs/evidence/reference-maps-rules.md,docs/evidence/reference-maps.csv
- 2026-12-17 13:44 — commit: data: score PCADI on asphalt-only pavement (round 3, inconclusive) | docs/evidence/README.md,docs/evidence/reference-maps-rules.md,docs/evidence/reference-maps.csv,execution/score_reference_maps.py,knowledge/SESSION.md
- 2026-12-20 11:57 — commit: Reproduce Atlas results offline and publish seven matched component studies | .gitattributes,.github/workflows/ci.yml,.gitignore,README.md,docs/evidence/README.md
- 2026-12-20 11:59 — commit: Record verified Atlas replay and public deployment | knowledge/SESSION.md,task.md
- 2026-12-20 12:03 — commit: Freeze 12 unseen CCTTI sites and paired transfer criteria before scoring | docs/evidence/cctti-transfer/protocol.md
- 2026-12-20 12:14 — commit: Test threshold-free CCTTI against NDVI at 12 new locations over two springs | .gitattributes,docs/evidence/README.md,docs/evidence/cctti-transfer/README.md,docs/evidence/cctti-transfer/differences.svg,docs/evidence/cctti-transfer/exclusions.json
- 2026-12-20 12:20 — commit: Freeze the CCTTI condition predictor and two-year holdout before acquisition | docs/evidence/cctti-conditions/protocol.md
- 2026-12-20 12:25 — commit: Record 48 label-free decisions before evaluating crop separation | .gitattributes,docs/evidence/cctti-conditions/predictions.json,evidence/cctti-conditions/clay/manifest.json,evidence/cctti-conditions/clay/samples.npz,evidence/cctti-conditions/land/2020-ALT.npz
- 2026-12-20 12:29 — commit: Record Bucyrus brightness concern before scoring and retain the frozen test | docs/evidence/cctti-conditions/quality-control.md
- 2026-12-20 12:39 — commit: Evaluate the frozen soil and vegetation rule on 46 paired comparisons | docs/evidence/README.md,docs/evidence/cctti-conditions/README.md,docs/evidence/cctti-conditions/conditions.svg,docs/evidence/cctti-conditions/crop-sources.json,docs/evidence/cctti-conditions/inputs.json
- 2026-12-20 13:18 — commit: Freeze simplified CCTTI versus SAVI and MSAVI2 on 24 new locations before acquisition | docs/evidence/cctti-rivals/protocol.md
- 2026-12-20 13:59 — commit: Compare simplified CCTTI with SAVI and MSAVI2 on 24 new sites | .gitattributes,docs/evidence/README.md,docs/evidence/cctti-rivals/README.md,docs/evidence/cctti-rivals/catalog-screen.json,docs/evidence/cctti-rivals/differences.svg
- 2026-12-20 14:03 — commit: Freeze a label-free CCTTI brightness test before scoring and return visits | docs/evidence/cctti-predict/protocol.md
- 2026-12-20 14:04 — commit: Record 71 image-only predictions before testing the archived comparisons | docs/evidence/cctti-predict/archive-predictions.json,execution/cctti_predict.py
- 2026-12-20 14:07 — commit: Freeze the six 2022 and 2023 return predictions before testing the new images | docs/evidence/cctti-predict/return-predictions.json,evidence/cctti-predict/land/2022-CON.npz,evidence/cctti-predict/land/2022-LEW.npz,evidence/cctti-predict/land/2022-LIM.npz,evidence/cctti-predict/land/2023-CON.npz
- 2026-12-20 14:08 — commit: Freeze predictions from 2021 site history for a separate eight-site pilot | docs/evidence/cctti-predict/history-plan.md
- 2026-12-20 14:19 — commit: Test CCTTI predictions and explain Montana and Colorado results | .gitattributes,docs/evidence/README.md,docs/evidence/cctti-predict/README.md,docs/evidence/cctti-predict/cases.csv,docs/evidence/cctti-predict/cases.svg
- 2026-12-20 15:44 — commit: Freeze the Québec declared wheat test and anonymous field locations before scene search | .gitattributes,docs/evidence/wheat-blind/protocol.md,docs/evidence/wheat-blind/sites.json,evidence/wheat-blind/Q01-points.npz,evidence/wheat-blind/Q02-points.npz
- 2026-12-20 15:57 — commit: Seal unlabeled parcel forecasts before joining the Quebec crop key | docs/evidence/wheat-blind/predictions.csv,docs/evidence/wheat-blind/replay.md,docs/evidence/wheat-blind/scenes.json,evidence/wheat-blind/Q01-early.npz,evidence/wheat-blind/Q01-late.npz
- 2026-12-20 16:02 — commit: Compare three spring observations with Québec wheat declarations and audit the two local wins | .gitattributes,docs/evidence/README.md,docs/evidence/wheat-blind/README.md,docs/evidence/wheat-blind/comparisons.svg,docs/evidence/wheat-blind/fields.csv
- 2026-12-20 16:09 — commit: Freeze the Q06 multi-year repeat and soil versus timing checks before scene search | .gitattributes,docs/evidence/q06/protocol.md
- 2026-12-20 16:12 — commit: Specify supplementary matched dates after April coverage gaps before new forecasts | docs/evidence/q06/paired.md
- 2026-12-20 16:15 — commit: Fix a separate April field-coverage check for missing frames before optical scoring | docs/evidence/q06/april.md
- 2026-12-20 16:24 — commit: Seal Q06 annual forecasts and separate April checks before crop labels are joined | docs/evidence/q06/april-predictions.csv,docs/evidence/q06/april.json,docs/evidence/q06/crop-calendar.md,docs/evidence/q06/fields.json,docs/evidence/q06/predictions.csv
- 2026-12-20 16:28 — commit: Report eight Q06 springs and distinguish score changes from soil and emergence evidence | docs/evidence/README.md,docs/evidence/q06/README.md,docs/evidence/q06/april-coverage.csv,docs/evidence/q06/headroom.csv,docs/evidence/q06/overlap.csv
- 2026-12-20 16:54 — commit: Freeze 16 new sites and the two-date wheat comparison before scene search | .gitattributes,docs/evidence/two-date/protocol.md,docs/evidence/two-date/sites.json,evidence/two-date/T01-points.npz,evidence/two-date/T02-points.npz
- 2026-12-20 16:59 — commit: Seal masked paired wheat predictions before joining crop declarations | docs/evidence/two-date/predictions.csv,docs/evidence/two-date/replay.md,docs/evidence/two-date/scenes.json,evidence/two-date/T01-early.npz,evidence/two-date/T02-early.npz
- 2026-12-20 17:03 — commit: Report blind two-date wheat trial against both images and mean NDVI | docs/evidence/README.md,docs/evidence/two-date/README.md,docs/evidence/two-date/comparisons.svg,docs/evidence/two-date/fields.csv,docs/evidence/two-date/influence.csv
- 2026-12-20 17:13 — commit: Freeze site-specific spring targets, controls and masked roster before optical search | .gitattributes,docs/evidence/wheat-timing/forecast.json,docs/evidence/wheat-timing/protocol.md,docs/evidence/wheat-timing/sites.json,evidence/wheat-timing/D01-points.npz
- 2026-12-20 17:21 — commit: Seal date selections and common-field CCTTI scores before reading wheat declarations | docs/evidence/wheat-timing/choices.csv,docs/evidence/wheat-timing/predictions.csv,docs/evidence/wheat-timing/replay.md,docs/evidence/wheat-timing/scenes.json,evidence/wheat-timing/D01-early.npz
- 2026-12-20 17:24 — commit: Report held-out CCTTI timing trial and limits of local heat predictions | docs/evidence/README.md,docs/evidence/wheat-timing/README.md,docs/evidence/wheat-timing/dates.svg,docs/evidence/wheat-timing/fields.csv,docs/evidence/wheat-timing/scores.csv
- 2026-12-21 10:23 — commit: Preserve the original three-site water guide and threshold checks | docs/index.html,docs/water.html,docs/water/data.js,docs/water/guide.js,docs/water/mepsi-0-MNDWI.png
- 2026-12-21 10:24 — commit: Freeze ten external water sites and seasonal comparisons before acquisition | docs/evidence/water-seasons/protocol.md,execution/water_seasons.py
- 2026-12-21 10:27 — commit: Freeze the seasonal sample grids and scoring procedure before comparison | .gitattributes,docs/evidence/water-seasons/inventory.json,docs/water/seasons/W01-Q1.jpg,docs/water/seasons/W01-Q2.jpg,docs/water/seasons/W01-Q3.jpg
- 2026-12-21 10:32 — commit: Compare water priorities across nine sites and four quarters with replay and sensitivity checks | docs/evidence/README.md,docs/evidence/water-seasons/README.md,docs/evidence/water-seasons/common.json,docs/evidence/water-seasons/scores.csv,docs/evidence/water-seasons/summary.json
- 2026-12-21 10:58 — commit: Freeze adaptive water rules and ten new locations before acquisition | docs/evidence/water-adaptive/protocol.md,execution/water_adaptive.py,execution/water_seasons.py
- 2026-12-21 11:00 — commit: Lock histogram and paired error calculations before new-site scoring | .gitattributes,execution/score_water_adaptive.py,tests/test_water_adaptive.py
- 2026-12-21 11:03 — commit: Report adaptive water threshold failures and paired fixed controls across 40 fresh scenes | docs/evidence/README.md,docs/evidence/water-adaptive/README.md,docs/evidence/water-adaptive/inventory.json,docs/evidence/water-adaptive/scores.csv,docs/evidence/water-adaptive/summary.json
- 2026-12-21 12:29 — commit: Freeze scene-only water failure predictions and sixteen new locations | docs/evidence/water-choice/protocol.md,execution/water_choice.py
- 2026-12-21 12:31 — commit: Lock paired selector evaluation and failure counts before reference retrieval | .gitattributes,execution/score_water_choice.py,tests/test_water_choice.py
- 2026-12-21 12:41 — commit: Seal sixty-two forecasts and two rejected windows before collecting occurrence maps | docs/evidence/water-choice/predictions.json,evidence/water-choice/W01-Q1.npz,evidence/water-choice/W01-Q2.npz,evidence/water-choice/W01-Q3.npz,evidence/water-choice/W01-Q4.npz
- 2026-12-21 12:43 — commit: Report blind water selection across sixteen sites and separate ranking from failure diagnosis | docs/evidence/README.md,docs/evidence/water-choice/README.md,docs/evidence/water-choice/references.json,docs/evidence/water-choice/scores.csv,docs/evidence/water-choice/summary.json
- 2026-12-21 12:45 — commit: Freeze direct SCL comparison at eighteen new sites using the previous selector | docs/evidence/water-scl/protocol.md,execution/water_choice.py,execution/water_scl.py
- 2026-12-21 12:47 — commit: Lock paired direct classification scoring and switching tests before reference acquisition | .gitattributes,execution/score_water_scl.py,tests/test_water_scl.py
- 2026-12-21 12:51 — commit: Seal SCL masks and selector choices before fetching historical reference data | docs/evidence/water-scl/decisions.json,docs/evidence/water-scl/predictions.json,evidence/water-scl/W01-Q1.npz,evidence/water-scl/W01-Q2.npz,evidence/water-scl/W01-Q3.npz
- 2026-12-21 12:53 — commit: Report selector versus direct Sentinel-2 classification on 71 held-out scenes | docs/evidence/README.md,docs/evidence/water-scl/README.md,docs/evidence/water-scl/references.json,docs/evidence/water-scl/scores.csv,docs/evidence/water-scl/summary.json
- 2026-12-21 14:20 — commit: Freeze SCL warning rules and twenty-four new sites before imagery retrieval | docs/evidence/water-warning/protocol.md,execution/water_warning.py
- 2026-12-21 14:24 — commit: Lock warning evaluation and support exact legacy Sentinel JP2 paths | .gitattributes,docs/evidence/water-warning/development.csv,execution/cctti_ranges.py,execution/score_water_warning.py,execution/water_warning_development.py
- 2026-12-21 14:28 — commit: Seal SCL failure warnings and imagery before reference collection | docs/evidence/water-warning/predictions.json,docs/evidence/water-warning/warnings.json,evidence/water-warning/W01-Q1.npz,evidence/water-warning/W01-Q2.npz,evidence/water-warning/W01-Q3.npz
- 2026-12-21 14:32 — commit: Report held-out SCL warning performance and separate post hoc correction control | docs/evidence/README.md,docs/evidence/water-warning/README.md,docs/evidence/water-warning/references.json,docs/evidence/water-warning/scores.csv,docs/evidence/water-warning/sensitivity.json
- 2026-12-21 18:56 — commit: Freeze 24 Australian locations and one-hour Landsat comparison before retrieval | docs/evidence/water-date/protocol.md,execution/water_date.py
- 2026-12-21 18:58 — commit: Lock paired scores and shoreline sensitivity before acquiring Landsat masks | .gitattributes,execution/score_water_date.py,tests/test_water_date.py
- 2026-12-21 18:59 — commit: Seal 47 paired Sentinel decisions before Landsat classification retrieval | docs/evidence/water-date/predictions.json,evidence/water-date/W01-H1.npz,evidence/water-date/W01-H2.npz,evidence/water-date/W02-H1.npz,evidence/water-date/W02-H2.npz
- 2026-12-21 19:02 — commit: Report same-day Landsat comparison and water removed near and beyond boundaries | docs/evidence/README.md,docs/evidence/water-date/README.md,docs/evidence/water-date/changes.svg,docs/evidence/water-date/references.json,docs/evidence/water-date/scores.csv
- 2026-12-21 19:13 — commit: Freeze water-loss predictions and southern cool-season sites before retrieval | docs/evidence/water-loss/protocol.md,execution/water_date.py,execution/water_loss.py
- 2026-12-21 19:16 — commit: Seal damage forecasts and original case bands before same-day reference retrieval | .gitattributes,docs/evidence/water-loss/case-sources.json,docs/evidence/water-loss/predictions.json,evidence/water-loss/W01-H1.npz,evidence/water-loss/W05-H1.npz
- 2026-12-21 19:18 — commit: Freeze unchanged temporal replication for 2025 after initial geography results | .gitattributes,docs/evidence/water-loss-2025/protocol.md,execution/score_water_loss.py,execution/water_date.py,execution/water_loss.py
- 2026-12-21 19:21 — commit: Seal second-year predictions before collecting any 2025 Landsat labels | docs/evidence/water-loss-2025/predictions.json,evidence/water-loss-2025/W01-H1.npz,evidence/water-loss-2025/W02-H1.npz,evidence/water-loss-2025/W02-H2.npz,evidence/water-loss-2025/W05-H1.npz
- 2026-12-21 19:24 — commit: Trace water loss through Sentinel processing and test image warnings across two years | docs/evidence/README.md,docs/evidence/water-loss-2025/README.md,docs/evidence/water-loss-2025/references.json,docs/evidence/water-loss-2025/scores.csv,docs/evidence/water-loss-2025/summary.json
