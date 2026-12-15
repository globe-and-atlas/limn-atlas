import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { existsSync, readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import test from 'node:test';

const root = resolve(import.meta.dirname, '..');
const git = (...args) => execFileSync('git', args, { cwd: root, encoding: 'utf8' });
const featured = ['bhdfsi', 'cduai', 'csrc', 'hsai', 'mepsi', 'pcei', 'cctti', 'tfidi', 'pcadi', 'ecaci', 'ttapi', 'kcdsi', 'peti', 'lfmpi', 'pdsdi', 'npdefi', 'wdacsi'];

test('source files contain no default WMS configuration instance URL', () => {
  const literalWmsInstance = /https?:\/\/[^\s'"`]+\/ogc\/wms\/[\w-]+(?=[\s'"`?\/]|$)/i;
  const files = git('ls-files', '--cached', '--others', '--exclude-standard', '-z').split('\0');
  const matches = [...new Set(files)].filter(file =>
    /\.(?:[cm]?js|py|html|json|css|sh|ts|md|example)$/.test(file)
    && existsSync(resolve(root, file))
    && literalWmsInstance.test(readFileSync(resolve(root, file), 'utf8'))
  );
  assert.deepEqual(matches, []);
});

test('gallery evalscript hashes match the registry at HEAD', async () => {
  const manifest = JSON.parse(readFileSync(resolve(root, 'docs/gallery.json'), 'utf8'));
  const moduleSource = git('show', 'HEAD:src/atlas-indices.js');
  const { ATLAS_INDICES } = await import(`data:text/javascript;base64,${Buffer.from(moduleSource).toString('base64')}`);
  assert.deepEqual(manifest.map(record => record.key), featured);
  for (const record of manifest) {
    const source = ATLAS_INDICES.find(index => index.key === record.key);
    assert.ok(source.canRender, record.key);
    assert.equal(record.implementedFormula, source.implementedFormula, record.key);
    assert.equal(record.evidenceLevel, source.evidenceLevel, record.key);
    assert.equal(record.evidenceNote, source.evidenceNote, record.key);
    assert.equal(record.evalscriptSha256, createHash('sha256').update(source.evalscript).digest('hex'), record.key);
    assert.ok(record.inferenceLimit);
    assert.equal(record.bbox.length, 4);
    if (record.images) {
      assert.ok(record.sceneId && record.acquisitionTimestamp && record.renderDate, record.key);
      assert.ok(Number.isFinite(record.cloudCover), record.key);
      assert.ok(record.catalogBboxCoveragePct >= 90 && record.catalogBboxCoveragePct <= 100, record.key);
      assert.ok(record.trueColorValidPct >= 90 && record.trueColorValidPct <= 100, record.key);
      for (const image of [record.images.overlay, record.images.trueColor]) {
        assert.match(image, /^img\/[\w-]+\.png$/);
        assert.equal(readFileSync(resolve(root, 'docs', image)).subarray(0, 8).toString('hex'), '89504e470d0a1a0a');
      }
    } else if (record.status === 'excluded') {
      assert.ok(record.skipReason, record.key);
      if (record.trueColorValidPct !== null) {
        assert.ok(record.sceneId && record.acquisitionTimestamp && record.renderDate, record.key);
        assert.ok(record.trueColorValidPct >= 0 && record.trueColorValidPct <= 100, record.key);
      }
    } else {
      assert.equal(record.acquisitionTimestamp, null, record.key);
      assert.equal(record.sceneId, null, record.key);
    }
  }
});
