import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { ATLAS_INDICES } from '../src/atlas-indices.js';

test('README sensor counts match registry evalscript inputs', () => {
  const counts = { sentinel2: 0, sentinel5p: 0 };
  for (const { key, canRender, evalscript } of ATLAS_INDICES) {
    if (!canRender) continue;
    const inputs = evalscript.match(/\binput\s*:\s*\[([^\]]*)\]/)?.[1] ?? '';
    const optical = /\bB(?:0[1-9]|1[0-2]|8A)\b/.test(inputs);
    const aerosol = /\bAER_AI_340_380\b/.test(inputs);
    assert.notEqual(optical, aerosol, `Unclassified or mixed live sensor for ${key}`);
    counts[optical ? 'sentinel2' : 'sentinel5p']++;
  }
  const readme = readFileSync(new URL('../README.md', import.meta.url), 'utf8');
  const stated = readme.match(/Renders (\d+) Sentinel-2 overlays? and (\d+) Sentinel-5P overlays?/);
  assert.ok(stated, 'README must state its live overlay count for both sensors');
  assert.equal(Number(stated[1]), counts.sentinel2);
  assert.equal(Number(stated[2]), counts.sentinel5p);
});
