---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T19:23:30-06:00"
---

# When a water correction erases water

Keep Sentinel-2 scene classification (SCL) as the default. A useful review question is how much of the proposed deletion cuts into the interior of mapped water. Darkness alone missed a major failure. This test predicts damage from applying a correction to SCL. It cannot certify the original map.

## Two failures in the [original comparison](../water-date/README.md)

The correction removes SCL water where green is no higher than **both** near infrared and shortwave infrared (B11). Ties count against water. Among clear Landsat wet cells away from boundaries, the correction cut recall by 11.25 percentage points at Derwent (22 July 2024) and 7.25 at St Georges Basin (28 May 2024). Median distance of a loss to nonwater or invalid Sentinel cells was 377 m and 172 m respectively. That makes a shoreline-only explanation unlikely.

![Locations of lost water satisfying the removal condition at successive processing stages](stages.svg)

Each column below tracks the **same final lost cells** back through processing. Counts are separate snapshots, never summed. We compare band order, including signed values, without computing ratios on negative reflectances.

| Green ≤ both infrared bands | Derwent | St Georges Basin |
|---|---:|---:|
| Top of atmosphere, L1C | 0 | 0 |
| Signed surface values, L2A | 629 | 4,966 |
| Archived minimum applied before averaging | 8,807 | 5,634 |
| Delivered integer grid at 20 m | 9,867 | 6,182 |

We matched acquisitions, excluded native no-data zeros and used product metadata for scaling and offsets. On valid native samples at the losses the archive values matched max(1, DN − 1000) in units of 0.0001. We averaged green and near infrared over 2 × 2 native pixels and used native 20 m B11. The delivered grid differed from those archive averages by at most half a unit. Exact tie handling remains unresolved. See [Copernicus product documentation](https://sentiwiki.copernicus.eu/web/s2-products), [archive sources](cog-sources.json) and [diagnosis](diagnosis.json).

At Derwent, 6,149 lost cells had three identical minimum values. The archive floor erased distinctions between very dark bands. At St Georges Basin only 551 did. Most rejections were already present after surface processing. Neither comparison identifies why the surface estimates were so low or validates using L1C instead. On another date the correction retained 9,274/9,477 and 6,171/6,176 of the same locations still valid and marked water by SCL. This check uses Sentinel alone.

## Can the image warn us?

Before seeing Landsat masks we flagged scenes where at least 1% of SCL water would be removed more than 40 m inside the Sentinel mask with green ≤ 0.005 and B11 ≤ 0.010. Retrospectively both design cases trigger (10.62% and 6.76%). A prespecified comparator drops the brightness limits and counts the same interior removals. Distance describes map position, not water depth.

The outcome is at least a one-point drop in recall of Landsat wet cells, severe at five points. The primary evaluation excludes cells within 40 m of the opposite clear Landsat class. This reference buffer is separate from the Sentinel warning. Two windows per site, April–June and July–September, at 30 new southern Australian sites each year. We required observations within an hour, at least half the frame jointly usable and at least 500 buffered cells per class. See [selection](../water-date/protocol.md), [frozen rules](protocol.md), [predictions](predictions.json), [references](references.json), [scores](scores.csv) and [intervals](summary.json).

| Year | Scored pairs / sites | Dark interior caught | False alarms | Interior alone caught | False alarms | Anywhere caught | False alarms |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2024 | 29 / 19 | 3/4 | 0 | 4/4 | 5 | 4/4 | 15 |
| [2025](../water-loss-2025/README.md) | 28 / 19 | 3/6 | 0 | 6/6 | 2 | 6/6 | 13 |

2024 rules and forecasts were committed locally in 9ba6499 and aa3b802. Of 60 windows, 47 had forecasts. The dark warning caught Port Davey (92.15 points lost), D’Entrecasteaux Channel and Port Stephens. The latter two shared acquisition dates with the design cases, including the Derwent tile for the Channel. It missed Tamar estuary (9.22 points) where median green among losses was 0.049. Four harms fell short of the required five. Continuous dark score AUROC was 0.95 (95% site bootstrap 0.806–1, 236/20,000 draws undefined). No clear ranking advantage over counting removals anywhere in either year. The green minimum comparator made the same binary calls as the dark rule in both scored sets.

Including shoreline cells on the same pairs, dark caught 3/8 in each year. Interior alone caught 5/8 with four false alarms in 2024 and 8/8 with none in 2025. These small targeted samples and repeated sites limit generalization. The interior comparator stood out after comparing results. Test it as the primary warning on fresh geography before automating it.

## Should we withhold the correction on dark warnings?

A pass needs ≥90% wet recall and ≤1% dry false positives. In 2024 unchanged SCL passed 22/29, unconditional correction 25/29 and withholding on dark warnings 25/29. Mean wet recall, weighting sites equally, was 99.88%, 94.37% and 99.56%. The paired pass gain interval for withholding versus SCL reached zero. Including shores cost 0.62 points of recall, above the allowed 0.5. Neither year cleared both evaluations. The previous land false-alarm warning applies a correction when triggered, the opposite action to this veto.

## Offline replay

With Python 3.13 and requirements-replay.txt, run from the repository root using fresh output directories.

```sh
python3 -B execution/score_water_loss.py --out .tmp/disposable/check-loss
python3 -B execution/water_loss_diagnosis.py --out .tmp/disposable/check-loss
python3 -B execution/render_water_loss.py --folder .tmp/disposable/check-loss
python3 -B execution/water_loss_year.py replay --out .tmp/disposable/check-year
python3 -B -m unittest discover -s tests -p 'test_water*.py'
```

Compare scores.csv and summary.json for each year plus diagnosis.json and stages.svg for 2024. Inputs live under evidence/water-date, evidence/water-loss and evidence/water-loss-2025. The acquisition scripts and diagnosis --collect mode are unnecessary for replay. Full and interior rows share scenes.

Contains modified Copernicus Sentinel data (2024–2025) via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a). Reference grids adapted from [DEA Water Observations (Landsat)](https://knowledge.dea.ga.gov.au/data/product/dea-water-observations-landsat/), Geoscience Australia, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Nearest-neighbor reprojection of 30 m classes to 20 m, clear wet 128 and clear dry 0 only. This is agreement with a separate optical classifier. Field conditions remain unverified.
