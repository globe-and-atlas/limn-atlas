---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T14:31:10-06:00"
---

# Can one image warn that Sentinel-2 is flagging too much water?

**Yes, for historical map disagreement in this sample.** The rule caught 28 of 35 failures across 10 of the 12 affected sites. Seven of 35 warnings were false. Every failure was excess mapped land flagged as water. No scene fell below 90% water recall, so the test cannot tell us whether the rule detects missed water.

We locked 89 forecasts for 96 windows. Seven had no qualifying imagery. Four Chilika windows lacked reference land and Volta Q4 lacked reference water. This left 84 scenes at 23 new sites, with 35 of the original 39 warnings eligible for scoring. No sites were replaced.

![Quarterly warning results for coastal and inland sites](warnings.svg)

## How much did a warning tell us?

| Prediction | SCL failed | SCL passed | Failure frequency |
|---|---:|---:|---:|
| Warning | 28 | 7 | 80.0% |
| No warning | 7 | 42 | 14.3% |
| Whole test | 35 | 49 | 41.7% |

Precision was 80% (95% site bootstrap interval 58–100%). Failure recall was 80% (61–94%). The false warning rate among passing scenes was 14.3%. The continuous score ranked a failing scene above a passing scene 91.4% of the time, counting ties by half (AUROC 0.914, interval 0.820–0.980). Dropping each site in turn left precision between 77.4% and 87.1%, always above the corresponding failure frequency. The warning met the [prespecified criteria](protocol.md).

| Setting | Failures | Caught | False warnings | Precision | Failure recall |
|---|---:|---:|---:|---:|---:|
| Coastal | 25/41 | 22 | 6 | 78.6% | 88% |
| Inland | 10/43 | 6 | 1 | 85.7% | 60% |

Warnings clustered. Barataria Bay, Ciénaga Grande, Venice Lagoon and Lake Bardawil had four hits each. The rule missed both failures at Lake Taal. Patos Lagoon and Mar Menor accounted for six of the seven false warnings.

### Does the boundary condition help?

The simpler disagreement test caught 32 of 35 failures with ten false warnings (AUROC 0.919). The boundary test alone caught 30 with ten false warnings (AUROC 0.904). Combining them avoided three false warnings compared with disagreement alone but missed four extra failures. The evidence does not show that both inputs are required for useful ranking.

## Should we change the map?

A pass means at least 90% water recall and at most 1% land flagged. The pass count is raw. The percentages below weight sites equally.

| Policy | Passes | Pass rate | Water found | Land flagged | Balanced accuracy |
|---|---:|---:|---:|---:|---:|
| Direct SCL | 49/84 | 59.78% | 99.92% | 1.510% | 99.21% |
| Use NDWI on warnings | 63/84 | 75.00% | 99.46% | 0.755% | 99.35% |
| Remove disputed pixels on warnings | 69/84 | 81.52% | 99.87% | 0.631% | 99.62% |
| Remove disputed pixels everywhere, post hoc | 75/84 | 90.22% | 99.65% | 0.440% | 99.61% |

The planned correction keeps SCL water only where at least one index agrees on warned scenes. It rescued 20 scenes across nine sites, lost no passes and improved the mean site pass rate by 21.74 percentage points (95% paired interval +9.78 to +35.87). Balanced accuracy gained 0.41 points (+0.15 to +0.74). The correction met the study threshold but sacrificed 0.054 points of water recall on average.

A [follow-up comparison](sensitivity.json) applied the correction even without warnings. It gained six further passes, losing none, but water recall dropped another 0.21 points. Balanced accuracy barely changed. This control was added after seeing the main scores. It suggests the warning is useful for prioritizing review while its value as a prerequisite for correction remains unresolved. Test unconditional removal prospectively against direct SCL and conditional removal on new sites with date-matched labels before deployment.

## What the warning sees

The [locked rule](protocol.md) uses one Sentinel-2 scene. Water is [class 6](https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/scene-classification/) in the supplied [scene classification](https://sentiwiki.copernicus.eu/web/s2-processing). The warning requires both conditions below. Both denominators use the number of valid pixels SCL calls nonwater, with a minimum of one.

1. At least two SCL water pixels per 100 nonwater pixels fail both fixed index tests (NDWI and MNDWI above zero).
2. At least four water–land transitions occur per 100 nonwater pixels, counting horizontal and vertical neighbors once. Invalid neighbors contribute nothing.

The continuous score is the smaller of the two ratios relative to their respective cutoffs. A score of one triggers the warning. This is a ranking signal, not a probability. Scenes with little land can have high ratios.

We examined [209 earlier images](development.csv) to design the rule. All 21 failures involved excess land alarms. The rule caught 16 and raised 17 false warnings there. Those numbers are in-sample. Local commit fe0d2a9 fixed the rule and 24 new locations. Commit 7a99b42 fixed scoring before reference retrieval. Commit 99f50e5 recorded [individual warnings](warnings.json) and [imagery inputs](predictions.json) before fetching [reference grids](references.json). These commits document local order without external timestamping.

## Scope

Contains modified Copernicus Sentinel data (2021) via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a). We sampled one 10 km square per eligible quarter at 20 m. The [acquisition rules](../water-seasons/protocol.md) retain SCL 4/5/6 with positive optical bands. For Barataria Bay Q1, a legacy Earth Search asset required reading the original public JPEG 2000 object in the same search order. The fourth pass qualified.

We evaluated against [JRC Global Surface Water](https://global-surface-water.appspot.com/) occurrence through 2020. Reference water means at least 90% occurrence and dry land means zero. We excluded intermediate values and pixels within 40 m of an opposite valid class, with a minimum of 500 pixels per reference class. Historical disagreement may reflect actual change. We cannot verify water on the observation date or assess obscured pixels.

The first 12 areas deliberately sample difficult coastal settings. The other 12 are inland. The pooled failure frequency and warning precision should not be applied to arbitrary locations. Diagnostic rates pool eligible images. Intervention means weight sites equally after averaging their dates. Intervals use 20,000 paired resamples of whole sites. Balanced accuracy is the mean of water recall and land specificity.

## Replay

With Python 3.13 and requirements-replay.txt installed, run from the repository root into a fresh directory.

```sh
python3 -B execution/score_water_warning.py --out .tmp/disposable/warning-replay
python3 -B execution/render_water_warning.py --folder .tmp/disposable/warning-replay
python3 -B execution/water_warning_sensitivity.py --folder .tmp/disposable/warning-replay
python3 -B -m unittest discover -s tests -p 'test_water*.py'
```

Compare [scores.csv](scores.csv), [summary.json](summary.json) and [warnings.svg](warnings.svg) with the output. The replay validates the archived warning inputs and reconstructs outcomes. In scores.csv, land is the SCL nonwater denominator. reference_land is the historical dry-land denominator. The optional development table uses execution/water_warning_development.py with the four older private archives.
