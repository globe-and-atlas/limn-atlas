---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T12:36:40-06:00"
---

# Can we tell when the soil adjustment will help?

**The adjustment helped in 17 of 19 scenes that looked sparsely vegetated, compared with 20 of 27 other scenes. The image-based rule missed useful gains elsewhere.** On the 46 eligible comparisons, applying the adjustment throughout gave the highest average AUC of the three strategies. Keep NDVI as the operational reference. The evidence supports further work on the small average effect. It does not support switching formulas at a threshold or changing the Atlas validation level.

We tested the same candidate as the [previous study](../cctti-transfer/README.md). It multiplies NDVI by one minus the positive part of the bare soil index (BSI). There is no NDVI floor, gain or clipping. This candidate differs from the displayed CCTTI.

## What the rule predicted

For each 20 km frame we sampled land on a 100 m grid. We counted the share with positive BSI and NDVI from 0.10 to below 0.40. The **high** group had at least 70.98% of its sampled land in that range, the median of 23 earlier images. The rule selected the adjustment there and plain NDVI elsewhere. It used no annual crop labels. A high share is a spectral clue to limited vegetation over exposed surfaces. Soil color, buildings, crop residue and cloud can affect the signal.

![2020 and 2021 differences by the preselected signal. The high group gains more on average in 2021 and slightly less in 2020.](conditions.svg)

AUC measures how often a winter cereal pixel ranks above a comparison field pixel, with half credit for ties. A gain above 0.01 is a practical win under the Atlas rule. The adjustment improved 37 of 46 scores, with five practical wins, 41 practical ties and no practical losses. The median gain was 0.00042.

| Spring | Group | Mean AUC change | Median change | Positive changes | Practical wins |
|---|---|---:|---:|---:|---:|
| 2020 | High | +0.00318 | +0.00203 | 9/9 | 1/9 |
| 2020 | Low | +0.00386 | +0.00003 | 9/13 | 2/13 |
| 2021 | High | +0.00513 | +0.00146 | 8/10 | 2/10 |
| 2021 | Low | +0.00027 | +0.00001 | 11/14 | 0/14 |

The difference in mean gain between high and low was −0.00069 in 2020 and +0.00486 in 2021. The equal-year difference was **+0.00209**, with a 95% location bootstrap interval of **−0.00194 to +0.00587**. Leaving out one location at a time gave +0.00110 to +0.00363. The test required a positive difference in both years and a positive lower bound. Neither criterion passed. The high group also missed the two-thirds practical win requirement in both years.

## Which choice worked best?

| Strategy | 2020 AUC | 2021 AUC | Equal-year gain over NDVI | 95% interval for gain |
|---|---:|---:|---:|---:|
| NDVI | 0.92250 | 0.93851 | — | — |
| Choose by condition | 0.92380 | 0.94065 | +0.00172 | +0.00066 to +0.00306 |
| Always adjust | 0.92608 | 0.94081 | +0.00294 | +0.00135 to +0.00486 |
| Better score with hindsight | 0.92618 | 0.94090 | — | — |

The decision rule trailed always adjusting by 0.00122 AUC on average (paired interval −0.00300 to −0.00006 for switching minus always adjusting). Even perfect hindsight would add only about 0.00010 over always adjusting in either year. This bounds the benefit of choosing once per scene between these two formulas.

## What conditions might matter?

- **Greenness.** The greener the frame, the smaller the gain tended to be. Spearman correlations with the fraction of land at NDVI ≥ 0.40 were −0.48 and −0.46 in 2020 and 2021. Correlations with positive BSI share were +0.41 and +0.57. The combined signal had correlations of +0.41 and +0.47. These measures share bands. The comparisons cannot identify a cause.
- **Soil texture.** We sampled [SoilGrids](https://isric.org/explore/soilgrids/) modeled surface clay independently of the decision. Its rank correlation with site-average gain was +0.33 across 24 locations. Above the median clay estimate (28.97%), the high-signal group averaged +0.00503, with 3 practical wins in 12 observations at eight locations. Below the median it averaged +0.00279, with 0 wins in seven observations at four locations. The corresponding low-signal means were +0.00350 and +0.00080. Small, repeated groups and local differences limit this comparison. Clay was a secondary diagnostic, never a tuning variable.
- **Same location, different year.** Among 22 locations with two eligible seasons, the signal and the gain moved together in 15 (rank correlation +0.29). Only four locations crossed the cutoff. Three of those four had a larger gain in the high year. This exploratory check provides limited evidence for changing the formula at a given location.

## Sensitivity to one bright frame

The 2020 Bucyrus, Ohio, image showed cloud-like streaks despite passing the scene screen. The condition rule put it in the low group. Its +0.03262 gain was the largest in the study. We [documented that concern](quality-control.md) before scoring and kept the frame in the main test. Omitting it in a secondary check increased the high-minus-low difference to +0.00328 (95% interval +0.00084 to +0.00612). Switching still trailed always adjusting by 0.00050 on average (interval −0.00125 to +0.00003). The evidence for a group difference depends on this one image. The choice of strategy does not change.

## Evidence and scope

The [protocol](protocol.md) was committed locally as a25bfc7 before acquisition. The [48 decisions](predictions.json) were recorded in a04444c before scoring. Crop-map downloads ran in parallel. The [additional checks](quality-control.md) came after image review in 89d1b48. These local records document the order of work without independent registration or external blinding.

AI agents prepared the data and evaluated the test. A separate agent independently reproduced the masks, scores, bootstrap intervals, clay groups and plot. No independent field team reviewed these measurements. The 24 agricultural locations and both years were new to this test. Of 48 site-years, 2020 Jonesboro and Salisbury fell below the 500-pixel minimum with 181 and 365 winter cereal pixels. We retained the exclusions. The remaining 46 pairs use 10,577,755 identical pixel memberships for both formulas. The two seasons share locations. We resampled locations together across years 20,000 times. Two draws lacked a group needed for the primary contrast.

This study evaluates separation of annual USDA crop classes, not dated observations of vegetation, soil exposure, moisture or cover-crop termination. Single scenes and purposive sites limit generalization. The seasonal sample cannot estimate how the rule would behave across many years.

[Scores and exclusions](scores.csv) · [Statistics](summary.json) · [Input inventory](inputs.json) · [Crop grid sources](crop-sources.json) · [Replay, sources and credits](replay.md)
