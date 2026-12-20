---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T15:54:03-06:00"
---

# Reproduce the Québec field comparison

## Offline

From the repository root, use Python 3.13 with [the replay packages](../../../requirements-replay.txt). The first command needs no crop answers. The second command repeats that check before opening the key, joining fields and calculating rankings, uncertainty and a figure.

```sh
python3 -B execution/wheat_blind.py replay
python3 -B execution/wheat_score.py --out .tmp/disposable/wheat-blind-replay
python3 -B execution/wheat_sensitivity.py --out .tmp/disposable/wheat-blind-replay
python3 -B -m unittest discover -s tests -p 'test_wheat_blind.py'
```

Compare `scores.csv`, `fields.csv`, `summary.json`, `comparisons.svg` and `sensitivity.csv` in that output directory with the files here. The third command is an exploratory follow-up. It enumerates the winter and spring field pairs in each primary comparison and recalculates the AUC differences after removing each field in turn. A critical field is one whose removal prevents a win over all three standards. Counts of critical fields are blank for comparisons without a win.

The [protocol](protocol.md) and [site inventory](sites.json) identify the precommitted reference population. [Scene records](scenes.json) include attempted passes in order, their coverage and quality fractions, selected item identifiers and checksums. [Forecasts](predictions.csv) preserve the four field medians or an exclusion for each field on each acquired date. Missing images have no forecast rows.

The [derived inputs](../../../evidence/wheat-blind/) suffice to reproduce the field scores offline. The point rosters map zero-based row-major offsets on an 800 × 800 grid to zero-based field numbers and pseudonymous IDs. Each date file stores the six band values in 1/10,000 reflectance units and the classification at those same locations, in roster order. The separate `labels.json` maps IDs to the four declared crops. IDs are hashed for compactness. Coordinates still locate parcels. These files do not include client names or individual sowing dates.

## Rebuilding from sources

The offline replay starts at sampled band values and parcel memberships. Rechecking the original geometry or the choice of satellite images requires the upstream data. Use a separate checkout of the plan commit `17348b6` for the parcel step because the script writes point files and the site inventory.

1. Install PyShp 2.3.1 and Shapely 2.1.2 alongside the replay packages. Put the [2021 source ZIP](https://www.fadq.qc.ca/fileadmin/geo4tb/BDPPAD/BDPPAD_V03_2021.zip) in a new scratch directory as `BDPPAD_V03_2021.zip`. The importer checks the original archive digest before reading the NAD83 geometries and Windows-1252 text.
2. Run `python3 -B execution/wheat_fields.py --cache .tmp/disposable/wheat-source-check` with that directory. Compare the generated roster, ID membership, pixel offsets, counts and answer-file digest with [sites.json](sites.json). The answer file stays in that scratch directory. The sampling grid uses a nominal 30 m inward polygon buffer.
3. From the study checkout with pystac-client 0.9.0 installed, run `python3 -B execution/wheat_blind.py acquire --cache .tmp/disposable/wheat-scene-check`. Compare the selected passes and per-frame band digests with [scenes.json](scenes.json). A new catalog query can differ as products are reprocessed. Compare numeric arrays if NPZ compression differs across environments. The freeze command refuses to replace a sealed inventory.

## Attribution and limitations

FINANCIÈRE AGRICOLE DU QUÉBEC. [Base de données des parcelles et productions agricoles déclarées (BDPPAD)](https://www.donneesquebec.ca/recherche/dataset/base-de-donnees-des-parcelles-et-productions-agricoles-declarees-bdppad), Données Québec, 2021 season, version 03, retrieved 20 December 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Limn Atlas selected parcels, grouped season codes, reprojected and sampled field interiors and replaced source identifiers. See the [user guide, pp. 3–5](https://www.fadq.qc.ca/fileadmin/geo4tb/BDPPAD/bdppad-v03-guide-utilisateur.pdf#page=3) and [crop codes](https://www.fadq.qc.ca/fileadmin/fr/normes-procedures/assurance-recolte/cereales-mais-grain-proteagineuses-section-4-20.pdf#page=1). The declarations come from program clients. A declaration does not establish a field visit or the condition of the crop on an image date.

Contains modified Copernicus Sentinel data (2021), Sentinel-2 Level-2A via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a), retrieved 20 December 2026. Limn Atlas combined same-pass tiles, aligned bands to a 20 m grid and computed field summaries. The [formula definitions](../cctti-rivals/protocol.md) include the 0.001 stabilizer for the Atlas NDVI and bare-soil ratios. Only simplified CCTTI uses the soil penalty. The original CCTTI display threshold is absent throughout this study.
