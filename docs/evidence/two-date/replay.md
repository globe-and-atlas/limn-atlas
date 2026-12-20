---
generated_by: "OpenAI Codex (GPT-6)"
timestamp: "2026-12-20T16:58:03-06:00"
---

# Reproduce the two-date comparison

Use Python 3.13 with the [pinned replay packages](../../../requirements-replay.txt) from the repository root. The [compact study files](../../../evidence/two-date/) contain the samples, anonymous field memberships and a separate answer key. No network or credentials are needed for these commands.

```sh
python3 -B execution/two_date.py replay
python3 -B execution/two_date_score.py --out .tmp/disposable/two-date-replay
python3 -B execution/two_date_influence.py --out .tmp/disposable/two-date-replay
python3 -B -m unittest discover -s tests -p 'test_two_date.py'
```

The first command recomputes ten field scores from the sampled reflectances without reading the new crop codes. The second verifies the forecasts again, checks the answer digest and scores the same observations for each method. Compare `fields.csv`, `scores.csv`, `summary.json` and `comparisons.svg` in the output directory with the files here.

## Reading the records

The third command checks [influence.csv](influence.csv), added after the scores were opened. Each row describes deleting one field at a time within that site and recalculating the leading single-date method for each deletion. The columns beginning with `remaining_` instead delete the entire site and summarize the others. This calculation does not alter the declared decision rule.

- [Site roster](sites.json) records the study years, annual source URLs and digests, georeferencing, prior-site distances, sample counts and a commitment to the answer file. Each points file assigns row-major offsets on an 800 × 800 grid to zero-based indices into a list of pseudonymous fields. Coordinates still locate the parcels.
- [Scene audit](scenes.json) records attempted pass identifiers in order, quality scores, selected item identifiers, sampled data digests and checksums of the full grid captures. The six optical bands are stored in units of 1/10,000 reflectance. SCL stores scene classification. Scene eligibility is separate from the common field mask.
- [Masked forecasts](predictions.csv) preserve one row per starting field. A blank score means insufficient common coverage, including a missing date. For a missing date the intersection is empty. The candidate combines the earlier soil multiplier with later NDVI at each center **before** taking the field median. The second two-date control averages the two NDVIs at each center. [Exact formulas and rules](protocol.md).
- [Field counts](fields.csv) show the original and retained group sizes and both image dates. [Site scores](scores.csv) contain AUC values and paired differences. The prefix `vs_` means the candidate minus the named control. The column `leaders` includes tied single-date leaders. In [the summary](summary.json), `best_single` takes a maximum at each site before averaging and `best_fixed` maximizes the across-site means. These are different benchmarks.

## Rebuild from source

The offline replay begins at the sampled pixels. A source reconstruction also requires the upstream archives and catalog. Use a separate checkout at `9b539eb` with PyShp 2.3.1 and Shapely 2.1.2 in addition to the replay requirements. Put the [annual source ZIPs](sites.json) under `evidence/originals-q06-20261220/` except for 2021, which belongs under `evidence/originals-wheat-20261220/`. Verify the exact file digests. The 2022 URL uses a lowercase v.

For an isolated rerun, retain an untouched reference copy of the sealed roster and re-import into a separate empty output directory. Set `two_date_fields.OUT` and `two_date_fields.DATA` to fresh paths under the same repository's docs/evidence and evidence directories before calling `prepare(cache)` from a guarded Python entry point. The original path is protected against overwriting `sites.json`. Compare IDs, field membership, grid offsets and the answer digest if NPZ byte hashes differ across library versions.

With pystac-client 0.9.0 installed, use `python3 -B execution/two_date.py acquire --cache .tmp/disposable/two-date-source/scenes` from the completed study checkout for a separate raw image acquisition. Retrying the same command resumes missing captures. Check the pass sequence and band digests against the inventory. Upstream revisions can alter the search result. The freeze step refuses to overwrite a sealed inventory or operate with the answer file in the input directory.

## Credits

FINANCIÈRE AGRICOLE DU QUÉBEC. [Base de données des parcelles et productions agricoles déclarées](https://www.fadq.qc.ca/documents/donnees/base-de-donnees-des-parcelles-et-productions-agricoles-declarees/), BDPPAD v03, seasons 2019–2026, [Données Québec](https://www.donneesquebec.ca/recherche/dataset/base-de-donnees-des-parcelles-et-productions-agricoles-declarees-bdppad), retrieved 20 December 2026, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Limn Atlas selected single-production wheat records, aligned polygons to the sampling grid, sampled interiors, grouped codes by season and replaced source IDs. See the [source guide](https://www.fadq.qc.ca/fileadmin/geo4tb/BDPPAD/bdppad-v03-guide-utilisateur.pdf#page=3). Blank mixed-grain flags remain unknown. A declaration establishes neither emergence date nor crop condition at image time.

Contains modified Copernicus Sentinel data (2023–2026). Sentinel-2 Level-2A via [Earth Search](https://earth-search.aws.element84.com/v1/collections/sentinel-2-l2a), retrieved 20 December 2026. Limn Atlas mosaicked same-pass tiles, aligned bands to 20 m grids and summarized common field interiors. No mapped soil series enter this study.
