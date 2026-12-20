---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T16:19:08-06:00"
---

# Replaying the Q06 field study

This is a local, noncommercial research analysis. Start at the repository root with Python 3.13 and [the replay dependencies](../../../requirements-replay.txt). No live catalog or credentials are needed for the commands below.

```sh
python3 -B execution/q06_predict.py replay
python3 -B execution/q06_score.py --out .tmp/disposable/q06-replay
python3 -B execution/q06_wins.py --out .tmp/disposable/q06-replay
python3 -B -m unittest discover -s tests -p 'test_q06.py'
```

The first command checks the [masked forecasts](predictions.csv) against the packed band arrays without opening the annual answers. The scoring command verifies these forecasts and the separate April predictions, checks the answer digests and compares the three 2021 observations with the earlier results. Compare `scores.csv`, `retention.csv`, `series.csv`, `pairs.csv`, `april-coverage.csv`, `summary.json` and `timeline.svg` with the copies here.

The third command reproduces two exploratory tables added after seeing the scores. Compare `headroom.csv` and `overlap.csv` with their copies here. The first counts how many additional correct pairs NDVI could have gained, allowing half credit for ties. The second intersects original parcel interior grids on winning dates. A parcel is involved if it belongs to a pair where the simplified score improves on NDVI. This is a spatial check using the original interior of each eligible parcel, independent of subsequent date-specific center loss.

## What to check

- [Fields](fields.json) records declaration archive hashes, roster sizes and separate answer hashes. The [compact files](../../../evidence/q06/) use row-major offsets on a north-up 800 × 800 grid in EPSG:32619. The field index refers to a pseudonymous ID and an optional mapped soil series. Georeferencing can identify locations. Keys apply to one season only.
- [Pass history](scenes.json) retains the attempted passes in order, coverage, frame quality, item IDs and digests. The six optical bands are stored at their original 1/10,000 precision. Scene classification is an integer. The [additional April check](april.json) preserves classification values at wheat centers for rejected passes separately. Its alternate observations never replace entries in the original tables.
- [Scores](scores.csv) gives median-based parcel AUCs per year and window. An AUC is the share of winter–spring field pairs ranked winter higher, with half credit for equality. Group averages in `spring_veg` and `winter_veg` give each field the same weight. The positive bare soil index is the amount subtracted from the multiplier. See the [exact equations](../cctti-rivals/protocol.md), including the 0.001 stabilizer.
- [Matched dates](pairs.csv) compares the same fields within each season. The fixed calculation applies a prior date's pixel-level multiplier to the second date's NDVI **before** finding field medians. The column `changing_penalty` subtracts that fixed AUC from the actual second-date AUC. A difference identifies an effect of replacing optical measurements in the formula. It does not identify a physical cause.
- [Series comparisons](series.csv) partitions pairs into same, different and unknown. Counts refer to pairs and the distinct fields contributing on each side. Rows named `same_CODE` restrict both sides to a series. Rows named `spring_CODE` restrict spring fields to that series and include winter fields with a mapped series. These additional rows overlap. Never sum them together. Unknown or sparse groups do not support a soil-specific interpretation.

## Original inputs

[La Financière agricole du Québec (FADQ), Base de données des parcelles et productions agricoles déclarées](https://www.fadq.qc.ca/documents/donnees/base-de-donnees-des-parcelles-et-productions-agricoles-declarees/), version 03, 2019–2026, [Données Québec](https://www.donneesquebec.ca/recherche/dataset/base-de-donnees-des-parcelles-et-productions-agricoles-declarees-bdppad), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Limn Atlas selected single-production parcels, reprojected their geometries, sampled interiors, replaced IDs and grouped declared production codes by season. See [the guide](https://www.fadq.qc.ca/fileadmin/geo4tb/BDPPAD/bdppad-v03-guide-utilisateur.pdf#page=3) for coverage and changes between releases. Annual declarations do not certify parcel-level inspection or document emergence.

Contains modified Copernicus Sentinel data (2019–2026). Sentinel-2 Level-2A came through [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a). Limn Atlas mosaicked tiles from the same pass, aligned to 20 m, sampled interior centers and computed parcel summaries. River pixels, snow, clouds, shadows, residue, management and moisture can confound these indicators. A vegetation classification does not distinguish wheat from other plants.

[Couverture pédologique de la province du Québec](https://irda.qc.ca/fr/outils/donnees-pedologiques-sols/donnees-pedologiques/cartes-pedologiques-quebec-irda/), feuillets [21L12201](https://irdawebsiterefontesa.blob.core.windows.net/umbraco-prod/media/6422/pedo_21l12201.zip) et [21L13101](https://irdawebsiterefontesa.blob.core.windows.net/umbraco-prod/media/6425/pedo_21l13101.zip), 1:20 000, produite par AAC, MAPAQ et IRDA, distribuée par l’IRDA. [IRDA guide, pp. 12–13](https://irda.qc.ca/media/kd2gfs4w/irda-donneesgeospatialescouverturepedologiquequebec-guide-mars2026.pdf#page=12). The maps and adapted series data are **[CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/)**. Limn Atlas linked polygon series to parcel samples. This restriction applies to soil-derived content including the series in point rosters and forecast files. No endorsement is implied. Sources accessed 20 December 2026.

Use the dominant mapped component, CANSIS1. Ignore missing, ZZZ, ILE and ALL codes, polygon edges and overlaps. Assign a series only where more than half the original parcel centers map to the same known series. Mixed map units can include additional soils. These are historical mapped classes, without field-level texture, moisture, soil exposure or management measurements on the satellite date.

## Reacquiring source data

Use a separate research checkout for this step. It needs PyShp 2.3.1, Shapely 2.1.2 and pystac-client 0.9.0. Full source files are excluded from Git. The annual and image programs reuse the original 2021 archive and Q06 frame files from `evidence/originals-wheat-20261220/`. See [the 2021 source replay](../wheat-blind/replay.md). The compact replay above requires no such files.

1. Use `execution/q06_fields.py retrieve` to fetch the other years. Add the two IRDA archives under the cache's `soil/` subdirectory with the filenames in [q06_soil.py](../../../execution/q06_soil.py). Verify the SHA-256 digests before rebuilding any roster. Source revisions can change geometry and labels.
2. The `prepare` action reconstructs field membership and annual keys. It refuses to replace the sealed study. For a new research run use isolated output paths. Keep answer files separate until the predictions are committed.
3. Use `execution/q06_images.py` to retrieve the other years' scenes. Run `execution/q06_april.py` after both the roster and search steps to inspect April gaps. Supply `--cache` with the same task-specific directory for these commands. The respective sealing commands are `execution/q06_predict.py freeze` and `execution/q06_april.py --freeze`, invoked with `python3 -B`. A fresh catalog may differ from the archived record. Compare pass metadata, field memberships and array contents before treating a new acquisition as equivalent.
