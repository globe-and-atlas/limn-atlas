# How the rival comparisons work

Written 15 December 2026, before any rival image was rendered. The fire and river scores on the two cross-site cards were already known.

**The rival.** One established index, or one plain measurement, for the surface each record claims to show. It was chosen from the formula and the claim, not from results.

| Record | Claim | Rival |
|---|---|---|
| BH-DFSI | Burned hillsides | NBR, low values |
| CD-UAI | Turbid water | Red-green ratio (NDTI) |
| CSRC | Surface scum | NDCI |
| HSAI | Bare and built ground | BSI |
| MEPSI | Open shallow ponds | NDWI (green and near infrared) |
| PCEI | Milled peat | NDVI, low values |
| CCTTI | Green cover | NDVI |
| TFIDI | Wet tidal ground | NDWI (green and near infrared) |
| PCADI | Dark pavement | Visible brightness, low values |
| EC-ACI | Built and dry ground | NDBI |

BH-DFSI gets a second rival, NBR with water pixels removed, because an earlier draft showed NBR lighting the ocean. CD-UAI and CSRC get a second rival limited to water pixels. That was added after the first CD-UAI render, where the plain ratio lit land.

**Same scene, same pixels, same colors.** Both use the gallery scene and the pixels the published overlay leaves unmasked.

**Same amount of light.** The rival's pixels are put in order and given our overlay's displayed values in that order. Both images then contain exactly the same colors in the same amounts, and only the places can differ. No threshold or gain is chosen for the rival.

**Match.** A pixel is lit when its displayed value is at least 0.3. Overlap is the share of our lit pixels that the rival also lights. Match corrects it for chance: (overlap − lit share) ÷ (1 − lit share). 100% is the same picture and 0% is chance.

- 90% or more: **Same picture.** Our extra terms change little here.
- 70% to 89%: **Mostly the same.**
- Under 70%: **Different picture.**

The data file also gives the match at a lower cutoff of 0.15. It was added after the first full run, because HSAI glows mostly below 0.3. It never sets the verdict. It would not change any of the ten headline verdicts.

**Winner.** Named only where outside measurements exist. A different picture is not a better one. Notes on what differs are judgments by eye.

**Check on the frames.** Our overlay is recomputed from the public archive, not copied from the gallery. Averaged into 4 × 4 pixel blocks, its colors must correlate with the published overlay at 0.93 or more. All ten passed, from 0.942 to 0.998. The first version of this check compared single pixels at 0.8. It was changed after EC-ACI scored 0.759, because the two archives sample fine city texture differently. Shifting an overlay by 6 pixels drops the block check to 0.901 or less in all ten scenes.

*17 December 2026.* MEPSI and TFIDI were withdrawn from the live set after the [reference-map tests](reference-maps-rules.md), and their cards were removed. The figures above describe the original ten.
