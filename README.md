# Limn Atlas

A browser-based viewer for the [Global Spectral Index Atlas](https://github.com/globe-and-atlas/remote-sensing-research) (GSIA) — a systematic registry of 91 proposed spectral indices across 12 environmental domains (wildfire, freshwater quality, marine & coastal, agriculture, mining, urban infrastructure, permafrost, tropical forest, dryland, wetland, hyperspectral-enabled detection, and cross-sensor fusion).

This is a **simplified viewer**, not a produced-water screening tool: each index entry navigates to a curated bookmark and renders true-color Sentinel-2 imagery for context. It does not implement or render per-index formula math — the formulas themselves live in the [Atlas registry](https://github.com/globe-and-atlas/remote-sensing-research) and its published preprint (ESS Open Archive DOI: [10.22541/essoar.15004217](https://doi.org/10.22541/essoar.15004217)).

## What it does

- Browses the 91-index GSIA catalog by domain, capability family, and method role (primary / variant / component / reference / research-model / retired)
- Live Sentinel-1 SAR and Sentinel-5P TROPOMI demonstrator overlays for indices that support them
- Renders true-color Sentinel-2 context imagery via Google Earth Engine for any catalog entry
- Cites its own evidence: each index links to `atlas-evidence.js` / `atlas-verification.js` trust and citation metadata rather than asserting unverified performance

## Running it

```bash
npm install
node server/gee_tile_server.mjs   # tile server on :4177
open atlas.html
```

Copy `config.example.js` to `config-v1.js` and fill in real credentials (never commit `config-v1.js`). The tile server needs Earth Engine service-account credentials — see `readServiceAccount()` in `server/gee_tile_server.mjs` for the accepted env vars.

## Tests

```bash
npm test
```

## Relationship to Limn

Limn (the produced-water screening tool this Atlas viewer was extracted from) and Limn Atlas are separate products with separate claims. Limn's produced-water work — including its formulas, validation studies, and negative results — is documented separately and is out of scope here.

## License

MIT — see `LICENSE`.
