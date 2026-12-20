import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import test from 'node:test';
import { ATLAS_DOMAINS, ATLAS_INDICES } from '../src/atlas-indices.js';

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

test('public registry totals and domain counts agree with the live data', () => {
  const read = path => readFileSync(new URL(`../${path}`, import.meta.url), 'utf8');
  const readme = read('README.md');
  const gallery = read('docs/index.html');
  const live = ATLAS_INDICES.filter(i => i.canRender);
  const total = ATLAS_INDICES.length;
  assert.ok(readme.includes(`${live.length} of the ${total} records`));
  assert.ok(readme.includes(`| **Total** | **${total}** | **${live.length}** |`));
  assert.ok(readme.includes(`Must report ${live.length} audited`));
  for (const { id, label } of ATLAS_DOMAINS) {
    const records = ATLAS_INDICES.filter(i => i.domain === id);
    assert.ok(readme.includes(`| ${label} | ${records.length} | ${records.filter(i => i.canRender).length} |`), id);
  }
  assert.ok(gallery.includes(`data-live-records="${live.length}">${total} records, ${live.length} live`));
  assert.doesNotMatch(gallery + readme, /nothing (has been )?measured/i);
  assert.ok(read('docs/failed.html').includes(`${JSON.parse(read('docs/failed.json')).length} withdrawals`));
});
