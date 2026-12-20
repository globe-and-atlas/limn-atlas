---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T17:01:39-06:00"
---

# Does the earlier image make a better wheat index?

**The early soil adjustment improved later NDVI on average, but the early image alone gave the strongest fixed result.** In the blind comparison, just one of twelve new sites cleared the practical margin against both the best single-date result at that site and a simple average of the two NDVIs. The study required eight sites. Keep the two-date formula experimental.

[Rules fixed before acquisition](protocol.md) · [Field counts](fields.csv) · [Site scores](scores.csv) · [Summary](summary.json) · [Source credits and replay](replay.md)

## What we tested

At [Q06](../q06/README.md), carrying an early soil adjustment into a later image helped in some springs. Would the same calculation work somewhere new? At each pixel we multiplied later NDVI by the earlier value of `1 − max(0, BSI)`. BSI is the bare soil index. We compared this with four single-date indices calculated on each image. We also tested the simplest way to use both images, the arithmetic mean of their NDVIs.

Each method ranked the same **412 winter wheat fields and 615 spring wheat fields** at 12 locations. Within a site, AUC is the fraction of winter–spring pairs in which the field declared as winter wheat ranked higher. Ties get half credit. An AUC of 0.92 means about 92 correctly ordered pairs in 100. It does not measure how many fields were classified correctly.

![Field AUCs by site. The early multiplier applied to later NDVI cleared both margins only at T06. Four sites lacked one qualifying date.](comparisons.svg)

## Results

Each site counts equally. The final two columns compare the proposed formula with each alternative. A win requires a gain above 0.01 AUC. Differences within ±0.01 are practical ties. The scores are rounded only for display.

| Method | Mean AUC | Proposed minus method | Wins / ties / losses |
|---|---:|---:|---:|
| **Earlier multiplier × later NDVI** | **0.92240** | — | — |
| Early NDVI | 0.92910 | −0.00670 | 6 / 3 / 3 |
| Early simplified CCTTI | **0.93739** | −0.01499 | 6 / 2 / 4 |
| Early SAVI | 0.93297 | −0.01057 | 5 / 3 / 4 |
| Early MSAVI2 | 0.93251 | −0.01011 | 5 / 4 / 3 |
| Later NDVI | 0.90829 | +0.01412 | 6 / 6 / 0 |
| Later simplified CCTTI | 0.90802 | +0.01438 | 6 / 5 / 1 |
| Later SAVI | 0.89088 | +0.03153 | 9 / 3 / 0 |
| Later MSAVI2 | 0.89096 | +0.03144 | 9 / 3 / 0 |
| Average of the two NDVIs | 0.93150 | −0.00910 | 4 / 4 / 4 |
| Best single at each site, chosen with hindsight | 0.96081 | −0.03840 | 2 / 5 / 5 |

**The choice of comparison changes the practical answer.** If the starting point is later NDVI, the extra input helped by more than the margin at six sites and caused no loss beyond that margin. Its mean gain stayed between +0.01107 and +0.01631 when leaving out one site at a time. If an analyst can use the early image alone, each of the four early indices had a higher mean than the proposed combination. Early simplified CCTTI led the fixed methods on this sample. That ranking alone does not demonstrate repeatable superiority.

## The two planned comparisons

| Proposed minus | Mean gap | 97.5% paired interval | Range after omitting one site |
|---|---:|---:|---:|
| Best single at each site | −0.03840 | −0.10165 to +0.00236 | −0.04345 to −0.01682 |
| Average of both NDVIs | −0.00910 | −0.03477 to +0.00855 | −0.01197 to +0.00027 |

We resampled whole sites together for both contrasts 20,000 times, adjusting the intervals for two comparisons. Neither lower endpoint was positive. Both intervals include zero, so these results do not establish a consistent advantage or a consistent loss.

The best single at each site gives the controls the benefit of seeing the answers. An analyst could not know that winner in advance. Four sites already had a single-date AUC of at least 0.99, leaving no room for a gain above 0.01. We retained them, as planned.

- **T03 and T06** cleared the single-date margin. At T03 the gain over averaging NDVI was only +0.00596. At T06 it was +0.01011, equivalent to 23 extra correctly ranked pairs out of 2,275. One fewer would have missed the cutoff. Only T06 cleared both margins.
- **T14** had the largest loss. Early NDVI scored 0.98352, later NDVI 0.71648 and the proposed formula 0.70769. The later image already separated the two wheat groups poorly compared with the earlier one. Importing the soil multiplier could not recover that difference. T05 also had a large loss against the best early index.
- **Sensitivity.** The [exploratory omission check](influence.csv) added after scoring recomputed the site winner after removing each field in turn. T06 still cleared both margins in 93 of 116 omissions. Removing T14 from the study put the proposed formula only 0.00027 ahead of averaging the NDVIs, below the practical margin. No field or site was removed from the reported result.

## What was blind?

We selected [16 sites](sites.json) from 2019–2026 agricultural declarations before searching for images. None overlapped an earlier Québec study area. The nearest previous Québec site center was about 32 km away. One year per location avoided counting repeated visits as independent sites. We used the same 80,442 interior pixel locations on both dates, computed each formula at the pixel level, then took the median within each field.

1. Local commit `9b539eb` froze the [plan](protocol.md), parcel rosters and answer digest before the satellite search. Site selection used the numbers of declared fields of each type.
2. The [79 attempted passes](scenes.json) yielded 28 qualifying images across 32 windows. T01 lacked the later image. T07, T10 and T13 lacked the early one. This excluded 340 starting fields. Another 42 fields had too few usable centers on both dates. The 12 remaining sites exceeded the field minimum. Their observations were 27 to 52 days apart.
3. Commit `f049ed6` sealed the [masked forecasts](predictions.csv) before the separate answer key entered scoring. The analyst could access the key locally. The procedure relied on software separation and a local Git audit trail, without external preregistration.
4. Separate AI checks reproduced the geographic selection, 1,409 starting field IDs, 120,123 original centers and answer digest from the eight source archives. A separate calculation from full stored rasters reproduced all 10,270 retained field scores, the AUCs, uncertainty intervals, omission checks and chart. It did not independently rerun the live catalog search or upstream raster warping.

## Limits

Seven of the twelve qualifying sites come from 2026, two each from 2023 and 2025, and one from 2024. Sites can share weather and satellite passes. These data give a geographic comparison in selected wheat-growing areas, with limited evidence about year-to-year transfer. The declarations identify annual wheat type. The early signal could reflect vegetation, moisture, residue or management as well as soil. We cannot infer a planting date or soil mechanism. The study leaves the live Atlas formula unchanged.

Field data adapted from La Financière agricole du Québec, BDPPAD, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Contains modified Copernicus Sentinel data (2023–2026). See [replay and attribution](replay.md).
