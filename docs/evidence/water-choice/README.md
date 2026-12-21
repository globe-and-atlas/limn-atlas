---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T12:42:17-06:00"
---

# Can the image tell us which water index failed?

**The selector was better at choosing between maps than at diagnosing a failure.** Four of eight calls correctly identified a sole failing index. Three flagged scenes failed with both methods. In one, both passed. Keep fixed NDWI as the default pending a larger test.

We locked 62 predictions and two exclusions from 16 new sites in local commit aac1ec4 before retrieving historical reference grids. Lake Winnipeg Q1 and Lake Burullus Q3 lacked a qualifying pass after 18 and 37 attempts respectively. The remaining 62 images cleared the reference minimum.

## Did the warning work?

| Reference outcome | Called NDWI failure | Called MNDWI failure | No call | Total |
|---|---:|---:|---:|---:|
| Only NDWI failed | 3 | 0 | 1 | 4 |
| Only MNDWI failed | 0 | 1 | 7 | 8 |
| Both failed | 0 | 3 | 8 | 11 |
| Both passed | 1 | 0 | 38 | 39 |

- **Warning.** Seven of eight warnings had at least one failure. The warning missed 16 of 23 scenes with a failure.
- **Diagnosis.** The rule got four of eight calls exactly right and identified four of twelve sole failures. It abstained 54 times. Always naming NDWI on the eight flagged images would get three right. Always naming MNDWI would get one. The larger-mask rule got three.
- **Forced comparison.** Without the warning threshold, the scene classifier favored the passing index in 11 of 12 sole failures. But it made 61 calls, including 50 where the two methods shared the same pass/fail outcome. The area rule chose correctly in only four of the twelve.
- **Study limits.** The primary rule missed the minimum number of calls (8 vs 10), sites with calls (5 vs 6), correct MNDWI diagnoses (1 vs 2), precision (50% vs 75%) and coverage (33% vs 50%). There were no severe NDWI misses like Peru. The only below-50% recall was MNDWI at Lake Malawi.

## Would switching improve the map?

| Policy | Scenes passing | Mean site pass rate | Mean balanced accuracy |
|---|---:|---:|---:|
| Fixed NDWI | 47/62 | 76.04% | 98.71% |
| Fixed MNDWI | 43/62 | 69.27% | 98.64% |
| NDWI or MNDWI pixel union | 34/62 | 55.21% | 99.15% |
| Larger water mask on warnings | 49/62 | 79.17% | 99.11% |
| Scene classifier on warnings | 50/62 | 80.73% | 99.16% |
| Scene classifier without gate | 50/62 | 80.73% | 99.33% |
| Oracle choosing either index | 51/62 | 82.29% | 99.34% |

Following the primary rule would switch four images to MNDWI. It rescued Laguna de Bay Q1, Lake Tai Q2 and Dal Lake Q3 without losing a pass. Dal Lake Q4 already passed. It missed the possible rescue at Lake Maracaibo Q2. Each site receives equal weight after averaging its eligible dates. The pass gain was 4.69 percentage points, with a 95% paired site bootstrap interval of 0 to 9.38 points (20,000 draws). The lower bound did not clear zero. The balanced accuracy gain was 0.45 points with interval 0 to 0.95 points.

### All eight warnings

The final two columns show balanced accuracy in percent. The comparison of which score was higher on each warning was **post hoc**. The selector favored the higher score eight times. Four observations came from Dal Lake. This result needs new sites before it can support an automatic choice.

| Site and quarter | Favored | Failed | NDWI | MNDWI |
|---|---|---|---:|---:|
| Laguna de Bay Q1 | MNDWI | NDWI | 88.81 | 99.64 |
| Lake Tai Q2 | MNDWI | NDWI | 91.95 | 99.16 |
| Dal Lake Q1 | NDWI | Both | 98.64 | 95.95 |
| Dal Lake Q2 | NDWI | MNDWI | 99.02 | 98.85 |
| Dal Lake Q3 | MNDWI | NDWI | 91.69 | 98.22 |
| Dal Lake Q4 | MNDWI | Neither | 95.40 | 99.45 |
| Lake Malawi Q4 | NDWI | Both | 93.76 | 65.07 |
| Lake Rotorua Q2 | NDWI | Both | 93.64 | 87.19 |

Lake Malawi illustrates the distinction. NDWI recovered 87.56% of mapped water versus 30.15% for MNDWI. The selector preferred NDWI correctly, but neither reached 90%. At Lake Naivasha in Q3 the indices disagreed on just 0.03% of their union, yet both exceeded the false alarm limit. Agreement alone cannot certify quality.

## How to interpret the calls

Each call predicts that **only** the named index fails. The map must find at least 90% of historically persistent water while flagging at most 1% of historically dry land to pass. Both can fail. A warning can then be useful even though naming one culprit is wrong. If both pass, an accusation also counts as wrong. Abstention means keep NDWI for the deployment comparison.

The warning fires when at least one in ten pixels marked water by either method receives different labels. The primary rule then favors the index with fewer pixel disagreements with [Sentinel-2 scene classification water, class 6](https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/scene-classification/). That layer already contains a classifier's interpretation of the imagery. It is an input, not the evaluation reference. The area rule uses the larger water mask after the same validity screening. A tie means abstain. Ungated comparisons choose even below 10% disagreement.

The [protocol](protocol.md) was locked locally in fad421e. Scoring was fixed in e4af189. The previous seasonal and adaptive sites informed the rules. Neither the new historical labels nor the site identities, coordinates or dates entered the choices. These local commits document sequence without independent timestamping.

## Scope and replay

Contains modified Copernicus Sentinel data (2021) via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a). We sampled 10 km squares at 20 m from the first qualifying pass in each calendar quarter under the [seasonal rules](../water-seasons/protocol.md). We compared against [JRC Global Surface Water](https://global-surface-water.appspot.com/) occurrence through 2020, excluding intermediate occurrence and pixels within 40 m of an opposite valid reference class. Eligibility requires 500 pixels per class. Historical agreement cannot establish same-day water extent. Sites are purposively selected. Four quarters from one site are correlated.

[Predictions](predictions.json) store which index was favored under closer and larger before applying the warning gate. [Scores](scores.csv) store the index **predicted to fail** under primary and area after applying the gate. [Reference digests](references.json) bind the predictions to the evaluation grids. [Summary](summary.json) includes confusion counts, exclusions, policy gains and paired intervals. Gain arrays list pass rate followed by balanced accuracy, in fractions. Balanced accuracy averages water recall and land specificity. The oracle uses the outcomes to select a passing method when possible. It is a retrospective ceiling for choosing between the two.

From the repository root with Python 3.13 and requirements-replay.txt installed, use a fresh scratch directory.

```sh
python3 -B execution/score_water_choice.py --out .tmp/disposable/choice-replay
python3 -B -m unittest discover -s tests -p 'test_water*.py'
```

Compare scores.csv and summary.json with this directory. The replay recomputes the predictions from valid bands and SCL water masks, checks them against the lock, then evaluates against archived occurrence grids. Source acquisitions are separate.
