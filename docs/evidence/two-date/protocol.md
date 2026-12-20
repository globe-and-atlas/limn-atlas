---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T16:53:43-06:00"
---

# Does the earlier soil adjustment improve the later wheat ranking?

Base a8c02c8. The [Q06 results](../q06/README.md) motivated this experiment. Only the annual field archives, record counts and previous Atlas test areas inform selection. Freeze this local plan, answer digest and [site roster](sites.json) before searching for new imagery. Seal field-level forecasts before matching the new crop codes. The key is locally accessible to the analyst. This tests geographic transfer under software masking, without independent custody or public preregistration.

## New sites

Use the eight archived [FADQ BDPPAD](https://www.fadq.qc.ca/documents/donnees/base-de-donnees-des-parcelles-et-productions-agricoles-declarees/) v03 years 2019–2026. Use the [previous declaration filter](../wheat-blind/protocol.md) for winter wheat BAA/BAH and spring wheat BPA/BPH. Use 16 km cells on the same 20 m UTM grids, valid polygons entirely inside the cell, nominal 30 m inward buffer, at least five interior pixel centers per field. Exclude cells with shared parcel centers.

Require at least 12 candidate fields per group. Rank cell-years by smaller class count then total count, both descending, with ties broken by ascending year, UTM zone, easting and northing. Take up to 16. Require center distances of 45 km from the 63 earlier US sites, 24 km from the eleven earlier Québec sites (including Q06) and 24 km from each newly selected site. The latter exceeds the diagonal of a 16 km square. One season per site, no replacements, no use of outcomes or optical properties in selection.

## Matched observations

Use one early image (April 10–May 10) and one later image (May 26–June 19) in each site's selected year. The extra ten days in the early window reflect the earlier trial's frequent April gaps and early May signal. The windows imply a minimum separation of 16 days. These are calendar windows, without a guarantee of soil exposure or emergence.

Use the original Earth Search Sentinel-2 L2A scene rule. Sort by tile cloud cover then acquisition time. Mosaic tiles from the same satellite and day. Use the first pass with 99% classification coverage and 80% SCL 4/5/6 across the frame. Retain attempted-pass history, retry service errors and keep missing dates missing. Keep centers that have SCL 4 or 5 and positive reflectance for B02, B03, B04, B05, B08 and B11 on both dates. Use the same centers for every method. Require at least five valid centers and at least half of each parcel's starting count. A site needs both dates and at least ten retained winter fields and ten spring fields. List exclusions. No substitutions or post-score exclusions.

## Scores fixed in advance

Use float32 surface reflectances and the [previous equations](../cctti-rivals/protocol.md). N, R, S and B stand for B08, B04, B11 and B02. For each date let NDVI = (N − R)/(N + R + 0.001), BSI = ((S + R) − (N + B))/((S + R) + (N + B) + 0.001) and multiplier = 1 − max(0, BSI).

- **Candidate** multiplies later NDVI by the earlier multiplier at the same center. This is the fixed-early calculation from Q06. No tuning.
- **Eight single-date controls** are NDVI, simplified CCTTI (same-date NDVI times same-date multiplier), SAVI with L = 0.5 and square-root MSAVI2, on both early and late images.
- **Generic two-date control** is the arithmetic mean of early and late NDVI at the same center.

Take the median score within each field after pixelwise arithmetic. No display gates or clipping. Use AUC per site, the fraction of all within-site winter–spring field pairs where the winter score is higher, giving half credit for ties. No classification threshold. Give sites equal weight.

## Decision

For each site take the candidate minus (1) the highest AUC of the eight single-date controls at that site and (2) the AUC of mean NDVI. The first comparison deliberately gives the singles hindsight. Also report each fixed control's mean AUC and paired difference, the best fixed single across sites, and the count of sites with a single-date AUC of at least 0.99. Keep those sites. A gain greater than 0.01 is a practical win, below −0.01 a loss. Endpoints are ties with a float64 epsilon of rounding tolerance.

With at least six eligible sites, draw 20,000 paired whole-site bootstrap resamples with replacement using sorted site IDs and NumPy default_rng(20261220). Use the same draws for both contrasts. Report two-sided 97.5% percentile intervals (1.25th and 98.75th percentiles, Bonferroni adjustment for two contrasts) and leave-one-site-out ranges. A consistent gain requires that contrast's lower bound above zero. Recommend switching only if both lower bounds exceed zero and the candidate beats **both** controls by more than 0.01 at two thirds or more of the sites simultaneously. Fewer than six eligible sites is inconclusive. No population inference, no soil attribution and no growth-stage diagnosis.
