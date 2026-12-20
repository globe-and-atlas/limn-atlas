---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T12:19:10-06:00"
---

# Can the image tell us when the soil adjustment will help?

Local prospective plan on 469f6c2. The prior 23 scene scores are known. No observations at the following locations have been acquired or checked for this test. Use the CCTTI soil-only variant and NDVI from the [transfer protocol](../cctti-transfer/protocol.md) unchanged.

## Decision before labels

Use full Sentinel-2 L2A frames. On the 20 m grid sample rows and columns numbered 2, 7, 12, … from zero. Keep SCL 4 or 5 with six positive optical bands. Do not use a crop mask, target prevalence or annual class labels in prediction. Require 500 sampled land pixels. Compute the fraction of sampled land with BSI > 0 and 0.10 ≤ NDVI < 0.40. This approximates sparse to moderate vegetation over an exposed surface. It does not directly measure soil, canopy or moisture. Predictions may be affected by residue or built surfaces.

Use the adjustment when that fraction is at least 0.7098001154189182, the median over the 23 spring 2022–23 development scenes. Otherwise retain NDVI. The condition was motivated by the original results. No optimization on the new locations. Freeze a dated set of predictions separately before calculating new AUCs. Crop layers can download in parallel but must stay out of the decision.

## Test frames

One spring pass per location in **2020 and 2021**, both previously unused seasons. These are purposively selected US agricultural frames outside the 15 original and development frames. The coordinates name a nearby place. No score-based replacements. The same 24 locations repeat across years.

| Key | Region | Latitude | Longitude | Start MM-DD | End MM-DD |
|---|---|---:|---:|---|---|
| GTF | Great Falls MT | 47.65 | -111.38 | 04-01 | 05-15 |
| WIN | Winner SD | 43.45 | -99.82 | 04-01 | 05-15 |
| PIR | Onida SD | 44.70 | -100.08 | 04-01 | 05-15 |
| SID | Sidney NE | 41.25 | -102.98 | 03-15 | 04-30 |
| MCC | McCook NE | 40.28 | -100.67 | 03-15 | 04-30 |
| YUM | Yuma CO | 40.10 | -102.74 | 03-15 | 04-30 |
| HAY | Hays KS | 38.87 | -99.51 | 03-15 | 04-30 |
| MCP | McPherson KS | 38.30 | -97.75 | 03-15 | 04-30 |
| GAR | Garden City KS | 38.08 | -100.86 | 03-15 | 04-30 |
| ALT | Altus OK | 34.69 | -99.33 | 03-01 | 04-15 |
| PER | Perryton TX | 36.29 | -100.78 | 03-01 | 04-15 |
| VER | Vernon TX | 34.15 | -99.38 | 03-01 | 04-15 |
| JON | Jonesboro AR | 35.78 | -90.52 | 03-01 | 04-15 |
| DYE | Dyersburg TN | 36.08 | -89.47 | 03-01 | 04-15 |
| BOW | Bowling Green KY | 36.89 | -86.57 | 03-01 | 04-15 |
| VAN | Vandalia IL | 38.90 | -89.23 | 03-15 | 04-30 |
| BEL | Belleville IL | 38.46 | -89.84 | 03-15 | 04-30 |
| VIN | Vincennes IN | 38.73 | -87.47 | 03-15 | 04-30 |
| FOR | Fort Wayne IN | 41.15 | -84.94 | 03-15 | 04-30 |
| FIN | Bucyrus OH | 40.84 | -82.93 | 03-15 | 04-30 |
| SAG | Saginaw MI | 43.35 | -83.90 | 04-01 | 05-15 |
| DOV | Dover DE | 39.08 | -75.63 | 03-15 | 04-30 |
| SAL | Salisbury MD | 38.32 | -75.47 | 03-15 | 04-30 |
| KIN | Kinston NC | 35.33 | -77.72 | 03-01 | 04-15 |

Use score_reference_maps.frame_for and pick_scene with the original 20 km frames, lowest tile cloud then earliest acquisition, 99% coverage, 80% SCL 4/5/6. Preserve rejected passes. Use same-year USDA Cropland Data Layer interiors on the same grid, original winter cereal codes against the original comparison codes, radius 60 m and SCL 4/5/6 with positive optical values. Require at least 500 pixels per class. Retry downloads. Report exclusions. An unresolved retrieval is missing, never a negative result.

## Analysis

Use paired AUC difference D = adjusted minus NDVI, half credit for ties. Assign one vote per eligible frame within year. Compare high and low condition groups by mean D. The primary effect is the equal-year average of these two high-minus-low contrasts. Require at least five eligible locations per group per year. Claim predictable enrichment only if both yearly contrasts are positive and the pooled 95% interval excludes zero on the positive side. Also report mean D by group, positive counts, practical wins (>0.01), losses (<−0.01), ties, continuous Spearman correlations by year and leave-one-location-out sensitivity. Require wins on at least two thirds of high frames in each year to call the high condition practically successful.

Separately compare the frozen selection rule to always NDVI and always adjusted. Use paired differences averaged equally across years. To recommend switching require a positive 95% lower bound against each constant policy with positive means in both years. Report hindsight best-of-two as an upper bound. For intervals resample eligible location IDs 20,000 times with replacement, using NumPy default_rng(20261220) over sorted IDs. Carry the two years together and discard replicates missing a required group. No pixel bootstrap. These purposive samples support exploratory intervals only.

Secondary diagnostics cannot rescue the primary result. Compare BSI-positive share and NDVI ≥ 0.40 share separately as rank predictors. If obtainable, use ISRIC SoilGrids mean clay (0–5 cm) as a separate, modeled soil attribute. Compare site-level gain versus mean mapped clay, and split the high and low signal groups at the median clay across unique frames. Use coverage of at least half the footprint for clay diagnostics only. Never use mapped clay to tune this rule. Do not infer causes, actual crop management or a validated field measurement.
