---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T14:19:50-06:00"
---

# Can a single image warn that SCL will fail?

Prior studies (seasonal, adaptive, choice and direct SCL) supply 209 eligible development images. Inspection showed 21 SCL failures, all above the land false-positive limit. Freeze the following heuristic locally before acquiring 24 new 10 km squares in execution/water_warning.py. First 12 are a deliberate challenge sample of lagoons, estuaries and deltas, next 12 are inland comparisons. No replacement. Apply the [same acquisition and reference rules](../water-seasons/protocol.md) to four 2021 quarters. Commit warnings before obtaining JRC grids. No dates, site IDs, external maps or reference labels enter decisions.

On valid SCL 4/5/6 pixels with six positive optical bands, W is class 6, N and M are fixed NDWI and MNDWI above zero. L is the number of valid nonwater pixels according to SCL (minimum denominator 1). D counts W pixels rejected by both N and M. E counts horizontal and vertical neighbor pairs with opposite W states and both members valid, each pair once.

Primary warning requires both D/L at least 2% and E/L at least 4%. Continuous score is min(D/L divided by 0.02, E/L divided by 0.04). Compare D alone and E alone at those thresholds. On warnings test removing just D pixels from W. Also compare replacing W with fixed NDWI on warnings. No tuning on the new sites.

Score failure as historical water recall below 90% or land false positives above 1% against JRC occurrence through 2020 under the previous buffers and minimum 500 per reference class. Count both failure types. Target is failure of the supplied mask before any intervention. Primary measures are failure recall and warning precision. Report prevalence, false warning rate, specificity, counts, continuous AUROC, strata and omission sensitivity. Pool eligible images for diagnostic rates. Report sites with a detected failure and sites with failures. Bootstrap whole sites in roster order with replacement 20,000 times (NumPy default_rng 20261221), paired percentile 95% intervals. Report undefined draws separately.

Call the warning promising with at least 10 failures across at least 5 sites, detections at 4 or more sites, at least 60% recall and 50% precision, precision above prevalence after dropping each site, and lower AUROC bound above 0.5. Treat these as exploratory thresholds. For automatic removal additionally require a positive lower paired bound on pass gain over unchanged SCL and no mean balanced accuracy loss, averaging dates within site then sites equally. Report gains, losses, water recall and land errors. The comparison concerns historical agreement on valid pixels, not current conditions or a representative global sample.
