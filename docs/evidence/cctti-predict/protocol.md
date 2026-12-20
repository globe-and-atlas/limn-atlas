---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T14:02:57-06:00"
---

# Predicting gains against both soil-adjusted references

Local plan at 3d9bcba. The 2020–21 SAVI and MSAVI2 scores at the 24 rivals sites are known. We inspected six of those images to develop a signal. On CON and LEW in Montana, dimmer winter crops among pairs tied on greenness coincided with wins. On LIM in Colorado, brighter ones coincided with a loss. Label-based observations can explain cases but cannot enter a forecast. The three sites and their two years are development data. Never count them in test performance.

## One image-only rule

Use the same 20 km frame, sampling rows and columns 2, 7, 12, … on the 20 m grid. Use SCL 4 or 5 with all six reflectances positive. With N = B08 and R = B04 as float32 reflectance, let D = (N − R)/(N + R + 0.001) and brightness = N + R. Predict a win when both conditions hold.

- The 75th percentile of D across sampled valid land is below 0.30.
- The Spearman correlation between D and brightness among sampled pixels with 0.05 < D < 0.35 is below −0.25.

The first condition asks for a mostly low-greenness frame. The second asks for brighter pixels to tend to look less green. If fewer than 500 land pixels or 500 pixels in the subset, or undefined correlation, predict no win. Both round cutoffs were chosen after looking at the six development images. No fitting or changing thresholds during the evaluation. Use no crop boundaries, crop labels, state names or outcomes for prediction. Freeze predictions before scoring each cohort.

## Two tests

1. **Geographic test.** Use the archived [conditions](../cctti-conditions/protocol.md) and [transfer](../cctti-transfer/protocol.md) cohorts, with their original dates, masks and exclusions. The 69 eligible images at 36 locations already have known NDVI and simplified scores. SAVI and MSAVI2 have not been scored there for this work. This is a retrospective test of a new comparison. Use the existing full-scene land samples. Report the flagged Bucyrus image omission separately as a sensitivity check.
2. **Time test.** Return to exactly the three [rivals](../cctti-rivals/protocol.md) centers in 2022 and 2023, preserving the original windows for each site, first qualifying pass, image masks, USDA CDL field rules, 60 m buffer and minimum class sizes. Same Sentinel-2 Earth Search source. Use direct USDA CropScape annual rasters as in the 2022–23 transfer study. No replacements. Record failures or exclusions. Freeze before new acquisition. This is a prospective test on different images of known places. Report it separately with counts only for inference.

## Decisions

Use the [rivals formulas](../cctti-rivals/protocol.md) and paired AUC. Primary target is the smaller of the two gains over SAVI and MSAVI2, equivalently the gain over whichever of those two scores higher on that image. A hit requires this value to exceed 0.01, allowing one float64 epsilon for boundary subtraction. Report actual wins, flagged wins, false alarms, misses, precision and recall. Report a zero denominator as unavailable. Also report the mean gain in flagged and unflagged cases and both comparisons separately.

To call the rule predictive in the geographic test require at least five distinct flagged locations, a higher practical win rate in the flagged group with a 95% interval for the difference entirely above zero, and a higher rate in both cohorts separately. Report whether both precision and recall reach one half. Fewer than five positive outcomes or fewer than five flagged locations makes the rare-event test inconclusive. Report counts even then.

Test two policies separately, using simplified CCTTI when flagged and otherwise staying with SAVI or MSAVI2 respectively. Report each versus always choosing simplified CCTTI, SAVI, MSAVI2 or NDVI. Require positive mean differences against all four constant choices, with 97.5% intervals above zero for each comparison, to recommend a switch. The existing NDVI scores make that part descriptive. Do not use hindsight to choose the fallback.

Weight eligible images equally in pooled means. Report the cohorts separately. Use 20,000 nonparametric bootstrap draws of locations with replacement within cohort, sorted by code in 2020–21 then 2022–23, NumPy default_rng(20261220). Keep each location's available years together. Discard and count draws missing a required group for the rate difference. No interval if fewer than 95% of draws are usable. These are selected locations and annual crop labels. No inference about field-level moisture, actual crop growth stage, or termination dates.
