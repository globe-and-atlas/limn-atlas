---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T16:26:43-06:00"
---

# Q06 wheat fields across eight springs

**The early advantage also appeared in 2020. We cannot separate a soil effect from crop emergence.** The only complete new season, 2026, produced no practical improvement over NDVI. Keep NDVI as the default. The evidence does not justify switching by date or soil type.

[Timeline](timeline.svg) · [Scores](scores.csv) · [Retained fields](retention.csv) · [Matched dates](pairs.csv) · [Soil series](series.csv) · [Replay and source credits](replay.md)

## Did the result repeat?

We returned to the same 16 km square, centered at 46.70135° N, 71.87784° W in Québec. The [2021 result](../wheat-blind/README.md) motivated this study, so we used it as a control only. The test asks how often a field declared as winter wheat ranks above a field declared as spring wheat. AUC is the share of correctly ranked pairs, counting ties as half. An increase of 0.01 corresponds to one extra correct ranking per hundred pairs. A practical win here requires **more than** that increase over each of NDVI, SAVI and MSAVI2.

Of the seven other seasons, **only 2026** had three qualifying images and at least ten fields per group. That leaves the [planned recurrence test](protocol.md) inconclusive. It required at least three complete new seasons. With just one, its mean gain over NDVI was −0.00340 and no leave-one-year-out range is estimable.

| Season | Retained winter / spring | April gain vs NDVI | May 1–25 gain | May 26–June 19 gain | Interpretation |
|---|---:|---:|---:|---:|---|
| 2019 | 8 / 38 | — | +0.01316 | +0.00329 | Small winter group |
| 2020 | 15 / 33 | — | **+0.01212** | −0.00202 | Two dates |
| 2021 | 21 / 30 | **+0.03968** | **+0.01587** | 0.00000 | Known control |
| 2022 | 4 / 21 | — | 0.00000 | 0.00000 | Small winter group |
| 2023 | 27 / 18 | — | +0.00206 | +0.00206 | Two dates |
| 2024 | 6 / 12 | 0.00000 | 0.00000 | 0.00000 | Small winter group |
| 2025 | 7 / 4 | — | 0.00000 | 0.00000 | Both groups small |
| 2026 | 21 / 14 | 0.00000 | −0.00340 | −0.00680 | Complete |

Bold marks practical wins over all three standards. Dashes mark missing images. The [supplementary window analysis](paired.md) includes seven observations in 2020, 2023 and 2026 meeting the field minimum. The only win was **May 7, 2020**. Simplified CCTTI scored 0.95152 against 0.93939 for NDVI, 0.93131 for SAVI and 0.92525 for MSAVI2. The three years contribute different numbers of dates. These observations share a site.

In a [separate April check](april.md), 84.2% of the wheat centers were clear enough on April 25, 2020, even though the whole frame missed the 80% cutoff. With 15 winter and 31 spring fields, simplified CCTTI scored 0.92473 versus 0.89677 for NDVI, 0.88817 for SAVI and 0.88387 for MSAVI2. The other field-only image, April 21, 2025, had just four spring fields and tied NDVI. These [two checks](april-coverage.csv) use one date each and stay outside the matched comparison.

![Eight seasons at Q06 with actual dates, field counts, change over NDVI and satellite vegetation fractions.](timeline.svg)

## Does the advantage disappear as spring wheat greens up?

In 2020 the gain fell as the spring fields became greener. In 2026 the gain also fell, but it started below zero. In 2023 it barely moved. No year in the adequately sized new samples had a practical win in the last window.

| Matched season | Dates | Spring centers classified as vegetation | Gain on first date | Gain on second date | Second-date gain with first multiplier |
|---|---|---:|---:|---:|---:|
| 2020 | May 7 → June 19 | 0.2% → 71.8% | +0.01212 | −0.00202 | +0.02222 |
| 2021 control | May 17 → June 9 | 2.2% → 98.4% | +0.01587 | 0.00000 | +0.14286 |
| 2023 | May 22 → May 30 | 16.7% → 0.0% | +0.00206 | +0.00206 | +0.00412 |
| 2026 | May 21 → June 3 | 0.0% → 57.1% | −0.00340 | −0.00680 | −0.01701 |

The formula multiplies NDVI by a number that gets smaller as a pixel looks more like exposed ground. We held that number at its earlier value for each pixel while updating NDVI. That helped the later ranking in 2020 and 2021 but hurt it in 2026. The earlier multiplier carries vegetation, residue, moisture and field management signals too. Its benefit cannot be assigned to soil alone. In 2020 even the fixed calculation scored just 0.34141 in June, below the 0.5 chance ranking. An improvement can still leave a poor result.

In 2026, NDVI already ranked all 294 winter–spring pairs correctly in April and May. The adjustment lost one pair in May and two in June relative to NDVI. The earliest and greenest spring dates yielded a difference of +0.00680 in gain, below the practical margin. This is the only complete new year.

Sentinel-2 class 4 is an estimate of vegetation. It cannot tell us the day wheat emerged. The decline in spring vegetation over eight days in 2023 is a warning against using it as a clock. [Regional crop reports](crop-calendar.md) describe sowing and give limited context about emergence. We found no direct emergence observations linked to these parcels.

## Did the same soil or land explain the wins?

The [IRDA maps](replay.md) assigned a majority soil series to 267 of 279 retained field-year records. The study had few comparisons within a mapped series. For instance, the 2021 April result contained ten such pairs and 550 pairs from different known series. The strongest April contribution from spring fields in 2021 was on series COP, with 13 improvements among 160 mapped pairs. In 2026, that series had no improvement across 147 April pairs. NDVI had already scored perfectly.

Two checks added after scoring explain why the soil evidence is ambiguous.

- **Room to improve.** For the 2020 May win, NDVI was already correct on 38 of 38 same-series pairs. In both 2021 wins it was already correct on 10 of 10. The gains across different series therefore do not establish a soil cause. The separate 2020 April check improved the same-series score from 26 to 27 pairs out of 28. See [pair counts](headroom.csv).
- **Same ground.** The eligible 2020 and 2021 parcel interiors shared 245 grid centers. None belonged to fields involved in improved rankings in either year's wins. We cannot test whether the exact ground responsible for a win did so again the next year. See [spatial overlap](overlap.csv).

The best next evidence would be dated emergence observations and contemporaneous bare-soil or moisture measurements in nearby winter and spring fields on the same soil series. Sample before and after emergence within the same parcels. That would help separate growth from soil conditions without relying on a satellite classification for both.

## Audit trail

The [primary plan](protocol.md) was committed locally in `b2ff560` before image searches. After observing coverage gaps, we specified the [two-window analysis](paired.md) in `7308e38` and the [April field screen](april.md) in `0f2bea8`. Commit `f5153ac` sealed 698 main and 66 supplementary field-date forecasts before the new answer keys were joined. The keys remained locally accessible. This was software-based masking without external preregistration.

Of 297 annual parcel records, 279 met the common-center rule. The retained fields and sampled centers are identical across the available dates **within** each year. Fields rotate between years. The 64 attempted satellite passes yielded 19 of 24 standard windows. Small groups are shown for transparency. No extra imagery replaced a missing primary window.

OpenAI Codex performed the analysis. A separate AI agent rebuilt the scores, masks, pair comparisons and soil diagnostics from stored frames and annual rosters. This checks arithmetic and sampling, without independently confirming field declarations or timing. See the [replay instructions, data rights and processing details](replay.md). Contains modified Copernicus Sentinel data (2019–2026), FADQ BDPPAD adaptations and IRDA soil derivatives for noncommercial research.
