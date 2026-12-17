# How the reference-map test works

Written 17 December 2026, before any score was computed. The sites, scenes, reference classes and winning margin below were fixed first.

**The question.** Two demonstrated records, MEPSI (open shallow ponds) and CCTTI (green fields against bare ones), drew the same picture as their simpler rival on one scene. Here each is scored, alongside its rival, against a map of its target made by someone else, at three sites.

| Record | Rival | Reference map | Target class | Background class |
|---|---|---|---|---|
| MEPSI | NDWI (B03 − B08) / (B03 + B08) | JRC Global Surface Water occurrence, 1984–2020 (Landsat, 30 m) | Water in 90% or more of observations | Never water (0%) |
| CCTTI | NDVI (B08 − B04) / (B08 + B04) | USDA Cropland Data Layer for the scene year (30 m) | Winter cereals, green in spring: winter wheat (24), double-crop winter wheat (26, 225, 236, 238), rye (27) | Fields not yet planted: corn (1), sorghum (4), soybeans (5), spring wheat (23), fallow or idle (61) |

Pixels between the two classes (water in 1–89% of observations, or any other crop) are left out.

**Sites.** The gallery frame and scene, plus two new places known for the target, chosen by name before looking at any overlay. New frames are 20 km square around the point.

| Record | Site | Centre or frame | Scene window |
|---|---|---|---|
| MEPSI | West Siberian tundra (gallery) | Gallery frame | Gallery scene, 27 Sep 2021 |
| MEPSI | Yukon–Kuskokwim Delta, Alaska | 61.25, −164.60 | 1 Jul – 30 Sep 2021 |
| MEPSI | Prairie Pothole Region, North Dakota | 47.10, −99.20 | 1 Jul – 30 Sep 2021 |
| CCTTI | Peoria County, Illinois (gallery) | Gallery frame | Gallery scene, 9 Mar 2022 |
| CCTTI | Sumner County, Kansas | 37.25, −97.45 | 1 Mar – 15 Apr 2022 |
| CCTTI | Palouse, Whitman County, Washington | 46.90, −117.30 | 15 Mar – 30 Apr 2022 |

**Scene choice at new sites.** Earth Search Sentinel-2 L2A tiles that cover the whole frame, lowest tile cloud cover first, earlier date on a tie. A scene is used only if 80% or more of the frame is scene class 4, 5 or 6 (vegetation, bare ground, water), the same classes the live overlays keep. Otherwise the next one in that order.

*Amended 17 December 2026, after the Siberian gallery score and before any score at a new site.* The Yukon–Kuskokwim frame lies across two tiles and no single tile covers it. Tiles from the same satellite pass are now joined, as the gallery and rival renders already do, and the 80% rule applies to the joined frame. Passes are still taken in order of their lowest tile cloud cover.

**Pixels.** A 20 m grid in the tile's own projection. Sentinel-2 bands are averaged onto it. The reference map is placed on it by nearest neighbour. Only scene classes 4, 5 and 6 count. Edges are dropped, because a 30 m map and a 10 m image disagree there:

- MEPSI: any pixel within 40 m of the other class.
- CCTTI: any pixel within 60 m of a different crop code, so only field interiors count.

**Score.** AUC, the same measure used for the six fires: the chance that a randomly picked target pixel scores higher than a randomly picked background pixel. 1 is perfect separation and 0.5 is chance. Ties count as half. Our record uses its displayed value (0–1, after its gates and clipping), because that is what a reader sees. The rival uses its plain value. The share of pixels our record leaves at exactly zero is reported, because clipping turns them into ties.

**Too few pixels.** A site with fewer than 500 target or 500 background pixels after the edge rule is reported with its counts and does not count towards the verdict.

**Winner at a site.** Our record wins if its AUC is more than 0.01 above the rival's, loses if more than 0.01 below, and ties otherwise.

**What would scale this up.** A record that wins at 2 or more of its 3 sites earns the same test on more sites and more records. A record that loses or ties at 2 or more stays demonstrated, with a note that a standard index does the same job.

**What this cannot show.** The water map is a 36-year summary, not the scene date. The crop map does not record cover crops, so a green cover-cropped corn field counts as background for both indices. Both maps are 30 m. Pixel counts are large but neighbouring pixels are not independent, so no confidence interval is given.

## Round 2: HSAI, TFIDI and PCADI

Written 17 December 2026, before any round-2 score was computed. These three drew a different picture from their rival in the rival comparison, so they are the records where a custom formula might add something. Everything above (scene rule, 20 m grid, kept scene classes, AUC on the displayed value, 0.01 margin, 500-pixel minimum, 2-of-3 bar) applies unchanged, including the amendment that joins tiles of one pass.

| Record | Rival | Reference map | Target class | Background class |
|---|---|---|---|---|
| HSAI | BSI ((B11 + B04) − (B08 + B02)) / ((B11 + B04) + (B08 + B02)) | ESA WorldCover 2021 (10 m) | Built-up (50) and bare or sparse (60) | Tree (10), shrub (20), grass (30), crop (40), herbaceous wetland (90), mangrove (95) |
| TFIDI | NDWI (B03 − B08) / (B03 + B08) | JRC Global Surface Water occurrence, 1984–2020 | Sometimes water: 10% to 89% of observations | Never water (0%) |
| PCADI | Visible brightness, low: −(B02 + B03 + B04) | OpenStreetMap paved areas, read on 17 December 2026 | Inside parking lots (amenity=parking) and airport aprons (aeroway=apron), mapped as areas, and runways and taxiways drawn at their tagged width (45 m and 23 m if untagged) | WorldCover tree, shrub, grass, crop, bare, wetland or mangrove that is not near a target area or a WorldCover built-up pixel |

TFIDI's target leaves out permanent water, because TFIDI claims wet ground and gates out open water. Pixels in neither class are left out.

| Record | Site | Centre or frame | Scene window |
|---|---|---|---|
| HSAI | Houston, Texas (gallery) | Gallery frame | Gallery scene, 19 Aug 2023 |
| HSAI | Atlanta, Georgia | 33.75, −84.39 | 1 Jun – 31 Aug 2021 |
| HSAI | Fresno, California | 36.75, −119.78 | 1 Jun – 31 Aug 2021 |
| TFIDI | Yellow River Delta, China (gallery) | Gallery frame | Gallery scene, 8 Sep 2021 |
| TFIDI | Wadden Sea at Schiermonnikoog, Netherlands | 53.45, 6.15 | 1 Apr – 30 Sep 2021 |
| TFIDI | Bay of Mont-Saint-Michel, France | 48.66, −1.55 | 1 Apr – 30 Sep 2021 |
| PCADI | Phoenix Sky Harbor, Arizona (gallery) | Gallery frame | Gallery scene, 11 Jul 2021 |
| PCADI | Dallas Love Field, Texas | 32.85, −96.85 | 1 Jun – 31 Aug 2021 |
| PCADI | Las Vegas, Nevada | 36.08, −115.15 | 1 Jun – 31 Aug 2021 |

**Edges.** Each class drops pixels within 40 m of the other. PCADI's background also drops pixels within 40 m of WorldCover built-up, because streets and roofs are not in the target map.

**What this cannot show.** WorldCover is an annual map from 2021, and the Houston scene is from 2023. The water map summarises 36 years, and the tide at each scene is unknown, so a flat under water at the scene time counts as target for both indices. Inland ponds that are sometimes dry also count as target. OpenStreetMap was read in 2026 and is not complete. Its parking lots include bright concrete, which PCADI does not claim, and both indices are scored on them.

## Round 3: PCADI on asphalt only

Written 17 December 2026, before any round-3 score was computed. Round 2 could not judge PCADI, because most mapped pavement was bright concrete and PCADI claims dark pavement. This round keeps only pavement that OpenStreetMap tags as asphalt. The OpenStreetMap answers for the first three sites were already downloaded in round 2, but their surface tags had not been counted or scored.

**Target.** Inside parking lots and airport aprons tagged `surface=asphalt`, and on runways and taxiways tagged `surface=asphalt` at their width. The same 40 m interior rule applies.

**Background.** Unchanged from round 2: unpaved WorldCover land, at least 40 m from any mapped pavement (any surface) and from WorldCover built-up.

**Secondary contrast, reported but not setting the verdict.** Asphalt interiors against interiors of paved areas tagged `surface=concrete`. This asks whether PCADI picks dark pavement out of pavement.

**Sites.** Taken in this order until three have at least 500 target and 500 background pixels. A site that falls short is reported with its counts and skipped.

| Order | Site | Centre or frame | Scene window |
|---|---|---|---|
| 1 | Phoenix Sky Harbor, Arizona (gallery) | Gallery frame | Gallery scene, 11 Jul 2021 |
| 2 | Dallas Love Field, Texas | 32.85, −96.85 | 1 Jun – 31 Aug 2021 |
| 3 | Las Vegas, Nevada | 36.08, −115.15 | 1 Jun – 31 Aug 2021 |
| 4 | Houston Hobby Airport, Texas | 29.65, −95.28 | 1 Jun – 31 Aug 2021 |
| 5 | Denver, Colorado | 39.75, −104.99 | 1 Jun – 31 Aug 2021 |
| 6 | Atlanta, Georgia | 33.75, −84.39 | 1 Jun – 31 Aug 2021 |

Scene rule, grid, score, rival (low visible brightness), margin and the 2-of-3 bar are unchanged.

**What this cannot show.** Surface tags are volunteered and incomplete. Asphalt ages from black to pale grey, so "asphalt" is not the same as "dark". The map was read in 2026 and the scenes are from 2021.
