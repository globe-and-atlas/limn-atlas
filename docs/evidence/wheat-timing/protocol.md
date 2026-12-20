---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T17:12:40-06:00"
---

# Can we choose the best simplified CCTTI observation at an unseen site?

Starting point 5b03fd3. Freeze this plan, [roster](sites.json), answer digest and [target days](forecast.json) before looking up new optical images. Freeze image choices and field predictions before joining declarations. This is a retrospective geographic holdout with local software masking. The analyst controls the key. There is no third-party registration or independent custody. Historical years overlap and some training observations postdate test observations.

## New sites

Use the same [FADQ BDPPAD declaration filter](../wheat-blind/protocol.md), [geometric preparation and ranking](../two-date/protocol.md) over 2019–26. At least 12 candidate fields per class, 16 km UTM squares, nominal 30 m inward buffer, at least five 20 m centers per parcel. Rank by smaller class then total count descending, then year, zone, easting and northing ascending. Take 18 separate locations, one year each. No replacements.

Keep 45 km from the 63 US centers. An initial count with 24 km spacing left only ten locations. Allow 22 km among the new and 27 previous Québec centers if their same-zone squares have no overlapping area. This permits diagonal neighbors. Across zones require 24 km. Selection uses declarations and geometry only. Neighbors may share weather, imagery and agricultural practice.

## Forecast

Fit only to 22 previously scored Québec locations with at least two simplified AUCs (ten original Q sites plus twelve paired T sites). Use the saved scores as they were evaluated, with their original windows and masks. Exclude repeated Q06 follow-ups. Previous timing exploration informed this test.

Use Open-Meteo ERA5-Land local daily mean air temperature at each center. Sum positive daily means in °C from March 1–31 of the site's year. From April 1 through June 19 accumulate the mean positive part for each month-day across 2014–18 at that location. Use no observed April–June temperature from the study year. This approximates spring progress, without claiming a physiological threshold or real-time data availability.

For a common target of 50 through 700 degree days in steps of five, choose the nearest expected heat total (rounded to eight decimals) within April 10–June 19. Prefer earlier ties. Evaluate by picking the closest previously sampled image to that target day. Separately fit a constant date over the same calendar span at one-day steps. Minimize mean site regret (highest observed simplified CCTTI AUC minus picked AUC). Choose the lower median of tied optimal grid points within 1e-12.

The fitted heat target is **230** and the fitted calendar target is **April 19**. That calendar choice must select the first available representative under these windows. Report both transparently as a single early benchmark. To test the value of adapting to the site, include a separate fixed **May 12** control, the lower median of the 18 predicted days rounded to calendar dates (check using the forecast). This control receives the same central timing without local variation.

## Observations and scores

Use one representative in each inclusive window, April 10–May 5, May 6–25 and May 26–June 19. Follow the previous Earth Search Sentinel-2 L2A pass rules, by catalog cloud then time, mosaicking same-platform same-day tiles. Require 99% scene classification coverage and 80% SCL 4/5/6 over the frame. Record failures. Select among available representatives by absolute calendar distance to each forecast, earlier ties. Earliest means first sampled date, not first clear overpass. These choices require knowing the available dates. We cannot identify a continuous-season optimum.

Across **all available dates** per site, keep exactly the same pixel centers with positive B02/03/04/05/08/11 and SCL 4 or 5. Require at least five centers and at least half the original centers per parcel. Require at least two dates and ten retained parcels in each of winter (BAA/BAH) and spring (BPA/BPH) wheat. List exclusions and describe the complete three-date subset separately.

Use the [prior float32 formulas](../two-date/protocol.md) for same-day simplified CCTTI, NDVI × (1 − max(0, BSI)), and descriptive NDVI. Take medians after computing pixel scores. Within-site AUC ranks winter fields above spring fields, ties half. Give sites equal weight. Report AUC, regret, exact best (including ties), within 0.01 of best (including exact), uniform random-date expected performance and the hindsight maximum. Use a float64 epsilon for margin roundoff. NDVI and complete-window comparisons are descriptive.

## Decision

Compare picked simplified AUC with (1) earliest and (2) fixed May 12. For at least six eligible sites, bootstrap paired whole sites in sorted ID order with NumPy default_rng(20261220), 20,000 common draws. Use 97.5% two-sided percentile intervals per contrast (1.25th and 98.75th percentiles for two comparisons). Report leave-one-site-out mean ranges. Fewer sites are inconclusive. Claim added value only if both lower endpoints are positive. Recommend using the predictor only if both mean gains also exceed 0.01 and at least two thirds of sites land within 0.01 of best. These checks address this sample, with no independent guarantee for future years, other regions, crop emergence or soil conditions.
