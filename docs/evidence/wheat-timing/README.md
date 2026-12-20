---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T17:23:36-06:00"
---

# When should we observe simplified CCTTI?

**Start with the available image closest to mid-May for this Québec wheat comparison.** Adjusting the target for local temperature did not improve selection reliably. In this sample, targeting any day from May 10 through 15 picked exactly the same images. The observations cannot distinguish those target days.

We tested how well simplified CCTTI ranks declared winter wheat above spring wheat on previously unused ground. Each site had two or three sampled dates. AUC is the share of winter–spring field pairs correctly ordered, with half credit for ties. A perfect ranking scores 1. A score of 0.5 is chance.

| Rule | Mean AUC | Best date, including ties | Within 0.01 of best | Average gap to best |
|---|---:|---:|---:|---:|
| Closest to May 12 | **0.91839** | **12/17** | **13/17** | **0.01545** |
| Local temperature target | 0.90274 | 9/17 | 11/17 | 0.03111 |
| Earliest sampled image | 0.89369 | 8/17 | 10/17 | 0.04016 |
| Uniform random date, expected | 0.87634 | 45.1% | 52.0% | 0.05751 |
| Best after seeing the answers | 0.93385 | 17/17 | 17/17 | 0 |

The weather rule picked a best date at 9 sites, came close at 2 more and missed by over 0.01 at 6. Its near-best count fell one short of the required 12. NDVI on the same weather-selected dates averaged 0.89598. This descriptive comparison does not establish simplified CCTTI superiority.

[View full-size chart](dates.svg) · [Rules](protocol.md) · [Forecast](forecast.json) · [Choices](choices.csv) · [Field counts](fields.csv) · [Scores](scores.csv) · [Summary](summary.json) · [Replay and credits](replay.md)

![Targets, chosen images and AUC on each sampled date for 18 Québec sites](dates.svg)

## Where timing made a difference

Temperature and May 12 chose the same image at **14 of 17** sites. At each of the three differences, the weather rule moved the observation into April and lost ground.

| Site | Weather pick | AUC | May 12 pick | AUC | Weather minus fixed |
|---|---|---:|---|---:|---:|
| D05, 2026 | Apr 21 | 0.9722 | May 21 | 0.9924 | −0.0202 |
| D16, 2026 | Apr 21 | 0.7273 | May 21 | 0.9697 | −0.2424 |
| D17, 2024 | Apr 14 | 0.9643 | May 19 | 0.9679 | −0.0036 |

D16 accounts for 91% of the net difference. Its May 4 weather target picked April 21 over May 21 by four days of calendar distance. The April preview shows patchy haze. Crop development and image quality could both affect this comparison. Removing one of the 29 fields at a time left a gap of 0.214–0.267 to the best observed score. Removing the entire site reduced the average weather disadvantage to 0.00149. D16 remains in the primary result. Conversely, D15 supplied 96% of the weather rule's net gain over earliest.

## Planned decision

| Weather minus control | Different picks | Wins / ties / losses | Mean change | Adjusted interval | Omit one site |
|---|---:|---:|---:|---:|---:|
| Earliest | 6 | 2 / 14 / 1 | +0.00904 | −0.00357 to +0.03388 | +0.00035 to +0.01100 |
| May 12 | 3 | 0 / 15 / 2 | −0.01566 | −0.05725 to 0 | −0.01664 to −0.00149 |

Neither interval clears zero in the predicted direction. Keep the simple schedule as a working benchmark. A reliable advantage for a particular date remains unproven. Comparisons use a ±0.01 tie range and paired 20,000-draw site bootstrap intervals of 97.5% each. Nearby sites can share conditions. These intervals describe sensitivity to the sampled sites.

## What was held out

- Training used 22 earlier Québec sites. We summed positive March temperatures, projected April onward from five earlier springs at each location and learned a target of 230 degree days. It yielded target dates between May 1 and 21. The fitted fixed target, April 19, always picks the earliest representative in these windows. May 12 was the median weather target and was specified before searching for new images.
- We selected 18 disjoint 16 km squares using [FADQ declarations](https://www.fadq.qc.ca/documents/donnees/base-de-donnees-des-parcelles-et-productions-agricoles-declarees/). Some squares touch at corners. Local commit `d0d6794` fixed the test and target dates before retrieval. Commit `99911a3` fixed image selections and field scores before the crop-code join. AI agents carried out the work. This is software masking under local control.
- We found 44 qualifying Sentinel-2 images in 54 windows. Seven early windows, two middle windows and one late window lacked a qualifying pass. D14 had only one date, excluding 97 fields. Another 80 fields failed common coverage. The 17 scored sites retained 373 winter and 616 spring fields on 80,813 pixel centers shared across available dates within each site. Sites have equal weight.
- On the **nine sites with three dates**, May 12 picked a best image at 8 (mean 0.96793), weather at 5 (0.93835) and earliest at 3 (0.92048). Mean AUC by window was 0.92048 early, 0.95072 middle and 0.77032 late. On the eight two-date sites, May 12 and weather selected identical observations.
- The nearest-date equivalence check for May 10–15 was descriptive after scoring. It uses only image availability on eligible sites. No parameter was refit. The field deletion check was added before joining crop codes and does not change the decision.

Separate AI replays reproduced the site roster from the original declaration archives and the target days from the archived weather requests. Direct winter–spring pair counting from the archived grids matched 4,914 field scores and 86 date-by-index AUC values. The check did not repeat catalog retrieval or raster warping.

## What to try next

Use more cloud-screened passes around mid-May, with a later year held out in full. Keep the mid-May rule fixed. Compare a forecast using only weather available at decision time against that schedule, recording when the rules actually choose different images. The current exercise needs the full set of available dates to select a nearest image. It cannot determine the best day between overpasses, establish actual emergence dates or justify a real-time forecast. The live Atlas formula and evidence tier are unchanged.
