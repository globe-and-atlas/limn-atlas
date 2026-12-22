---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T12:52:48-06:00"
---

# Does the water selector beat direct Sentinel-2 classification?

**Use direct SCL first for this task.** The selector ranked the two indices correctly on eight warnings but added no demonstrated value over using the supplied water class. It improved on fixed NDWI in two images at one site. Neither comparison cleared the [decision rule](protocol.md). The [water guide](../../water.html) now distinguishes this comparison from the separate index rankings.

## Held-out results

We tested 71 images from 18 new sites. Bhopal Q3 failed the imagery screen after 18 passes. No further windows were excluded. A pass requires at least 90% of mapped water detected with at most 1% of mapped land flagged. Counts are raw. Percentages give each site equal weight.

| Method | Passes | Pass rate | Balanced accuracy | Water found | Land flagged |
|---|---:|---:|---:|---:|---:|
| Direct SCL 6 | 67/71 | 94.44% | 99.80% | 99.91% | 0.317% |
| Selector | 66/71 | 93.06% | 98.80% | 97.93% | 0.335% |
| Fixed NDWI | 64/71 | 90.28% | 97.90% | 96.12% | 0.327% |
| Fixed MNDWI | 62/71 | 87.50% | 98.40% | 97.68% | 0.884% |

Paired changes in percentage points with 95% site bootstrap intervals follow. The pass-rate difference versus SCL is uncertain. Balanced accuracy favors SCL.

| Difference | Pass rate | Balanced accuracy |
|---|---:|---:|
| Selector minus SCL | −1.39 [−13.89, +13.89] | −1.00 [−2.49, −0.19] |
| Selector minus NDWI | +2.78 [0, +8.33] | +0.90 [0, +2.65] |
| SCL minus NDWI | +4.17 [−11.11, +18.06] | +1.90 [+0.26, +4.30] |

## What changed the answer?

- **Lake Manzala, Egypt** accounted for all four selector passes where SCL failed. SCL flagged 1.03% to 2.09% of reference land. Fixed NDWI passed there in all four quarters too. This is a local advantage of the indices, with no extra passes from switching.
- **Lake Tahoe, Lake Van and Lake Kasumigaura** accounted for five SCL passes where the selector failed. At Tahoe Q1, NDWI found 19.32% of mapped water and MNDWI found 19.30%. SCL found essentially 100%. Both Kasumigaura misses were close to the land limit at about 1.01%.
- **Lake Okeechobee, USA** accounted for both added passes over fixed NDWI. The selector switched to MNDWI four times, including Manzala and Bhopal Q2 where both indices passed. Dropping Okeechobee eliminates the pass gain. SCL passed both Okeechobee scenes independently.

Even a retrospective choice that always picked a passing index when available could pass only 67 of 71 scenes. Four failed both indices. This exploratory ceiling applies only to choosing between these fixed masks on this sample. The single missed opportunity was Kasumigaura Q3.

## Did the earlier eight-for-eight result repeat?

Yes. The [prior observation](../water-choice/README.md) was exploratory. We specified this check in advance for these new sites. All eight warnings favored the index with higher balanced accuracy, across five locations. In just three of those eight images the selected index also beat SCL on that metric. No warning tied. Balanced accuracy is shown below in percent.

| Site | Quarter | Selected | NDWI | MNDWI | SCL |
|---|---|---|---:|---:|---:|
| Okeechobee | Q1 | MNDWI | 52.613 | 99.948 | 99.959 |
| Okeechobee | Q2 | MNDWI | 85.281 | 99.161 | 99.961 |
| Tahoe | Q1 | NDWI | 59.345 | 50.861 | 99.778 |
| Tahoe | Q2 | NDWI | 87.397 | 74.371 | 99.923 |
| Manzala | Q2 | MNDWI | 95.550 | 99.275 | 99.256 |
| Bhopal | Q1 | NDWI | 99.773 | 99.661 | 99.574 |
| Bhopal | Q2 | MNDWI | 99.856 | 99.863 | 99.729 |
| Kasumigaura | Q1 | NDWI | 99.469 | 98.351 | 99.727 |

The remaining research question is whether imagery can identify SCL errors before switching away from SCL. All four SCL failures occurred at the same lake. A rule designed from that pattern would require independent failures elsewhere.

## Trial design and limitations

The [protocol](protocol.md) and centers were fixed locally in 3370a88. Scoring was locked in 5c049ba. The [forecasts](predictions.json) and [choices](decisions.json) were committed in f3a6374 before retrieving [reference grids](references.json). These commits document local sequencing. Sites were selected for geographic variety. No prior trial site entered the new averages.

Contains modified Copernicus Sentinel data (2021), acquired from [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a). Each site contributes one 10 km square per eligible calendar quarter at 20 m. We compare the [supplied scene classification](https://sentiwiki.copernicus.eu/web/s2-processing) water mask ([class 6](https://custom-scripts.sentinel-hub.com/custom-scripts/sentinel-2/scene-classification/)) directly against the selected index and each fixed index. SCL is both an input to the selector and the comparator. The common screen includes only SCL 4/5/6 and positive values in the six optical bands. This tests the water decision on retained pixels. It cannot assess what the screen excluded.

The selector uses NDWI > 0 unless the indices disagree on at least 10% of the pixels either labels water and MNDWI > 0 agrees with SCL more often across valid pixels. A switch affects the entire scene. Choices use no historical occurrence values.

The [reference](https://global-surface-water.appspot.com/) is JRC occurrence through 2020, comparing at least 90% occurrence with zero. We exclude intermediate occurrence and pixels within 40 m of an opposite valid class. Each class needs at least 500 pixels. This tests agreement with persistent water and historically dry land. It cannot verify same-day extent or seasonal flooding. Balanced accuracy is the average of water recall and land specificity. We average eligible quarters within sites before averaging sites. Percentile intervals resample whole sites in pairs 20,000 times. They describe sensitivity to this collection of sites.

## Reproduce

From the repository root with Python 3.13 and requirements-replay.txt installed, use a fresh scratch directory.

```sh
python3 -B execution/score_water_scl.py --out .tmp/disposable/scl-replay
python3 -B -m unittest discover -s tests -p 'test_water*.py'
```

Compare [scores.csv](scores.csv) and [summary.json](summary.json) with the replay outputs. The replay rechecks choices from archived bands and SCL, reconstructs evaluation classes and scores the same pixels. Raw acquisitions remain separate.
