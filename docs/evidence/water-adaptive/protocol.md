---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T10:58:30-06:00"
---

# Adaptive water test

Freeze locally before retrieval. Use the ten new centers in water_adaptive.py, one 10 km square per center, four 2021 quarters and unchanged [seasonal acquisition and eligibility rules](../water-seasons/protocol.md). No replacements. Retain eligible quarters. Score Puno W06-Q1 separately as a known case. Use original fixed NDWI, MNDWI and WRI. Estimate Otsu thresholds from every valid pixel (SCL 4/5/6 and six positive bands) before applying reference masks. For NDWI and MNDWI independently maximize between-class variance at 512 equal-width bins on [−1,1], first maximizing split, strict greater than upper bin edge, fallback zero for constant bin. Also test NDWI > 0 OR (NDWI > Otsu AND MNDWI > 0) as a guarded recovery. Compare simple fixed NDWI OR MNDWI to isolate the adaptive contribution.

Primary comparison is Otsu NDWI minus fixed NDWI on balanced accuracy (mean of mapped water recall and land specificity). Report recall and land false positives. Average quarters within sites then sites equally. Require at least six sites, positive lower 95% paired whole-site percentile bound (20,000 samples, NumPy default_rng 20261221), positive gain dropping each site, and mean false alarm increase at most 0.5 percentage points to recommend switching. Other comparisons exploratory.

Define a severe miss as fixed NDWI recall below 50%. Rescue requires recall at least 90% and land false positives at most 1%. Report new failures as well. These are study choices, not operational guarantees. No same-day claims.
