---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T10:24:00-06:00"
---

# Do water recommendations transfer?

Freeze this local protocol and the centers in execution/water_seasons.py before retrieval. Exclude the original three scenes from the test. Select ten inland and coastal landscapes by geography without inspecting scores. Use one 10 km square per center snapped down to the 20 m UTM grid. Use 2021 calendar quarters as seasonal samples. Local seasons vary by latitude. No replacements.

Use the original MEPSI pass and mask rules. First Earth Search Sentinel-2 L2A pass by lowest tile cloud then acquisition time, same-day platform mosaics, at least 99% coverage and 80% SCL 4/5/6. Keep SCL 4/5/6 with positive B02/03/04/05/08/11. Historical JRC occurrence at least 90% vs zero, excluding pixels within 40 m of the opposite class. Minimum 500 per class. Report missing windows. Stop on unresolved service errors.

Keep the three formulas from 3dc1355. Compare NDWI for AUC, WRI for water recall and NDWI for lowest land false-positive rate at their original cutoffs. Average available quarters within each site then average sites. Report each quarter separately and the complete-site subset. A recommendation retains its lead if its mean is best, with exact ties shared. To call a lead robust require at least six sites, strictly best in each quarter, unchanged on dropping each site and positive lower 95% paired percentile bounds against both alternatives for that priority. Resample whole sites 20,000 times with NumPy default_rng(20261221) in roster order. Intervals are descriptive, unadjusted for multiple comparisons. No claims of worldwide or same-day truth.
