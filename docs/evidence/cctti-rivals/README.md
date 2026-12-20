---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T13:56:34-06:00"
---

# Does simplified CCTTI beat SAVI or MSAVI2?

**It scored slightly higher on average. Neither comparison established a reliable advantage.** Of 45 usable spring images from 24 new locations, simplified CCTTI beat both soil-adjusted standards by more than 0.01 AUC on only two. Both were in Montana. Keep the formula experimental.

The [novelty search](novelty.md) found close precedents for correcting NDVI and for using positive bare-soil values. We found no independent exact match for multiplying NDVI by `1 − max(0, BSI)`. Priority is still open. This variant keeps the soil adjustment and removes the displayed CCTTI's 0.25 floor, gain and clipping. The Atlas overlay has not changed.

## What the test measured

We asked how often a randomly chosen pixel inside a mapped winter cereal field ranked above a pixel from the comparison fields. AUC gives half credit for a tie. An AUC of 0.95 means about 95 of 100 such pairs rank correctly. It cannot tell us the percentage of fields classified correctly.

The [plan](protocol.md) was committed locally in `550f1a9` before retrieving the new images. We used 24 locations at least 44 km from the 39 earlier centers. We reused the springs of 2020 and 2021. All four formulas used identical pixels in each scene. Each eligible location carried equal weight within a spring and both springs carried equal weight. Simplified CCTTI averaged **0.95041 AUC**.

| Comparison | Standard AUC | Mean difference | Interval for the difference | Higher by any amount | Practical wins / ties / losses |
|---|---:|---:|---:|---:|---:|
| SAVI | 0.94611 | +0.00429 | −0.00139 to +0.01134 | 31 of 45 | 2 / 42 / 1 |
| MSAVI2 | 0.94419 | +0.00622 | −0.00111 to +0.01580 | 32 of 45 | 8 / 36 / 1 |
| NDVI control | 0.94776 | +0.00265 | +0.00090 to +0.00479 | 38 of 45 | 3 / 42 / 0 |

Differences are simplified CCTTI minus the standard. The two primary intervals are 97.5% each to account for the two comparisons. The 95% NDVI interval is descriptive. We resampled locations 20,000 times, keeping their observations together across years. Both primary intervals include zero, so the data still allow small losses as well as gains. They do not establish equivalence.

| Spring | Eligible | Simplified AUC | Difference vs SAVI | Difference vs MSAVI2 | Difference vs NDVI |
|---|---:|---:|---:|---:|---:|
| 2020 | 21 of 24 | 0.94788 | +0.00349 | +0.00530 | +0.00414 |
| 2021 | 24 of 24 | 0.95293 | +0.00509 | +0.00713 | +0.00116 |

The practical rule required a gain greater than 0.01 AUC at two thirds of eligible sites in **each** spring. We needed 14 wins in 2020 and 16 in 2021. We got 1 and 1 against SAVI, 5 and 3 against MSAVI2, and 2 and 1 against NDVI. None cleared that bar.

![Site differences for the two primary comparisons. Most points are in the practical tie band. The biggest gains are at Conrad in 2020 and Lewistown in 2021.](differences.svg)

## Where the averages came from

Conrad, Montana in 2020 and Lewistown, Montana in 2021 were the only two cases that beat both standards by the practical margin. Neither repeated that result the other year. Together the two locations across both years contributed **87.6%** of the net mean gain over SAVI and **81.3%** of the gain over MSAVI2. These are descriptive shares calculated after scoring. Sum their four paired differences with weights 1/42 in 2020 and 1/48 in 2021, then divide by the corresponding overall mean difference. This does not establish a rule about Montana or soil type.

Limon, Colorado in 2020 illustrates why the comparison matters. The variant improved on NDVI by 0.02863 there, yet trailed SAVI by 0.03856 and MSAVI2 by 0.04562. A gain over NDVI alone can be misleading.

Dropping one location at a time left mean differences from +0.00217 to +0.00564 against SAVI and +0.00313 to +0.00783 against MSAVI2. Removing the two 0.001 denominator offsets gave +0.00429 and +0.00622 with both intervals still crossing zero. No eligible image exceeded the brightness cutoff. That check used the same 45 images.

## Limits and evidence

Cambridge, Maryland, Fremont, Ohio and Stuttgart, Arkansas lacked a qualifying 2020 image. None was replaced. The other 45 frames passed both class-size checks. Their overlaid previews showed no obvious large displacement. These are selected sites, one image per eligible spring. The intervals reflect variation across these locations under this sampling scheme.

The reference is the annual [USDA Cropland Data Layer](https://www.nass.usda.gov/research-and-science/cropland/sarsfaqs2), which itself used Sentinel-2 imagery in both years. The test measures agreement with mapped classes. It does not establish actual vegetation on the image date, cover-crop management or termination timing. Independent, dated field observations would be needed for those claims.

OpenAI Codex selected the locations, wrote the code, inspected the overlays and summarized the results. A second AI agent used separate calculations on the retained captures and matched all 270 AUCs exactly. Its resampling results agreed within 5 × 10⁻¹⁵. This checks numerical reproducibility. No independent field validation or human peer review is implied.

[Replay instructions and source checks](replay.md) · [48 frame records](scenes.json) · [Paired scores](scores.csv) · [Bootstrap results and sensitivities](summary.json) · [Scoring code](../../../execution/cctti_rivals.py)
