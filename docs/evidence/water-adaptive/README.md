---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T11:02:11-06:00"
---

# Can an image choose a better water cutoff?

Keep fixed NDWI as the starting point in this test. Using Otsu to choose NDWI's cutoff **reduced balanced accuracy by 2.11 percentage points** across ten new sites. The paired 95% site bootstrap interval was −5.37 to −0.11 points. Water recall gained 0.18 points while land false alarms rose 4.40 points, above our 0.5-point limit. Neither adaptive index met our rescue rule in both Peru and Egypt.

## New sites only

Ten locations across Canada, Italy, Guatemala, Chile, Ethiopia, Rwanda, Egypt, India, Indonesia and Australia contributed one image per 2021 quarter. All 40 qualified. A pass below means at least 90% of reference water found with at most 1% of reference land flagged. Using the rescue targets to count passes across the entire sample is descriptive.

| Method | Water found | Land flagged | Balanced accuracy | Scenes passing |
|---|---:|---:|---:|---:|
| Fixed NDWI | 98.35% | 0.29% | 99.03% | 38/40 |
| Otsu NDWI | 98.52% | 4.69% | 96.92% | 27/40 |
| Fixed MNDWI | 97.47% | 0.40% | 98.53% | 35/40 |
| Otsu MNDWI | 99.35% | 2.52% | 98.42% | 34/40 |
| Fixed WRI | 96.94% | 0.26% | 98.34% | 36/40 |
| Guarded | 98.47% | 0.34% | 99.07% | 37/40 |
| Union | 99.55% | 0.55% | 99.50% | 34/40 |

The union had the highest average balanced accuracy. Its advantage over fixed NDWI crossed zero in the site bootstrap (−0.18 to +1.61 points). It flagged 5.49% of mapped land at Lake Ontario in Q4. The guarded rule added little. Neither result supports an automatic change.

## Two severe NDWI misses

Each cell gives water found / land flagged. Peru was a known diagnostic case outside the averages. Egypt was the only fresh scene where fixed NDWI found less than half the mapped water.

| Method | Puno Bay, Peru · Feb 10 | Lake Qarun, Egypt · Nov 27 |
|---|---:|---:|
| Fixed NDWI | 8.55% / 0.003% | 48.90% / 0.193% |
| Otsu NDWI | 99.52% / 15.526% | 52.14% / 0.248% |
| Fixed MNDWI | 91.78% / 0.092% | 90.40% / 0.308% |
| Otsu MNDWI | 99.60% / 0.605% | 89.18% / 0.165% |
| Fixed WRI | 41.01% / 0.012% | 58.76% / 0.132% |
| Guarded | 91.37% / 0.080% | 51.97% / 0.221% |
| Union | 91.78% / 0.092% | 90.48% / 0.339% |

Puno's NDWI cutoff moved from zero to −0.1992. False alarms jumped from 3 to 17,065 out of 109,909 mapped land pixels. Adaptive MNDWI passed there. **Fixed MNDWI and the fixed union passed in both cases.** Neither adaptive method created a new below-50% miss, but they sometimes flagged large areas of land.

The opposite failure occurred at Lake Pichola, India on April 22. Fixed MNDWI found only 20.75% of mapped water while fixed NDWI found 97.16%. Both adaptive rules found 100% but flagged over 32% of mapped land. A useful next test would flag disagreement for review before switching methods. We have not tested such a trigger.

## Study design

We froze the [rules](protocol.md) and coordinates locally in 2a2a48c. We locked the scoring code in ffcc3ec after inspecting the known Peru case and before scoring the new sites. No changes to the guide rankings. The sites are purposive. The calendar quarters span different local seasons. The prior three pilot and nine seasonal sites do not enter these averages.

We used the [seasonal acquisition rules](../water-seasons/protocol.md) and Sentinel-2 L2A reflectance on a 20 m grid. Histograms include valid pixels from the full 10 km square, including pixels outside the reference classes. Otsu places a split between dark and bright groups in index space by maximizing between-group variance. The two index thresholds are independent. NDWI and MNDWI use the Atlas 0.001 denominator offset. The fixed rules use strict cuts at zero and WRI uses a strict ratio above one at original integer precision.

The guarded rule keeps fixed NDWI detections and adds pixels passing both adaptive NDWI and fixed MNDWI. Union simply accepts either fixed index. Balanced accuracy gives equal weight to water recall and land specificity. We average within each site before averaging sites. Paired intervals resample whole sites 20,000 times. Only the NDWI comparison was primary. The other comparisons are descriptive.

We evaluated against [JRC Global Surface Water](https://global-surface-water.appspot.com/) occurrence through 2020, comparing persistent water with historically dry land. The reference excludes variable water and a 40 m buffer around the opposite valid class. Agreement does not confirm the water extent on the observation date. A threshold can recover historical water while misclassifying actual conditions. Contains modified Copernicus Sentinel data (2021) via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a).

## Replay

With Python 3.13 and requirements-replay.txt installed, run from the repository root.

```sh
python3 -B execution/score_water_adaptive.py --out .tmp/disposable/adaptive-replay
python3 -B -m unittest discover -s tests -p 'test_water*.py'
```

Compare [scores.csv](scores.csv) and [summary.json](summary.json) to the replay outputs. The [inventory](inventory.json) records scene identifiers, exclusions and SHA-256 digests. The offline inputs in evidence/water-adaptive include valid bands and reference classes. A zero class enters the histogram only. The private source grids are separate. New W06 represents Lake Kivu. Peru-Q1 is the old seasonal W06-Q1.
