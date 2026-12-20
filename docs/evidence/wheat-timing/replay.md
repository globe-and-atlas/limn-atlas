---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T17:17:26-06:00"
---

# Replaying the observation-date test

Use Python 3.13 and the repository's [pinned packages](../../../requirements-replay.txt) from the project root. No network, API key, external archive or map service is needed for this replay. Keep the earlier Q and T evidence tables in place.

```sh
python3 -B execution/wheat_timing.py replay
python3 -B execution/wheat_timing_score.py --out .tmp/disposable/timing-replay
python3 -B -m unittest discover -s tests -p 'test_wheat_timing.py'
```

The first command refits the target days from earlier results, validates the plan and inputs, selects the nearest images and recomputes the masked field scores. It never reads this trial's crop key. The second repeats those checks before checking the key against its original digest. Compare `fields.csv`, `scores.csv`, `summary.json` and `dates.svg` with the files here.

## What the files contain

- [Rules](protocol.md) and [roster](sites.json) give the geographic selection, declaration archive checksums, masked parcel sample digests and sealed answer digest.
- [Target days](forecast.json) record earlier [Q](../wheat-blind/scores.csv) and [T](../two-date/scores.csv) training scores, tied grid optima and the two fitted targets. Calendar offsets start at zero on April 1. The additional May 12 control is in the rules.
- [Daily temperatures](../../../evidence/wheat-timing/temperatures.json) store a Celsius list per site and year. The 2014–18 lists start April 1 and last 80 days. Other lists start March 1 and last 31 days. The log records site order and SHA-256 of the captured requests with decoded responses. The API received the site centers and America/Toronto timezone. Use the supplied daily values directly. Returned weather grid points were up to 9.7 km from test centers. The grid is a regional proxy. Historical reanalysis may have been revised or unavailable at decision time.
- [Scene inventory](scenes.json) includes the search history, selected tiles, missing windows and hashes of raw and sampled data. In the [compact samples](../../../evidence/wheat-timing/), pixels index the flattened 800 × 800 grid, fields index anonymous IDs, six reflectance bands are in units of 1/10,000 and SCL is the scene classification.
- [Image choices](choices.csv) use YYYYMMDD. `target`, `calendar` and `midpoint` are desired dates. `heat`, `first`, `fixed` and `may12` are available observations. `first` equals `fixed` by construction. [Predictions](predictions.csv) give one row per starting field. A blank score means a missing window or insufficient coverage. With fewer than two dates the comparison mask is empty.
- [Field counts](fields.csv) include exclusions. [Site scores](scores.csv) include qualified sites only. Each `vs_` column subtracts the control from the heat choice. Regret subtracts the chosen score from the best observed score. [Summary](summary.json) uses equal site weights. Random performance is the exact expectation for a uniform draw among available dates, averaged across sites. NDVI on the chosen date is a descriptive comparison.

The exploratory `omit_` columns check sensitivity to one field. For each qualified site keep the dates and mask unchanged. Omit one retained field at a time, rerank the available dates and count how often the original pick is exact or near best. The denominator is winter plus spring fields. Report the range of the resulting gaps. This check can reduce a group below ten and never alters eligibility or the recommendation. It was added after seeing incomplete date availability, before the crop-code join.

## Rebuilding upstream records

For the source archives use a separate copy of the checkout and fresh output folders. See the [earlier declaration import](../two-date/replay.md) for archive paths, version pins and filename case. Use the eight source checksums in the roster. In a guarded Python entry point, set `wheat_timing_fields.OUT` and `DATA` at fresh folders, then call `prepare(cache)`. Compare IDs, field assignments, year, grid, offsets and key digest. Geometry import requires PyShp 2.3.1 and Shapely 2.1.2.

For a new weather download, set `wheat_timing_weather.DATA` to an empty folder, then call `collect(cache)` with a fresh cache. Compare temperature arrays and grid locations. Request metadata such as generation time can differ. For image retrieval with pystac-client 0.9.0 run `python3 -B execution/wheat_timing.py acquire --cache .tmp/disposable/timing-source/scenes`. Resume using the same command on service failure. Check the pass sequence and array digests before assuming equivalence. Source revisions can affect both catalog and weather results. The original freeze refuses to replace a sealed inventory.

## Credits

FINANCIÈRE AGRICOLE DU QUÉBEC. [BDPPAD v03](https://www.fadq.qc.ca/documents/donnees/base-de-donnees-des-parcelles-et-productions-agricoles-declarees/), 2019–26, via [Données Québec](https://www.donneesquebec.ca/recherche/dataset/base-de-donnees-des-parcelles-et-productions-agricoles-declarees-bdppad), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Selected single-production declarations, anonymized identifiers, grouped crop codes and sampled field interiors. The [source guide](https://www.fadq.qc.ca/fileadmin/geo4tb/BDPPAD/bdppad-v03-guide-utilisateur.pdf#page=3) describes the crop fields. Blank mixed-grain flags remain unknown.

Contains modified Copernicus Sentinel data (2019, 2022–26), Sentinel-2 L2A via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a). Same-pass tiles mosaicked and bands aligned on 20 m grids.

[Open-Meteo, Zippenfenig (2023)](https://doi.org/10.5281/zenodo.7970649), [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api) under [CC BY 4.0](https://open-meteo.com/en/terms). [ERA5-Land, Muñoz Sabater (2019)](https://doi.org/10.24381/cds.e2161bac). Generated using Copernicus Climate Change Service Information. Daily means transformed into positive temperature sums and five-spring reference curves. Sources retrieved 20 December 2026. Limn Atlas is responsible for the analysis.
