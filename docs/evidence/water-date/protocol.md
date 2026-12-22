---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T18:55:35-06:00"
---

# Do water corrections hold against an independent satellite on the same date?

Freeze before any new-site retrieval. Use 24 new Australian 10 km squares in execution/water_date.py, first twelve coastal, next twelve inland. One pair per half of 2024, defined by Sentinel UTC date, no replacements. This changes both year and geography from the historical-map study. Same-day means the same Australian local date and at most 60 minutes between catalog sensing times (including across UTC midnight).

Search the center (±0.001 degrees) in Earth Search Sentinel-2 L2A and Digital Earth Australia ga_ls_wo_3 final Landsat 8/9 observations. Rank pairs by lower maximum catalog cloud percent, then lower sum, smaller time gap, earlier Sentinel time, then IDs. Missing cloud gets 100%. Use one tile, first pair with Sentinel coverage at least 99% and SCL 4/5/6 at least 80%. Keep those classes with six positive optical bands, unchanged 20 m grid. Never use Landsat water content to select images. Seal choices, SCL masks and warning decisions before retrieving water layers. Abort on unresolved transport errors.

Compare unmodified SCL class 6 with unconditional removal of SCL water where neither NDWI nor MNDWI exceeds zero, and removal only on the [frozen warning](../water-warning/protocol.md). No retuning. Use DEA clear wet 128 and clear dry 0, nearest neighbor to the Sentinel grid. Ignore every other code. Require at least half of the square jointly clear. Primary comparison uses the previous 40 m opposite-class buffer and at least 500 retained pixels per class. Report every exclusion. Repeat on the same eligible images with no buffer, and count clear wet versus dry pixels removed in the excluded edge strip.

Primary contrast is unconditional versus SCL, secondary conditional versus SCL and unconditional versus conditional. A pass requires at least 90% wet recall and at most 1% dry false positives. Report raw pass counts, gains, losses, mean rates, balanced accuracy and warning counts. Average dates within site then sites equally. Paired percentile intervals resample whole sites 20,000 times in roster order with NumPy default_rng(20261221). A correction earns support here with at least 12 eligible sites, positive lower 95% pass gain bound over SCL, no mean balanced accuracy loss, at most 0.5 percentage points mean recall loss and positive pass gain dropping each site. Check the same criteria without the buffer. No claim of field accuracy. Report harm to wet pixels even if aggregate scores improve.
