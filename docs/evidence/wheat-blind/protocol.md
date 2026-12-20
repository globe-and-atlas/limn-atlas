---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T15:44:20-06:00"
---

# Does the Montana wheat result transfer to declared fields?

Local test plan on base b329552, fixed after selecting the declarations and before searching for Sentinel scenes. Earlier Atlas results, Québec crop counts and aggregate sowing calendars were known. No new field imagery or index scores were examined. This is a computationally masked comparison. The analyst can access the key, so the label separation and ordering rely on code, hashes and local Git history. This is not a third-party preregistration.

## Reference and sites

Use La Financière agricole du Québec's [2021 BDPPAD v03](https://www.fadq.qc.ca/fileadmin/geo4tb/BDPPAD/BDPPAD_V03_2021.zip) annual client declarations. Check the four descriptions against the codes. Single cultivable parcel, one production covering 100%, no affirmative mixed-grain flag. Keep blank flags as unknown. Winter wheat BAA/BAH and spring wheat BPA/BPH. Exclude seed wheat without season. The annual label need not describe what is visible on a spring date.

Use [the frozen roster](sites.json) and [parcel selection code](../../../execution/wheat_fields.py). Assign valid polygons to their centroid's UTM zone. Use 16 km grid cells aligned to multiples of 16,000 m. Require the entire parcel inside the cell and at least five 20 m pixel centers inside a 30 m inward buffer. Eliminate shared centers. Order cells by the smaller class count, then total count, both descending, then grid coordinates. Require at least 15 fields per class before image screening. Keep up to 12 sites with centers at least 32 km apart and 45 km from earlier CCTTI centers. The resulting 11 sites have 715 fields. The roster commits to the separate answer file by SHA-256. No replacement sites.

## Dates and masking

Use Earth Search Sentinel-2 L2A in 2021 for three inclusive windows. Early is April 10–30, middle is May 1–25, late is May 26–June 19. These span the spring sowing period. For each window take the first qualifying pass in the original Atlas order of tile cloud cover, then acquisition time. Combine tiles on a single satellite and date. Require at least 99% scene classification coverage and 80% SCL 4/5/6 across the frame. Record rejected passes. Retry service failures. Never substitute a different date after scoring.

Use the Atlas 20 m grid, averaged optical values and nearest SCL. Keep positive B02, B03, B04, B05, B08 and B11 reflectances with SCL 4 or 5 on each selected date. Intersect centers across dates so exactly the same pixels enter the per-field scores. Keep fields with at least five such centers and at least half their original centers. Sites with fewer than three qualifying windows are excluded from the primary comparison. Report their available windows separately. Require at least 10 retained fields of each crop per site. Report all exclusions.

Use the [frozen rivals formulas](../cctti-rivals/protocol.md). At each center compute simplified CCTTI, Atlas NDVI, SAVI (L = 0.5) and square-root MSAVI2 in float32 reflectance. Take the median of each index within field and date. No display threshold, gain, clipping or tuning. Commit masked field predictions for every selected site and date before the new answer key enters the scoring step. The optical code may read geometry and anonymous field IDs only. Exclude no site on visual appearance or performance.

## Evaluation

Within site and date compute the probability that winter wheat outranks spring wheat, giving half credit for ties. Each parcel counts once. Evaluate changes in AUC from each standard. Average over three dates within site and then over sites with equal weights. Report per-window performance, the range of leave-one-site-out changes and practical wins, ties and losses. A practical win requires more than +0.01 AUC, a loss less than −0.01. Treat exact endpoints as ties with one float64 epsilon of rounding tolerance. A simultaneous win must clear all three.

With at least six complete sites, use 20,000 draws of whole sites with replacement (NumPy default_rng 20261220, sorted IDs, same draw for every contrast). Use two-sided 98.3333% percentile intervals for the three primary differences (tails 2.5/3 percent). Require the lower endpoint above zero against each rival and positive mean gains in all three windows to claim a consistent advantage. Separately, require simultaneous wins at two thirds of eligible sites in each window for practical adoption. Fewer than six complete sites is inconclusive. If incomplete, also show descriptive results for sites with two dates meeting the same field rules. No population inference. Shared weather, neighboring sites, repeated dates, one season and a different region limit transfer.

The primary question concerns declared winter and spring wheat. It cannot establish planting day, growth stage, cover-crop management, termination or an agronomic diagnosis.
