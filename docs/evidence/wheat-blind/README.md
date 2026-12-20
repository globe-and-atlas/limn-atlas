---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T16:00:00-06:00"
---

# Can the soil adjustment distinguish winter from spring wheat?

**Keep NDVI as the default.** At eight new Québec sites, simplified CCTTI beat SAVI and MSAVI2 on average. NDVI already captured almost the entire difference. The soil adjustment added 0.00056 AUC over NDVI on average. Both wins over all three standards came from one site. Neither the consistency rule nor the adoption rule passed.

[Protocol](protocol.md) · [Scores by date](scores.csv) · [Field counts](fields.csv) · [Intervals and decisions](summary.json) · [Replay and credits](replay.md)

## What changed across spring?

Pick a winter wheat field and a spring wheat field from the same site. AUC measures how often the formula ranks the winter field higher, giving half credit for a tie. An AUC of 0.90 corresponds to about nine correct rankings in ten pairs. This does not measure the percentage of fields classified correctly.

The main test follows the **same 465 fields** and the same 48,929 interior sample locations on three dates per site in 2021. Four indices use identical observations. Each field contributes its median value. Each site and spring window has equal weight.

| Actual image dates in the eight complete sites | Simplified CCTTI | Atlas NDVI | SAVI | MSAVI2 | Wins over all three |
|---|---:|---:|---:|---:|---:|
| April 10 or 27 | 0.98077 | 0.97768 | 0.97490 | 0.97306 | 1/8 |
| May 15, 17 or 20 | 0.96021 | 0.96114 | 0.94602 | 0.94378 | 1/8 |
| May 27, June 9 or June 11 | 0.76358 | 0.76407 | 0.72572 | 0.72483 | 0/8 |
| Mean | **0.90152** | **0.90096** | **0.88221** | **0.88056** | **2/24** |

April was easy for all four indices. At five of eight sites a standard already scored at least 0.99. By the last window, simplified CCTTI beat both soil-adjusted standards by more than 0.01 at seven sites. **NDVI did too.** At seven sites, simplified CCTTI and NDVI gave identical winter-versus-spring pair rankings in that window. At the eighth, the soil adjustment worsened three pair rankings.

![AUC gains by site and window. Only Q06 cleared all three margins in April and May. No site did so in the last window.](comparisons.svg)

## How much did the adjustment add?

A win required a gain above 0.01 AUC. Values within ±0.01 count as practical ties. The intervals use 20,000 paired resamples of eight whole sites, keeping their three dates together. The 98.33% interval per comparison accounts for the three planned comparisons. With few sites and correlated weather, these intervals describe uncertainty within the selected sample.

| Simplified CCTTI minus | Mean change | Adjusted interval | Means after leaving one site out | Wins / ties / losses |
|---|---:|---:|---:|---:|
| NDVI | +0.00056 | −0.00395 to +0.00772 | −0.00201 to +0.00156 | 2 / 21 / 1 |
| SAVI | +0.01931 | +0.00397 to +0.04288 | +0.01096 to +0.02314 | 9 / 13 / 2 |
| MSAVI2 | +0.02097 | +0.00465 to +0.04684 | +0.01187 to +0.02509 | 11 / 11 / 2 |

The NDVI interval included zero. Simplified CCTTI trailed NDVI slightly in both May and the last window. Adoption required wins over all three standards at six or more sites in **each** window. The observed counts were one, one and zero. Leaving Q06 out changed the mean gain over NDVI to −0.00201.

## Why Q06 matters

At Q06, the same 21 winter fields and 30 spring fields give 630 cross-season pairs on each date. The point scores below come from the planned comparison. The pair counts and removal check are **exploratory**, added after seeing the results. [Single-field checks for the 24 comparisons](sensitivity.csv) reproduce them.

| Q06 observation | Simplified CCTTI | NDVI | Improved / worsened pair rankings vs NDVI | Single-field removals that retain a win over all three |
|---|---:|---:|---:|---:|
| April 27 | 0.98254 | 0.94286 | 25 / 0 | 51/51 |
| May 17 | 0.94286 | 0.92698 | 12 / 2 | 49/51 |
| June 9 | 0.46032 | 0.46032 | 0 / 0 | 0/51 |

The April advantage survived removing any single field. In May, removing either of two influential spring fields reduced the gain over NDVI below the practical margin. In June, the winter-higher ranking was worse than chance at Q06, even though both indices still beat SAVI and MSAVI2 there. A win against a weak reference can coexist with poor absolute separation.

## What counted as an independent record?

The [earlier Montana result](../cctti-predict/README.md) was an exploratory comparison against annual crop maps. This test used [La Financière agricole du Québec client declarations](https://www.donneesquebec.ca/recherche/dataset/base-de-donnees-des-parcelles-et-productions-agricoles-declarees-bdppad) from a separate source. The production codes distinguish fall-sown wheat (BAA, BAH) and spring wheat (BPA, BPH). These are annual declarations. They establish neither the sowing day nor the crop state visible on a given date. The mixed-grain field was blank for 715 parcels. Sixty-three explicitly lacked field validation. A blank or unflagged record does not certify inspection. See the [source guide](https://www.fadq.qc.ca/fileadmin/geo4tb/BDPPAD/bdppad-v03-guide-utilisateur.pdf#page=3).

Provincial reports estimated spring wheat seeding at [94% on May 25](https://www.fadq.qc.ca/salle-de-presse/bulletins-dinformation/etat-des-cultures/2021/letat-des-cultures-au-quebec-en-2021-rapport-numero-2-bilan-au-25-mai-2021) and [100% on June 8](https://www.fadq.qc.ca/salle-de-presse/bulletins-dinformation/etat-des-cultures/2021/letat-des-cultures-au-quebec-en-2021-rapport-numero-3-bilan-au-8-juin-2021). April images may distinguish an established crop from a field awaiting spring seeding. These province-wide figures cannot identify which fields had emerged. One season in Québec cannot establish why the Montana results occurred, identify cover-crop management or predict where the adjustment will work next.

## What was blinded and what was excluded?

- Local Git commit `17348b6` fixed the [11 sites](sites.json), field locations, answer digest, date windows and decision rules before the satellite search. Site selection used declaration counts. The nearest earlier Atlas CCTTI site was over 656 km away.
- The optical step used field membership and pseudonymous IDs. Local commit `c697047` sealed [1,816 field and date records](predictions.csv) before matching those scores to crop codes. The analyst could access the separate key. This was computational masking with a local audit trail, without external preregistration or an independent custodian.
- The [scene history](scenes.json) covers 33 windows. Four had no qualifying pass. Q03 lacked the last window, Q04 lacked the middle window and Q07 had only the middle window. We kept the available comparisons separate. Simplified CCTTI and NDVI tied exactly on each of those five observations.
- The 715 starting fields included 269 winter and 446 spring declarations. The eight complete sites retained 187 winter and 278 spring fields from 478 candidates. The other sites retained 176 of 237. The common-pixel rule excluded 74 fields across both groups. No further site failed the minimum of ten retained fields per season. No site was replaced.
- OpenAI Codex performed the study. A separate AI agent reconstructed the field roster from the original archive and matched 6,796 field-index values, 116 AUCs, intervals, sensitivity checks and chart values from full image arrays. This checks computation. It leaves live catalog order and upstream resampling unverified.

The [replay guide](replay.md) covers source licenses, processing and checks. Contains modified Copernicus Sentinel data (2021). Field inputs adapted from La Financière agricole du Québec, BDPPAD 2021, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
