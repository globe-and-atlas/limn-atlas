---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T12:45:00-06:00"
---

# Does choosing an index add value over the supplied water class?

Lock 18 new 10 km shoreline squares in execution/water_scl.py before retrieval. Four calendar quarters per site in 2021 under the [seasonal acquisition rules](../water-seasons/protocol.md). No replacements. Clear imagery and positive bands as in the [prior prediction trial](../water-choice/protocol.md). Commit the valid masks, bands, SCL water layer and choices before fetching JRC occurrence. Include eligible windows with at least 500 buffered reference pixels in each class. Report missing windows.

Compare direct SCL 6 against the unchanged selector on identical valid SCL 4/5/6 pixels. Default to fixed NDWI. Switch the entire scene to fixed MNDWI only if the two disagree on at least 10% of their nonempty water union and MNDWI disagrees with SCL 6 on strictly fewer valid pixels. Both indices use strict positive cuts. Include fixed NDWI and MNDWI separately. No threshold fitting. Score against historical JRC occurrence at least 90% versus zero, excluding centers within 40 m of an opposite valid class.

Primary outcome is the paired change in scene pass rate versus SCL. A pass requires at least 90% reference water recovered and at most 1% of reference land flagged. Average quarters within site then sites equally. Report gained and lost passes, balanced accuracy (mean recall and specificity), recall and false positives. Bootstrap 20,000 whole sites with replacement in roster order, default_rng(20261221), paired percentile 95% intervals. Repeat after dropping each site. Treat these as descriptive for the selected sites.

Require at least 12 eligible sites, at least three percentage points pass gain, a strictly positive lower interval bound, positive gain on each omission and no mean balanced accuracy loss to call the selector an improvement over SCL. Apply the same bar against fixed NDWI to attribute added value to switching. Require both for a default change. These are study choices. Also report direct SCL vs NDWI, number of switches and how often the preferred index ranks higher in balanced accuracy on flagged non-ties in the choice rule. These are secondary. Do not generalize to obscured pixels or same-day water extent.
