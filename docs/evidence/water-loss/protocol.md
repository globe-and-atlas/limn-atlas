---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-21T19:12:25-06:00"
---

# Forecast damage before removing Sentinel water

Freeze the 30 new squares in execution/water_loss.py locally before retrieval. Prior same-day scenes informed design only. Target southern Australian water in the cool season for a harder test, not a representative sample. Two UTC windows in 2024 (April through June, July through September). Use the [same-day rules](../water-date/protocol.md) for Landsat 8/9 catalog matching within one hour, candidate order, single-tile screening, reference coverage and classes. No substitutions. Seal imagery and decisions before retrieving DEA water masks.

The target is damage from applying unconditional correction, not an error in the original SCL. A case is a drop in recall of at least one percentage point on clear DEA wet pixels beyond the 40 m opposite-class buffer. Report severe losses of at least five points separately. Include a sensitivity check on the same pairs with shorelines included.

On valid Sentinel SCL water pixels, identify proposed removals (green no higher than either near infrared or shortwave infrared B11). Flag if at least 1% of SCL water would be removed more than 40 m from any nonwater or invalid pixel AND has green reflectance at most 0.005 and B11 at most 0.010. Use the Earth Search bands that the correction actually sees. Distance is Euclidean within the frame. No water means no flag. Compare to flagging 1% removed anywhere, 1% removed beyond 40 m without the darkness cuts, or 1% removed with green at the 0.0001 floor. Score each fraction continuously too.

Pool eligible scenes for warning counts. Report precision, recall, AUROC and false alarms. Resample whole sites 20,000 times with replacement in roster order, NumPy default_rng 20261221, percentile 95% intervals with undefined draws counted. Require at least five losses at three sites, 75% recall, 60% precision and lower AUROC bound above 0.5 to call prediction promising. Require a positive lower paired AUROC difference versus the simple removal fraction to claim incremental ranking value.

Compare unchanged SCL, unconditional correction, vetoing correction on flagged scenes, the same veto by removal fraction alone, and the previous warning-only method. Evaluate wet recall, dry false positives, balanced accuracy and passes as in the prior trial with dates averaged within sites, then sites weighted equally. Require a positive lower paired pass gain bound over SCL, no mean balanced accuracy loss and at most half a point mean wet recall loss with and without boundaries for a default change. Mask decisions use no Landsat water, coordinates or dates.
