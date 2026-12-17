# Evidence tables

Measurements behind the evidence levels on the gallery page. An AI agent (Codex) collected them on 14 December 2026. A second agent (Claude) recomputed the station correlations and the fire averages from these files on 15 December and got the same values. The kelp, thaw-slump, and bloom figures were not recomputed, because their source maps are not stored here.

These are exploratory tests, not independent validation. Every record stays below V1.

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

MEPSI was withdrawn from the live set on 17 December 2026 because of this result. It shows nothing over 62% to 98% of permanent water, depending on the site. Its algae gate (NDCI below 0.05) rejects dark tundra lakes, where red and red-edge reflectance are both below 0.01 and the ratio sits at the cutoff. Its vegetation gate rejects green prairie lakes. The published gallery overlay shows the same thing: a few lakes lit, most left dark.

CCTTI's clip at NDVI 0.25 turns most bare fields into ties at zero. That costs it a little against plain NDVI at every site.

## Single-scene checks

- **KCDSI:** 53% of lit pixels fall inside the historical California kelp beds, which cover 6.4% of the frame. Shifting the map about 245 m cut that to 25–36%. The kelp maps predate the 2021 scene.
- **TT-API:** six published FM2 survey points all lie within 100 m of lit pixels at a score cutoff near 0.1, and none do near 0.3.
- **PETI:** rank correlation with same-day chlorophyll products was -0.071 (MODIS Aqua), -0.157 (MODIS Terra), 0.050 (VIIRS Suomi NPP), and -0.079 (Sentinel-3B OLCI). The products covered 16–29% of the lit area.

Sources: [USGS water data](https://waterdata.usgs.gov/), [CAL FIRE historical perimeters](https://www.arcgis.com/home/item.html?id=c3c10388e3b24cec8a954ba10458039d), [California kelp beds](https://www.arcgis.com/home/item.html?id=e6942be85341458f94ae71f7933a5a3a), [FM2 field coordinates](https://data-nordicana.cen.ulaval.ca/donnees/n_45573/v584806/file/supp/Zolkos_and_Tank_Peel_Plateau_RTS-Supplementary_040219.pdf), [NASA GIBS](https://gibs.earthdata.nasa.gov/), and [Earth Search Sentinel-2 L2A](https://earth-search.aws.element84.com/v1/).
