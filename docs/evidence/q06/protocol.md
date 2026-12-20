---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T16:08:45-06:00"
---

# Q06 across spring seasons

At base 3f93700 the 2021 Q06 results are known. The site was selected because of two wins. This local plan precedes other years' optical searches, field predictions and joins. Annual sources and aggregate sowing bulletins may be inspected in advance. No external registration or independent key custodian.

## Replication

Use the original [Q06](../wheat-blind/sites.json) 16 km frame, EPSG:32619 bounds 272000 5168000 288000 5184000. Use 2019–2026, the eight most recent listed declaration years, with **2021 a positive control only**. Reuse its saved observations. Use the FADQ BDPPAD v03 parcel declarations specific to each year. Replicate the [original method](../wheat-blind/protocol.md) without a new site selection or substitution. Keep a single declared crop at 100%, BAA/BAH versus BPA/BPH, cultivable PAC, no affirmative mixed-grain flag, valid geometry entirely inside Q06, nominal 30 m inward buffer, at least five unique 20 m centers. Never propagate a crop label across years. Check 2021 membership and answers against the original study. Store new answer hashes separately from the key.

Use April 10–30, May 1–25, May 26–June 19 inclusive. Retain the original Earth Search order, masking, scale, mosaicking and formulas. Require 99% classification coverage and 80% SCL 4/5/6. Use positive six-band reflectances and SCL 4/5 on the intersection of the available dates. Require at least half the original centers and at least five. Save median field predictions and dates before joining crop labels. Keep unavailable windows missing. Distinguish service failures from no qualifying image. No performance-based exclusions. A complete year has three dates and at least ten fields per class. Show incomplete years separately, including exploratory scores for smaller groups if both classes are present. Do not use them for the primary verdict.

Within year and date rank winter above spring with half credit for ties. Compare simplified CCTTI against Atlas NDVI, SAVI and MSAVI2 as before. More than +0.01 AUC is a practical win. Below −0.01 is a loss, with one float64 epsilon tolerance at both boundaries. Primary outcome is the change from NDVI, the formula before the soil penalty. Also count simultaneous wins over the three. Give each complete held-out year equal weight. Report the annual mean across dates, window means and leave-one-year-out range. Report recurring practical advantage only for a window with simultaneous wins in at least two thirds of complete new years and positive mean gains against each standard. Require at least three complete new years. With fewer, report insufficient replication. Do not treat pixels, fields, dates or repeated years at one site as independent site replications.

## Timing and soil diagnostics

1. Follow exactly the same centers and winter–spring pairs across the three dates within a year. Report early minus late change in gain over NDVI. Track the percentage of retained centers classified as vegetation (SCL 4) per field then average by crop. Call this a greenness proxy. Compare the gain when the spring group has its lowest and highest vegetation fractions (first date breaks ties, skip zero range). Check directions across new years. Use regional spring wheat sowing reports only as contextual evidence. Neither source records emergence at a parcel.
2. Hold the soil penalty fixed at its April value at each center and multiply by the NDVI of each later date before taking field medians. Compare this ranking with the actual same-date adjustment. This separates changes in the optical penalty from changes in how a fixed penalty interacts with NDVI. The April spectrum also contains vegetation, residue and moisture. It cannot measure soil type directly.
3. Independently map the dominant IRDA soil series to the original interior centers. Assign a field only when a single known series covers more than half those centers. Exclude unmapped or undifferentiated areas from soil contrasts only. Compare changes in pair rankings within the same series and between different series. Report pair counts and how many fields contribute. Regard a subgroup with fewer than five distinct fields per crop or 25 pairs as sparse. Inspect whether gains follow the same series across years. Avoid interpreting a lack of matched pairs as evidence against soil effects.

Treat these as mechanism checks, without fitting a rule or inferring causation. Shared series do not hold management, drainage, soil moisture or date of emergence constant. No claim of direct emergence detection, causal soil attribution, novelty or operational readiness.
