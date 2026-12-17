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
