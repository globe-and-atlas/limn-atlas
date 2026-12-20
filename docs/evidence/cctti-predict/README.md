---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T14:13:31-06:00"
---

# Can a satellite image tell us when to use simplified CCTTI?

**The brightness rule missed every practical win.** It made 14 false calls on the archived images and three more on fresh observations of the original locations. Switching formulas on this signal reduced average performance. The comparison crop and the choice of baseline help explain why a promising pattern in Montana was misleading.

## What counts as a win

Simplified CCTTI multiplies NDVI by `1 − max(0, BSI)`, where BSI is the bare soil index. This is the experimental formula without the original display threshold. AUC measures how often a winter cereal pixel ranks above a comparison pixel, with half credit for equal scores. We called a case a win only when simplified CCTTI beat **each** of SAVI and MSAVI2 by more than 0.01 AUC on the same pixels. The difference from NDVI isolates the soil term.

![Differences in AUC at Conrad, Lewistown and Limon, with rows for the four springs from 2020 to 2023.](cases.svg)

In Lewistown, simplified CCTTI beat both soil-adjusted standards in three successive springs, 2021–23. Its gain over NDVI was below 0.01 in each. Conrad cleared the margin against all three only in 2020. SAVI scored higher at Limon in every spring. The 2021 gap there was a practical tie.

## What changed in the fields

For any image we can separate the soil adjustment from how far NDVI already led or trailed SAVI. The first two differences sum to the difference from SAVI, apart from rounding. These are retrospective comparisons among pixels selected using the crop map.

| Original observation | Soil term, simplified minus NDVI | NDVI minus SAVI | Simplified minus SAVI | Simplified minus MSAVI2 |
|---|---:|---:|---:|---:|
| Conrad, 28 Apr 2020 | +0.03122 | +0.03304 | +0.06426 | +0.07600 |
| Lewistown, 2 Apr 2021 | +0.00875 | +0.08833 | +0.09707 | +0.13702 |
| Limon, 8 Apr 2020 | +0.02863 | −0.06719 | −0.03856 | −0.04562 |

**Brightness changes which fields rank higher.** Let B be near-infrared plus red reflectance. With the Atlas denominator offset, SAVI equals NDVI × 1.5 × (B + 0.001)/(B + 0.5). At fixed positive NDVI that multiplier increases with B. Among similarly green fields SAVI rewards the brighter field. Simplified CCTTI instead moves NDVI toward zero when the bare soil index is positive.

We examined winter versus comparison pixel pairs within 0.01 NDVI of one another. At Conrad in 2020 these were 23.0% of pairs and winter pixels averaged 0.00425 lower in B. At Lewistown in 2021 they were 25.3% and winter pixels averaged 0.01536 lower. At Limon in 2020 they were 27.0% and winter pixels averaged 0.04278 **higher**. In the other original spring at each site only 0.09% to 5.08% of pairs were this close. Moving the field buffer from 60 to 100 m preserved the direction of the three large differences. The [case table](cases.csv) includes both buffers and all four years.

**Which crop forms the comparison matters.** In the three highlighted scenes, spring wheat made up 68% of comparison pixels at Conrad and 90% at Lewistown. Fallow or idle land made up 99% at Limon. Restricting the target to winter wheat at Lewistown in 2021 gives a +0.10502 lead over SAVI against spring wheat but a −0.01756 difference against fallow. Only 614 fallow pixels were available, versus 11,706 spring wheat pixels. At Conrad the gains persisted against both classes. Limon had no spring wheat comparison pixels. We cannot separate site and crop effects from this contrast. These labeled pairs cannot be used for an image-only prediction.

**Weather and growth stage remain uncertain.** During [Conrad's 2020 week](https://www.nass.usda.gov/Statistics_by_State/Montana/Publications/Crop_Progress_%26_Condition/2020/MT-Crop-Progress-05032020.pdf#page=1), Montana reported 86% adequate or surplus topsoil moisture and 97% of winter wheat breaking dormancy. During [Lewistown's 2021 week](https://www.nass.usda.gov/Statistics_by_State/Montana/Publications/Crop_Progress_%26_Condition/2021/MT-Crop-Progress-04042021.pdf#page=1), the corresponding statewide figures were 24% and 39%. A [Colorado State trial near Genoa](https://webdoc.agsci.colostate.edu/csucrops/reports/winterwheat/2020/Genoa_Table.pdf#page=1) reported thin stands and a dry early spring in 2020 outside the Limon frame. These retrospective reports provide context. They do not measure the sampled fields on the image dates.

## Test 1 · Predict from the image alone

We used the three cases and their other original springs to choose the cutoffs. The [plan](protocol.md) called for a win when most sampled land looked weakly green (75th percentile NDVI below 0.30) and brighter pixels tended to be less green (Spearman correlation below −0.25 among pixels with NDVI between 0.05 and 0.35). It used a regular grid across the scene without field labels. We committed the decisions before calculating the comparisons.

| Group | Wins when flagged | Wins when unflagged | Precision | Recall |
|---|---:|---:|---:|---:|
| Archived 2020–21 | 0 / 9 | 9 / 37 | 0% | 0% |
| Archived 2022–23 | 0 / 5 | 4 / 18 | 0% | 0% |
| Archive, 36 other locations | 0 / 14 | 13 / 55 | 0% | 0% |
| Fresh 2022–23 returns to the three original sites | 0 / 3 | 2 / 3 | 0% | 0% |

The 69 archived images had known NDVI and simplified scores. Their SAVI and MSAVI2 comparisons were new. We kept three earlier exclusions. The return images were new and all six qualified. The two missed return wins were both at Lewistown. An observation can beat both standards while still ranking poorly. At Altus in 2020 and 2021, simplified CCTTI beat both but scored only 0.35650 and 0.44827 AUC, below chance.

Across the archive the flagged win rate was 23.6 percentage points lower, with a 95% location bootstrap interval from −38.2 to −10.7 points. No draw lacked a group. Omitting the earlier Bucyrus quality concern left the counts of hits and misses unchanged. Resampling a group with no observed wins cannot generate a win there. This result provides no basis for deploying an inverted rule.

| Archive comparison | Flagged mean difference | Other mean difference |
|---|---:|---:|
| Simplified minus NDVI | +0.01002 | +0.00119 |
| Simplified minus SAVI | −0.00629 | +0.00767 |
| Simplified minus MSAVI2 | −0.00867 | +0.00934 |
| Simplified minus the higher-scoring soil standard per image | −0.00971 | +0.00728 |

The improvement over NDVI in the flagged group did not repeat on the three flagged return visits (mean −0.00406). Only one archive case, Winner, South Dakota in 2021, cleared 0.01 against all three references. Neither return win did.

### Would it help to switch?

Each image gets equal weight in the archive. Always using simplified CCTTI averaged 0.93017 AUC. NDVI averaged 0.92719, SAVI 0.92533 and MSAVI2 0.92449. Neither policy met the requirement to beat the four fixed options.

| Use simplified only when flagged, otherwise… | Average AUC | Change from always simplified | 97.5% interval |
|---|---:|---:|---:|
| SAVI | 0.92406 | −0.00612 | −0.01181 to −0.00161 |
| MSAVI2 | 0.92273 | −0.00744 | −0.01420 to −0.00211 |

Confidence intervals use 20,000 draws of locations within the two archives, carrying available years together. The [summary](summary.json) includes the comparisons to each fixed formula and the Bucyrus sensitivity analysis.

## Test 2 · Does a previous win carry forward?

After seeing the failed rule and the new Lewistown results, we [fixed a separate pilot](history-plan.md) before retrieving another 16 images. We took the four remaining 2021 winners and four nonwinners matched by seasonal window and distance. We carried each 2021 prediction forward to both later springs. All 16 images qualified.

| Prior winner | Wins in 2022–23 | Matched site | Wins in 2022–23 | Difference in win rate |
|---|---:|---|---:|---:|
| Altus OK | 0 / 2 | Vernon TX | 0 / 2 | 0 points |
| Dover DE | 2 / 2 | Bucyrus OH | 0 / 2 | +100 points |
| Salisbury MD | 1 / 2 | Cambridge MD | 1 / 2 | 0 points |
| Winner SD | 2 / 2 | Onida SD | 1 / 2 | +50 points |

Prior winners led 2–1 in 2022 and 3–1 in 2023. With four sites per group that amounts to **5 of 8 versus 2 of 8**, an average difference of 37.5 percentage points. The pilot met the planned bar for an encouraging pattern. In four pairs, two tied and two favored the prior winner. Dover and Bucyrus accounted for two of three extra wins and were 653 km apart. Without that pair the 2022 result is a tie at one win per group. The match controls the search window but leaves substantial geographic differences. These eight locations were deliberately selected. Their win rate cannot be applied to an arbitrary farm.

Mean gains over NDVI were +0.00743 for prior winners and +0.00103 for the others. **Only Winner, South Dakota in 2023** cleared the practical margin against all three references. Its simplified AUC was 0.68652. A large relative gain can accompany a modest absolute score.

## Exploratory lead · Winter wheat versus spring wheat

We saw this pattern after looking at labeled fields. We restricted the comparison to USDA winter wheat (24) versus spring wheat (23) across the conditions, transfer and rivals archives, the returns and the pilot. We retained the 60 m interiors and 500-pixel minimum per crop. Of 29 eligible images at 13 locations, four beat all three references by more than 0.01.

| Observation | Simplified AUC | vs NDVI | vs SAVI | vs MSAVI2 |
|---|---:|---:|---:|---:|
| Conrad 2020 | 0.8167 | +0.0236 | +0.0714 | +0.0853 |
| Lewistown 2021 | 0.7630 | +0.0169 | +0.1050 | +0.1489 |
| Lewistown 2022 | 0.8215 | +0.0229 | +0.0301 | +0.0345 |
| Lewistown 2023 | 0.8568 | +0.0193 | +0.0643 | +0.0748 |

The 21 eligible images outside Conrad and Lewistown produced **zero** wins against all three. In nine of them a reference already scored at least 0.99, making a gain above 0.01 impossible. None of the remaining 12 cleared the margin either. The [full wheat screen](wheat.csv) includes those cases. The annual labels used to identify this subgroup are unavailable to an image-only chooser at acquisition time.

## Decision

Keep the Atlas formula experimental. Retire the brightness rule. Site history can help choose research locations, but using it to switch methods would be premature. The strongest next test would identify winter and spring wheat fields from independent planting records, lock their boundaries and observation dates, and test the same margin at new northern wheat sites. Include NDVI alongside SAVI and MSAVI2.

These are rankings against annual USDA crop maps, which also use Sentinel-2. One image per site and spring cannot establish actual growth stage, moisture, or cover-crop termination. Some disjoint frames share satellite tiles. OpenAI Codex performed the analysis and reviewed the field overlays. Separate AI calculations checked reproducibility. There was no human field validation. The live formula and gallery remain unchanged.

[Reproduce the study](replay.md) · [All forecast windows](scores.csv) · [Focal observations](cases.csv) · [Four-year figure](cases.svg) · [Statistics](summary.json)
