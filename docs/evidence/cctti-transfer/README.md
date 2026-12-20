---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T12:12:32-06:00"
---

# Does the CCTTI soil adjustment improve on NDVI at new sites?

**The small average gain repeated. It was too inconsistent to recommend replacing NDVI.** The 2022 comparison cleared the directional test but fell short of the practical rule. In 2023 the average difference was smaller and compatible with zero. Keep NDVI as the default for this comparison.

We tested the exact “soil adjustment alone” calculation from [experiment 2](../experiment-2.csv). Multiply NDVI by one minus the positive part of the bare soil index. Keep negative NDVI values and omit the 0.25 floor, display gain and final clipping. This is a candidate variant. The deployed CCTTI and its evidence status are unchanged.

| Spring sample | Sites | NDVI AUC | Adjusted AUC | Mean difference | 95% site bootstrap interval | Higher / lower | Wins / ties / losses |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2022 development | 3 | 0.96785 | 0.97024 | +0.00239 | — | 2 / 1 | 0 / 3 / 0 |
| 2022 new sites | 11 | 0.90406 | 0.90960 | +0.00554 | +0.00074 to +0.01181 | 9 / 2 | 2 / 9 / 0 |
| 2023 repeat | 12 | 0.93435 | 0.93526 | +0.00091 | −0.00147 to +0.00288 | 9 / 3 | 0 / 12 / 0 |

AUC measures how often a randomly drawn winter cereal pixel ranks above a comparison pixel, counting ties as half. Chance is 0.5. Each location has equal weight. A practical win requires a difference **above 0.01** at that site. Differences within ±0.01 count as ties. Both years required at least eight practical wins to pass the two-thirds rule.

![Site differences in spring 2022 and 2023. Only Texas and Montana exceeded the positive margin in 2022. Neither did in 2023.](differences.svg)

## What held up

- The median improvement was +0.00106 in 2022 and +0.00088 in 2023. Omitting one site at a time left the mean between +0.00310 and +0.00638 in 2022, and between +0.00037 and +0.00188 in 2023.
- Texas went from 0.46175 to 0.49164 in 2022. That was the largest gain, yet the adjusted score remained below chance. In 2023 the change was −0.00970. Montana went from a gain of +0.01882 to +0.00261.
- As a **post hoc sensitivity check**, Texas and Montana contributed 80% of the net improvement in 2022. Removing both leaves +0.00136 across nine sites. For the 11 locations observed in both years, the 2023 mean difference was +0.00087. Seven of those 11 showed a positive change in both years.
- NDVI already exceeded 0.99 in Kentucky in both years and in Missouri in 2023. A practical win there was mathematically impossible. Those observations remained in the comparison.

## What this measures

The [protocol](protocol.md) was committed locally as `c58d529` before new measurements. The original three sites were known and were used only as implementation checks. This is a local prospective test with purposively selected sites. There was no independent registration. We used one Sentinel-2 image per eligible location and year. The second year revisits the same geography. Its 12 locations do not add 12 independent sites.

The same-year USDA Cropland Data Layer identifies winter cereal fields and a comparison group of fields expected to be bare in spring. It cannot tell us whether those fields were green on that date or when a cover crop was terminated. We measured separation of annual crop classes. The 20,000 paired site resamples describe variability within these selected locations. The two years were analyzed separately. We did not test a difference between years or infer a trend.

The scene screen excluded Pendleton, Oregon, in 2022. A [second check](exclusions.json) found ten passes with full frame coverage. The highest usable fraction was 78.18% on April 24, below the fixed 80% minimum. We made no replacements. Transient HTTP errors during retrieval cleared on retry. No download remained unresolved. The original run did not retain a per-request retry log. The 23 available class previews showed field-shaped masks with no obvious systematic displacement. This visual check cannot verify the crop labels.

## Reproduce the result

[Paired scores and dates](scores.csv) · [Annual statistics](summary.json) · [Scene and grid inventory](scenes.json) · [Offline observations](../../../evidence/cctti-transfer/) · [Scoring code](../../../execution/cctti_transfer.py)

From the repository root with Python 3.13 and [the replay dependencies](../../../requirements-replay.txt) installed, run offline.

```sh
python3 execution/cctti_transfer.py score --out .tmp/disposable/cctti-replay
python3 -m unittest discover -s tests -p test_cctti_transfer.py
```

The scorer first checks both calculations at all three development sites to nine decimal places. It verifies the protocol and observation hashes, rebuilds the field interiors and checks the acquisition dates. The unit test compares the recalculated rows, summaries and plot with these results.

Each compressed file stores the annual crop grid, a valid-pixel mask, the two class masks and four reflectance bands for their union in row-major order. Scaling by 10,000 to unsigned integers was checked to be lossless. The scene inventory preserves ordered tile IDs, 20 m grid bounds, coordinate system, label counts and hashes. Generating new inputs from the live catalog is separate from offline replay.

AI agents performed the retrieval, scoring and review. A separate agent recomputed all 23 paired AUCs directly from the saved bands using independent class-mask and pair-count calculations. This checks arithmetic and implementation. It is not an external field validation.

Contains modified Copernicus Sentinel data (2022–2023), accessed through [Earth Search](https://earth-search.aws.element84.com/v1/). Field labels derive from the [USDA NASS Cropland Data Layer](https://www.nass.usda.gov/Research_and_Science/Cropland/Release/) via CropScape.
