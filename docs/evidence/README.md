# Evidence tables

The registry has 16 live records. The scene gallery shows the 15 Sentinel-2 overlays. Seven formulas in the original study have quantitative head-to-head comparisons, including two subsequently withdrawn. An AI agent (Codex) collected the initial fire and river measurements on 14 December 2026. A second agent (Claude) recomputed the station correlations and the fire averages from these files on 15 December and got the same values. The kelp, thaw-slump, and bloom figures were not recomputed, because their source maps are not stored here.

These are exploratory tests, not independent validation. Every record stays below V1.

## Conclusions by question

| Question | Finding | Evidence |
|---|---|---|
| Did the custom formulas improve on the basics? | No consistent advantage among the seven measured proposals. The other records remain outside that comparison. | [Formula comparisons](../rivals.html) · [Withdrawals illustrated](../failed.html) |
| Did simplifying the crop formula settle the question? | The simplified version and NDVI were nearly tied on average in the Québec wheat comparison. Results varied by site and date. | [465 fields](wheat-blind/README.md) · [Two dates](two-date/README.md) |
| What should I use for persistent open water? | Start with Sentinel-2 SCL class 6 on clear imagery. The index rankings answer a separate question. | [Guide](../water.html) · [Direct comparison](water-scl/README.md) |
| Should I automatically delete disputed water? | No. The correction can erase water also detected by Landsat. | [Same-day pairs](water-date/README.md) · [Failure maps](water-loss/stages.svg) |

The dated entries below preserve earlier decisions. For current water advice use the guide above. Each report gives its own sample and reference. Counts across studies can overlap.

## December 21 water correction failures

[Derwent and St Georges Basin diagnosis with two years of warnings](water-loss/README.md). Interior deletions flagged severe damage more consistently than darkness alone. The review rule needs fresh geographic testing.

## December 21 same-day Landsat comparison

[Same-day water test and maps](water-date/README.md). On 30 matched pairs, unconditional removal reduced wet recall beyond the allowed margin. Only two warnings qualified for scoring. Keep the original SCL mask as the default.

## December 21 SCL failure prediction

[Warning study and per-site chart](water-warning/README.md). On 84 scored images the warning caught 28 of 35 historical-reference failures. All failures were excess land alarms. The unconditional correction comparison was post hoc.

## December 21 direct Sentinel-2 comparison

[Direct SCL versus the water selector](water-scl/README.md). The supplied class passed 67 of 71 images versus 66 for the selector. No evidence of an improvement over SCL.

## December 21 image-only failure predictions

[Blind water selector test](water-choice/README.md). Four of eight calls correctly named a sole failing index. Switching rescued three scenes out of 62. The gain remains uncertain.

## December 21 adaptive water thresholds

[Adaptive vs fixed on 40 new scenes](water-adaptive/README.md). Otsu NDWI reduced balanced accuracy by 2.11 percentage points. Fixed MNDWI rescued the known Puno miss and a new miss in Egypt, but failed in India.

## December 21 water comparison

[Compare water methods](../water.html) · [Nine-site results and replay](water-seasons/README.md)

Only the NDWI separation lead repeated in the 36 new images. No lead passed the full robustness rule.

## December 20 replication and component study

[Explore 29 site comparisons](https://globe-and-atlas.github.io/limn-atlas/evidence/components.html) · [Offline replay instructions and input credits](../../evidence/replay/README.md) · [Original scene inventory](reference-scenes.json)

**Experiment 1.** A fresh Python 3.13 environment running the extracted replay package reproduced the [38 main values](experiment-1.csv) at published precision. These comprise 18 fire AUCs at 250 m, 14 river correlations and six crop AUCs. The program also checked 18 fire AUCs at 1,000 m. We reconstructed 138 river neighborhoods from Sentinel-2 and verified the original sample counts and medians. Morgan City starts from the 23 published band medians. The three crop masks matched the original USDA rasters after applying the study exclusions. The original full reference-map replay reproduced the 21-row CSV byte for byte, including five asphalt sites with insufficient pixels.

**Experiment 2.** [201 scores](experiment-2.csv) cover seven formulas. Each comparison keeps the same observations and labels across variants. PCADI appears twice because the asphalt-only question has different labels. A zero stays in the rankings. The target zero percentage describes pixels for fire and map cases. Gauge notes count dates. Intermediate rows are alternative branches, so subtract only the variants that isolate the change in question. The rules and initial results were committed together. This analysis was retrospective and AI-assisted. It is neither a public preregistration nor an independent field validation.

| Case | Change on the same observations |
|---|---|
| CCTTI | Mean AUC across the three sites was 0.96785 for NDVI, 0.95464 after the 0.25 floor, and 0.95437 for the full product. The floor alone reproduces most of the decrease at each site. |
| CD-UAI | At Sacramento, the floor ties 23 of 24 dates at zero. Rank correlation falls from 0.698 to 0.286. The water gate alone leaves 0.698 unchanged. The floor improves Baton Rouge from 0.922 to 0.945, so the effect varies. |
| MEPSI | Removing the red-edge gate lifts mean AUC from 0.604 to 0.860. NDWI still averages 0.990. |
| TFIDI | Removing the upper NDWI gate lifts mean AUC from 0.613 to 0.786. The water-occurrence map cannot establish tide at acquisition. |
| BH-DFSI | Mean AUC after the burn-ratio floor is 0.92183. Adding soil first lowers it to 0.90993. Adding soil after vegetation raises it from 0.89471 to 0.89829. The cap changes mean AUC by less than one millionth. The apparent contribution depends on which terms are already present. |
| HSAI | The full product beats the original BSI baseline twice. The later low-NDVI check beats the full product three times. WorldCover also uses Sentinel-2 observations and vegetation features. |
| PCADI | In the only eligible asphalt scene, brightness scores 0.699, the brightness floor 0.603 and the full product 0.572. The broad pavement result answers a different question. |

These examples reproduce three distinct effects. A lower bound creates ties, a gate suppresses otherwise informative observations, and multiplication changes the ranking differently depending on other terms. They do not justify a universal explanation or a new winning formula. Means are unweighted across sites within each question. AUC and Spearman correlation measure different quantities. Differences are descriptive, with no generalization intervals. The original reference-map verdicts below retain their 0.01 margin.

## Can we predict the best date for simplified CCTTI?

In the [observation-date trial](wheat-timing/README.md), local temperature selected a best image at 9 of 17 new Québec wheat sites. A fixed May 12 target did so at 12. The rules picked the same image at 14 sites. Targets from May 10 through 15 were indistinguishable at this sampling frequency.

## Does carrying the earlier soil adjustment forward help?

The [two-date trial](two-date/README.md) compared 1,027 fields across 12 new sites. The earlier soil multiplier applied to later NDVI averaged 0.92240 AUC, ahead of later NDVI (0.90829) but behind early simplified CCTTI (0.93739) and the average of the two NDVIs (0.93150). Only one site cleared both planned margins.

## Did the Q06 wheat advantage recur?

The [2019–2026 Q06 follow-up](q06/README.md) found a second early-spring advantage in 2020, alongside the known 2021 result. Only 2026 met the complete-season criteria among the seven other years. It had no practical gain over NDVI. The study cannot distinguish soil effects from crop emergence, management or moisture.

## Does the Montana wheat result carry over to grower declarations?

The [masked Québec study](wheat-blind/README.md) followed 465 fields across three spring dates at eight new sites. Simplified CCTTI averaged 0.90152 AUC against 0.90096 for NDVI, 0.88221 for SAVI and 0.88056 for MSAVI2. Both wins over all three by more than 0.01 came from one site. The records identify declared wheat season. They do not establish planting day or crop development on an image date.

## Can we predict when simplified CCTTI will help?

The [prediction study](cctti-predict/README.md) tested a brightness rule across 69 archived images and six new observations. It missed all 15 wins over both soil-adjusted standards. In a separate eight-location pilot, previous winners won 5 of 8 later comparisons versus 2 of 8 at matched locations. Only one of those seven wins also beat NDVI by more than 0.01 AUC.

## Does simplified CCTTI beat soil-adjusted standards?

[The SAVI and MSAVI2 comparison](cctti-rivals/README.md) tested 24 new locations over two springs. Simplified CCTTI scored 0.00429 AUC above SAVI and 0.00622 above MSAVI2 on average. Both uncertainty intervals included zero. Only 2 of 45 cases beat both standards by more than 0.01. The [earlier work search](cctti-rivals/novelty.md) found related formulas and left priority unresolved.

## Can soil and vegetation predict when the adjustment helps?

[The condition study](cctti-conditions/README.md) froze 48 image-based decisions before scoring 24 new locations in 2020 and 2021. Of the 46 eligible pairs, the adjustment improved 37 scores. Five gains exceeded 0.01 AUC. Choosing by condition trailed always adjusting by 0.00122 AUC on average. The rule failed the planned test for consistently larger gains.

## CCTTI without the threshold at new sites

The [prospective follow-up](cctti-transfer/README.md) tested the soil adjustment alone against NDVI. In spring 2022, mean AUC rose by 0.00554 across 11 new locations. Two cleared the 0.01 margin. In spring 2023, mean AUC rose by 0.00091 across 12 locations. None cleared the margin. Neither year met the practical rule. These comparisons use annual crop classes and leave the displayed CCTTI unchanged.

## BH-DFSI at six California fires

[`bhdfsi-six-fires.csv`](bhdfsi-six-fires.csv). Each score is an AUC: 0.5 is chance and 1.0 is perfect separation between pixels just inside and just outside the CAL FIRE perimeter, within 250 m.

| Fire | BH-DFSI | NBR | dNBR |
|---|---:|---:|---:|
| Corral 2024 | 0.984 | 0.988 | 0.971 |
| Rabbit 2023 | 0.941 | 0.950 | 0.943 |
| Post 2024 | 0.916 | 0.938 | 0.960 |
| Fairview 2022 | 0.891 | 0.882 | 0.891 |
| Electra 2022 | 0.865 | 0.926 | 0.968 |
| Oak 2022 | 0.793 | 0.872 | 0.915 |
| **Mean** | **0.898** | **0.926** | **0.941** |

NBR is the standard burn ratio on one date. dNBR compares dates before and after the fire. A perimeter is not a burn-severity map, and debris flow was not tested.

## CD-UAI at seven river gauges

[`cduai-morgan-city.csv`](cduai-morgan-city.csv) and [`cduai-six-gauges.csv`](cduai-six-gauges.csv). Values are Spearman rank correlations with USGS turbidity measured within 30 minutes of the satellite pass.

| Gauge | Matches | CD-UAI | Red-green ratio |
|---|---:|---:|---:|
| Mississippi River, Baton Rouge LA (07374000) | 18 | 0.931 | 0.922 |
| Lower Atchafalaya River, Morgan City LA (07381600) | 23 | 0.926 | 0.949 |
| Mississippi River, Belle Chasse LA (07374525) | 24 | 0.827 | 0.879 |
| San Joaquin River CA (11337190) | 24 | 0.407 | 0.584 |
| Missouri River, Hermann MO (06934500) | 24 | 0.359 | 0.363 |
| Sacramento River CA (11455495) | 24 | 0.286 | 0.698 |
| James River VA (02035000) | 24 | 0.192 | 0.183 |

The live formula clips low values to zero. At the Sacramento gauge that set 23 of 24 readings to the same score. Morgan City used a 3 × 3 pixel sample at the gauge. The other six used water pixels within 200 m, a method added after the first one lost too many riverbank gauges.

## MEPSI and CCTTI against reference maps

[`reference-maps.csv`](reference-maps.csv), rules in [`reference-maps-rules.md`](reference-maps-rules.md), written before scoring. Each score is an AUC against a map made by someone else: JRC Global Surface Water for MEPSI, the USDA Cropland Data Layer for CCTTI. Claude ran this on 17 December 2026.

| Record | Site | Ours | Rival | Result |
|---|---|---:|---:|---|
| MEPSI | West Siberian tundra (gallery scene) | 0.688 | NDWI 0.978 | loses |
| MEPSI | Yukon–Kuskokwim Delta, Alaska | 0.614 | NDWI 0.993 | loses |
| MEPSI | Prairie Pothole Region, North Dakota | 0.511 | NDWI 1.000 | loses |
| CCTTI | Peoria County, Illinois (gallery scene) | 0.923 | NDVI 0.948 | loses |
| CCTTI | Sumner County, Kansas | 0.955 | NDVI 0.968 | loses |
| CCTTI | Palouse, Washington | 0.985 | NDVI 0.988 | ties |

MEPSI was withdrawn from the live set on 17 December 2026 because of this result. It shows nothing over 62% to 98% of permanent water, depending on the site. Its algae gate (NDCI below 0.05) rejects dark tundra lakes, where red and red-edge reflectance are both below 0.01 and the ratio sits at the cutoff. In the Prairie Pothole frame the December 20 ablation found that the red-edge gate alone zeros 97.7% of mapped target pixels. Removing the vegetation gate alone barely changes the result. The published gallery overlay shows the same thing: a few lakes lit, most left dark.

CCTTI's clip at NDVI 0.25 turns most bare fields into ties at zero. That costs it a little against plain NDVI at every site.

## Round 2: HSAI, TFIDI and PCADI against reference maps

Same file, rules and margin as above, in the rules file's "Round 2" section, written before scoring. These three drew a different picture from their rival, so they were the remaining candidates for a formula that adds something. Claude ran this on 17 December 2026.

| Record | Site | Ours | Rival | Result |
|---|---|---:|---:|---|
| HSAI | Houston, Texas (gallery scene) | 0.954 | BSI 0.761 | wins |
| HSAI | Atlanta, Georgia | 0.936 | BSI 0.991 | loses |
| HSAI | Fresno, California | 0.727 | BSI 0.531 | wins |
| TFIDI | Yellow River Delta (gallery scene) | 0.577 | NDWI 0.820 | loses |
| TFIDI | Wadden Sea, Schiermonnikoog | 0.607 | NDWI 0.985 | loses |
| TFIDI | Bay of Mont-Saint-Michel | 0.655 | NDWI 0.997 | loses |
| PCADI | Phoenix Sky Harbor (gallery scene) | 0.562 | low brightness 0.257 | wins |
| PCADI | Dallas Love Field | 0.522 | low brightness 0.045 | wins |
| PCADI | Las Vegas | 0.536 | low brightness 0.452 | wins |

**HSAI** beats BSI at two of three sites, so by the rule it earns more testing. A check added after scoring, which does not change that verdict, shows where the win comes from. Plain low NDVI scored 0.973, 0.998 and 0.848 at the same three sites, above HSAI each time. HSAI's advantage over BSI is its NDVI term. Its BSI term makes it slightly worse than NDVI alone.

**TFIDI** loses at all three and was withdrawn from the live set on 17 December 2026. It shows nothing over 69% to 84% of the ground that is sometimes under water. In the Wadden Sea the water map counts most mudflat as permanent water, so the target there is mainly beach plain and salt-marsh edge.

**PCADI** wins at all three only because its rival does worse than chance. Its own scores are close to chance (0.52 to 0.56), and it shows nothing over 87% to 96% of mapped pavement. The mapped lots and aprons are mostly brighter than the vegetation around them, and PCADI claims only dark asphalt. OpenStreetMap areas do not say which pavement is dark, so this test cannot judge PCADI's claim.

## Round 3: PCADI on asphalt only

Rules in the rules file's "Round 3" section, written before scoring. Only pavement that OpenStreetMap tags as asphalt counts as target. Sites were taken in a fixed order until three qualified with 500 or more target pixels.

| Site | Asphalt pixels | Ours | Rival | Result |
|---|---:|---:|---:|---|
| Phoenix Sky Harbor (gallery scene) | 438 | | | too few |
| Dallas Love Field | 66 | | | too few |
| Las Vegas | 952 | 0.572 | low brightness 0.699 | loses |
| Houston Hobby Airport | 10 | | | too few |
| Denver | 57 | | | too few |
| Atlanta | 12 | | | too few |

Only one of six sites qualified. Surface tags were incomplete, and the 40 m edge exclusion reduced valid asphalt pixels from 11,590 to 1,535 across the six sites. The rule preferentially excludes narrow objects. We retained the original rule. By its own rules the test is inconclusive. At the one site that qualified, PCADI lost to plain low brightness and showed nothing over 85% of asphalt. The asphalt-against-concrete contrast never had enough concrete pixels to report.

## Single-scene checks

- **KCDSI:** 53% of lit pixels fall inside the historical California kelp beds, which cover 6.4% of the frame. Shifting the map about 245 m cut that to 25–36%. The kelp maps predate the 2021 scene.
- **TT-API:** six published FM2 survey points all lie within 100 m of lit pixels at a score cutoff near 0.1, and none do near 0.3.
- **PETI:** rank correlation with same-day chlorophyll products was -0.071 (MODIS Aqua), -0.157 (MODIS Terra), 0.050 (VIIRS Suomi NPP), and -0.079 (Sentinel-3B OLCI). The products covered 16–29% of the lit area.

Sources: [USGS water data](https://waterdata.usgs.gov/), [CAL FIRE historical perimeters](https://www.arcgis.com/home/item.html?id=c3c10388e3b24cec8a954ba10458039d), [California kelp beds](https://www.arcgis.com/home/item.html?id=e6942be85341458f94ae71f7933a5a3a), [FM2 field coordinates](https://data-nordicana.cen.ulaval.ca/donnees/n_45573/v584806/file/supp/Zolkos_and_Tank_Peel_Plateau_RTS-Supplementary_040219.pdf), [NASA GIBS](https://gibs.earthdata.nasa.gov/), and [Earth Search Sentinel-2 L2A](https://earth-search.aws.element84.com/v1/).
