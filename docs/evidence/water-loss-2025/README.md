---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T19:24:20-06:00"
---

# A separate year at the same 30 sites

After scoring 2024 we froze the [replication](protocol.md) in f31f9eb and sealed [predictions](predictions.json) in 1c182a8 before fetching [reference grids](references.json). Of 60 windows, 42 produced forecasts and 28 qualified at 19 sites. This tests new dates at known locations. See [methods, attribution and replay](../water-loss/README.md), [scores](scores.csv) and [site bootstrap intervals](summary.json).

The dark warning caught three severe interior losses, Port Davey (25.95 points), Macquarie Harbour (44.23) and Lake St Clair (44.05). It missed Macquarie Harbour on another date (4.15), Batemans Bay (1.71) and Tuggerah Lake (1.07). Their dark interior removal fractions of 0.79%, 0.46% and 0.89% fell below the frozen 1% cutoff.

The continuous score ranked the six harms above the 22 other pairs. The cutoff still caught only 50%, below the required 75%. The 95% site bootstrap recall interval spans 0–100% with 49 undefined draws of 20,000. Only three alarms were scored. The paired AUROC gain interval against removal anywhere was 0 to 0.214. The distance-only comparator caught six with two false alarms.

Withholding correction on dark warnings passed 21/28 versus 17/28 for SCL and 20/28 for unconditional correction. It met the interior policy criteria. With shores included it lost 0.59 points of mean wet recall versus SCL (96.61% versus 97.20%), exceeding the half-point allowance. Keep SCL as default.
