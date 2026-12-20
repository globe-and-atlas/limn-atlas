---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T13:30:50-06:00"
---

# Simplified CCTTI and earlier work

**No independent exact match surfaced in this search. Scientific priority remains unestablished.** Earlier work already corrects NDVI for background reflectance, combines vegetation and soil signals, and treats positive bare-soil index values as a sign of exposure. A defensible contribution is testing the specific one-sided correction on held-out locations, including losses and near ties.

## What we looked for

Let N, R, B and S denote Sentinel-2 near infrared, red, blue and SWIR1 reflectance. Write D for (N − R)/(N + R + ε), P for S + R and Q for N + B. The Atlas uses ε = 0.001 in both ratios.

- With P ≤ Q the score is D.
- With P > Q the score is D × (2Q + ε)/(P + Q + ε).

This is exactly D × (1 − max(0, BSI)) for BSI = (P − Q)/(P + Q + ε). A positive BSI shrinks the magnitude of NDVI. Negative NDVI values move toward zero as well. Neither the small denominator offset nor naming the formula CCTTI is a persuasive basis for novelty. The search treated an equivalent formula with a different zero guard as a potential match. The ungated product D × (1 − BSI) would also change negative-BSI pixels and is a distinct near match.

The Atlas itself already records the exact variant in [the component study code](https://github.com/globe-and-atlas/limn-atlas/blob/556b0a8d03851c31978dab7ac9240c126d36d671/execution/replay_atlas.py#L45-L49). The [displayed overlay](https://github.com/globe-and-atlas/limn-atlas/blob/556b0a8d03851c31978dab7ac9240c126d36d671/src/atlas-indices.js#L802-L806) first subtracts 0.25 from NDVI and floors that term at zero, then applies the same soil factor, a display gain and a cap. The variant removes those extra operations.

## Closest precedents

| Source | Overlap | Difference from this variant |
|---|---|---|
| [Huete, 1988](https://doi.org/10.1016/0034-4257(88)90106-X) and [Qi et al., 1994](https://doi.org/10.1016/0034-4257(94)90134-1) | Vegetation estimates adjusted for soil background | SAVI and the square-root form MSAVI2 use red and NIR only. |
| [Nemani et al., 1993](https://doi.org/10.1080/01431169308904290), [NDVIc](https://www.indexdatabase.de/db/i-single.php?id=377) and [RStoolbox implementation](https://search.r-project.org/CRAN/refmans/RStoolbox/html/spectralIndices.html) | A direct precedent for multiplying NDVI by one minus a background signal | The correction uses SWIR normalized between canopy endpoints. There is no positive four-band BSI term. |
| [Rikimaru and Miyatake, 1997](https://acrs-aars.org/proceeding/ACRS1997/Papers/FR97-5.htm) and [ESA APEx BSI](https://algorithm-catalogue.apex.esa.int/apps/bsi) | Four-band soil contrast and use alongside vegetation | The forest canopy model combines variables by principal components. ESA describes the signed soil ratio itself. |
| [D’Andrimont et al., 2018](https://www.mdpi.com/2072-4292/10/8/1300), equations 1–2 | Positive BSI marks possible bare soil | Counts positive dates instead of multiplying by the amount above zero. |
| [Mzid et al., 2021](https://www.mdpi.com/2072-4292/13/3/474) | Sentinel-2 NDVI and BSI on agricultural land | Separate thresholds identify exposed land. |
| [Winter wheat mapping, 2022](https://www.mdpi.com/2072-4292/14/18/4529), sections 2.3.2–3 | Uses BSI and NDVI to identify the same crop family | Uses observations from sowing and growth as separate features. |
| [Dal Lago et al., 2026](https://doi.org/10.1016/j.rse.2026.115553), equation 1 and [HyBRIS](https://github.com/pdallago97/HyBRIS) | Inversion of a soil signal using one minus BSI | Scales a time series and combines it with radar information. |
| [Declaro et al., 2025](https://www.mdpi.com/2072-4292/17/16/2771), table 1, VAWIweighted | Same four bands and a multiplicative complement | It multiplies a NIR–SWIR water ratio by one minus EVI. The roles of the signals differ. |

[Cover-crop termination has also been studied with time series](https://doi.org/10.1016/j.srs.2022.100073). Scoring one spring image against annual crop classes does not measure the timing of an event.

## Search record

On 20 December 2026 we searched publisher pages, web-indexed papers, public code and index catalogs. Query families included CCTTI and its expanded name, NDVI × (1 − BSI), NDVI × (1 − BI), NDVI with max(0, BSI), inverted BSI, positive BSI, vegetation multiplied by soil correction, SWIR-adjusted NDVI, NDVIc and cover-crop termination. We compared the algebra above to the plausible four-band candidates. The review looked for earlier independent disclosure, excluding the Atlas itself as evidence of outside use.

- [Awesome Spectral Indices 0.12.0](https://github.com/awesome-spectral-indices/awesome-spectral-indices/blob/0.12.0/output/spectral-indices-dict.json) had 280 records. Five expressions or band lists included B, R, N and S1. Only BI used exactly these four. It is the soil component.
- The [parallel development schema](https://awesome-spectral-indices.github.io/awesome-spectral-indices/CHANGELOG.html) had 340 records. Sixteen included these four bands. The six with exactly those inputs were BI and five VAWI variants. Neither snapshot referenced BI, BSI or NDVI as a standalone subexpression by name. See [checksums and candidate IDs](catalog-screen.json). The snapshots overlap.
- The [Index Database](https://www.indexdatabase.de/db/i.php) and its [second page](https://www.indexdatabase.de/db/i.php?offset=2) listed 519 entries at inspection, with 514 populated formula fields. We screened formula text and names, then inspected likely matches, including NDVIc. We also checked [RStoolbox's formula table](https://search.r-project.org/CRAN/refmans/RStoolbox/html/spectralIndices.html). Counts are not counts of unique inventions.

Catalogs omit some methods and contain alternative names. Search engines can discard operators, and figures, unindexed code, translation, alternative band notation and unpublished implementations can hide equivalent algebra. This was a targeted scientific check. It does not establish that no one has used the formula, or that it is patentable.
