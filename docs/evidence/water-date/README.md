---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T19:01:23-06:00"
---

# Does removing disputed water help on the day of observation?

**Keep Sentinel-2's supplied water mask as the default.** Applying the correction everywhere removed substantial water that a second satellite also detected. Warning-only correction had a much smaller cost but only two warnings could be evaluated. Neither approach cleared the [criteria set before retrieval](protocol.md).

This trial tested the [previous exploratory result](../water-warning/README.md) on new Australian sites, in a different year, using same-day Landsat in place of historical water occurrence. Because all three factors changed, we cannot attribute the different result to the reference alone.

## Same clear pixels, three decisions

The baseline is Sentinel-2 L2A scene classification (SCL) class 6. The correction removes a water pixel if neither fixed NDWI nor fixed MNDWI exceeds zero. The conditional version does so only on scenes flagged by the [previous warning rule](../water-warning/protocol.md). A pass requires at least 90% of Landsat wet pixels found and no more than 1% of Landsat dry pixels flagged. Balanced accuracy averages wet recall and dry specificity.

### Primary result with the 40 m shoreline buffer

| Method | Passes | Site pass rate | Wet recall | Dry pixels flagged | Balanced accuracy |
|---|---:|---:|---:|---:|---:|
| Supplied SCL | 26/30 | 86.84% | 99.91% | 0.69% | 99.61% |
| Correct on warnings | 27/30 | 89.47% | 99.90% | 0.54% | 99.68% |
| Always correct | 27/30 | 86.84% | 98.89% | 0.36% | 99.27% |

Pass counts are raw. Percentages average dates within each site, then weight the 19 sites equally. Intervals below are paired whole-site percentile intervals from 20,000 resamples.

- Always correcting gained Moreton Bay H2 and Lake Dumbleyung H1 but lost Derwent H2. Derwent had just one eligible date and the other two sites had two each. The site-weighted gain was exactly zero (95% interval −13.16 to +10.53 percentage points). Wet recall fell 1.02 points, beyond the prespecified 0.5-point limit.
- Correcting on warnings gained Moreton Bay H2 without losing a pass. The gain was 2.63 points (0 to +7.89) and vanished without Moreton Bay. The two eligible warnings both identified failures, but the rule missed two of four failures. Only two of the five sealed warnings qualified. That is too little evidence to estimate warning reliability here.

## What was removed?

![Landsat wet and dry classifications under removed Sentinel water pixels](changes.svg)

These three examples were selected after scoring. The two largest losses account for 94.7% of the 16,951 Landsat-wet pixels removed by unconditional correction outside the buffer. Neither triggered a warning. Derwent wet recall fell from nearly 100% to 88.75%. At Moreton Bay the warning fired and dry false positives fell from 1.15% to 0.07%.

| Location relative to shoreline | Always remove, wet | Always remove, dry | On warnings, wet | On warnings, dry |
|---|---:|---:|---:|---:|
| Beyond buffer | 16,951 | 11,035 | 281 | 3,365 |
| Within buffer | 8,892 | 20,207 | 1,250 | 3,309 |

Counts use 20 m analysis grid cells pooled across acquisitions. They are neither independent observations nor unique surface areas.

### Sensitivity including shorelines

| Method | Passes | Site pass rate | Wet recall | Dry pixels flagged | Balanced accuracy |
|---|---:|---:|---:|---:|---:|
| Supplied SCL | 15/30 | 52.63% | 98.97% | 1.69% | 98.64% |
| Correct on warnings | 15/30 | 52.63% | 98.92% | 1.43% | 98.75% |
| Always correct | 26/30 | 84.21% | 97.60% | 0.79% | 98.41% |

Always correcting improved site pass rate by 31.58 points (+13.16 to +52.63). It also lost 1.37 points of wet recall and 0.24 points of mean balanced accuracy. The strict land cutoff rewards removal at boundaries, where geolocation, mixed pixels and sensor resolution can also affect agreement. The pass count alone overstates the benefit.

## Acquisition and exclusions

Local commit fcd8c97 fixed 24 centers and the match rules. ce9f65f locked scoring. 74bf37f sealed [predictions and acquisition histories](predictions.json) before Landsat water rasters were fetched. Only catalog metadata was used for pairing. The two halves of 2024 provided 48 windows. Eildon H2 lacked qualifying imagery. Of 47 pairs, 17 failed the reference coverage screen, including nine all-no-data grids. No dates were substituted. The [summary](summary.json) gives each exclusion.

The remaining 30 pairs were 9.9 to 23.5 minutes apart (median 17.3). Twelve pairs crossed UTC midnight but were on the same local date. We sampled single 10 km squares at 20 m. Both tests use clear observations in both products. Primary scoring excludes centers within 40 m of the opposite valid Landsat class. The sensitivity adds those centers back on the same dates.

Contains modified Copernicus Sentinel data (2024) via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a). Reference grids adapted from [DEA Water Observations (Landsat)](https://knowledge.dea.ga.gov.au/data/product/dea-water-observations-landsat/), Geoscience Australia, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We reprojected the 30 m water band to the Sentinel grid using nearest neighbors and retained only [clear wet 128 and clear dry 0](https://knowledge.dea.ga.gov.au/notebooks/DEA_products/DEA_Water_Observations/). Landsat is a separate optical observation and automated classification. Neither product supplies field truth. The selected Australian scenes cannot establish worldwide performance or the cause of individual disagreements.

## Offline replay

From the repository root with Python 3.13 and requirements-replay.txt installed, use a fresh output folder.

```sh
python3 -B execution/score_water_date.py --out .tmp/disposable/date-replay
python3 -B execution/render_water_date.py --folder .tmp/disposable/date-replay
python3 -B -m unittest discover -s tests -p 'test_water*.py'
```

Compare [scores.csv](scores.csv), [summary.json](summary.json) and [changes.svg](changes.svg) with the replay. The offline inputs are in evidence/water-date. [Reference digests](references.json) bind the derived grids to the prediction lock. Full and interior rows describe the same pair and must not be counted as separate dates.
