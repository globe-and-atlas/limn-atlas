---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T12:29:00-06:00"
---

# Predict a failing index before seeing reference maps

Freeze the 16 new shoreline centers in execution/water_choice.py locally before retrieval. Four 2021 calendar quarters per site. No replacements. Use the [seasonal protocol](../water-seasons/protocol.md) for imagery, 20 m masks and historical labels. Keep eligible quarters only, requiring at least 500 pixels per reference class. Lock predictions for every retrieved image before collecting JRC labels. No site name, location, season or occurrence in the predictors. Prior seasonal and adaptive scenes informed rule design only.

Use strict NDWI and MNDWI > 0 on valid pixels. Flag if the two water masks disagree on at least 10% of their union (empty union means no flag). For flagged scenes the primary selector favors the mask with fewer pixel differences from Sentinel-2 L2A scene classification water (SCL 6), predicting the other fails. This uses a supplied classification of the same imagery. The simpler band-only comparator favors the mask with more water. Ties or no flag mean abstain. Fall back to NDWI when abstaining. Also assess ungated choices as diagnostics.

A pass requires at least 90% recall and at most 1% land false positives. Failure means either bound is missed. Report detection of at least one failure, joint failures, exclusive failures, false warnings and abstentions. Primary precision is exact exclusive calls divided by calls, counting both-pass and both-fail calls as wrong. Coverage of exclusive failures is correct calls divided by exclusive failures. Separately report direction on called exclusive failures, class-specific counts and severe misses (recall below 50%). Compare same flagged scenes to always predicting the same index fails. Require at least ten primary calls spanning six sites, at least two correct calls per direction, precision at least 75%, coverage at least 50% and precision above both constant directions to call identification promising.

For deployment compare the primary fallback policy to fixed NDWI using paired within-scene pass differences, averaged within site then equally across sites. Report MNDWI, larger mask, fixed union and oracle choosing a passing index if available. Also summarize balanced accuracy (mean recall and specificity). Require identification success and a positive lower 95% paired whole-site percentile bound for pass gain with no mean balanced accuracy loss to recommend switching. Use 20,000 resamples in roster order with NumPy default_rng(20261221). Only one primary rule. Historical map agreement does not establish same-day conditions.
