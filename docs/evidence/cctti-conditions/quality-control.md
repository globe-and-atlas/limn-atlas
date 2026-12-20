---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T12:29:10-06:00"
---

# Additional checks after predictions

These checks were chosen after freezing the decisions in a04444c. The first 24 class previews and counts were available. No test AUCs had been computed. Neither check changes the primary analysis or any prediction.

1. Compare changes in the condition share with changes in the paired AUC difference between 2020 and 2021 at locations with two eligible years. Report Spearman rank correlation, the number moving in the same direction and the number that switch sides of the cutoff. This diagnoses whether variation within places resembles the across-place pattern.
2. The 24 April 2020 Bucyrus, Ohio, preview shows extensive bright cloud-like streaks. The frame passed the preset screen with 90.47% SCL 4/5/6. Of the sampled land satisfying the prediction mask, 44.02% has B02 reflectance above 0.20, versus a maximum of 1.43% in the other 47 frames. That brightness measure is a warning, not an accepted cloud classifier. Keep the frame in the frozen test. Repeat the contrast and decision comparisons omitting only that one observation to show sensitivity.
