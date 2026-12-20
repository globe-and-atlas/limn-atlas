import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import test from 'node:test';

const docs = resolve(import.meta.dirname, '../docs');
const read = file => JSON.parse(readFileSync(resolve(docs, file), 'utf8'));

test('each scored or demonstrated gallery record has one rival comparison', () => {
  const records = read('rivals.json');
  const gallery = read('gallery.json').filter(record => record.evidenceLevel !== 'experimental');
  assert.deepEqual(records.map(r => r.key), gallery.map(r => r.key));
  for (const [i, record] of records.entries()) {
    assert.equal(record.implementedFormula, gallery[i].implementedFormula, record.key);
    assert.ok(record.publishedCorrelation >= 0.93, `${record.key} matches its published overlay`);
    assert.ok(record.note, `${record.key} has a note`);
    for (const image of [record.trueColor, record.ours, ...record.rivals.map(r => r.image)]) {
      assert.equal(readFileSync(resolve(docs, image)).subarray(0, 4).toString('hex'), '89504e47', image);
    }
    for (const r of record.rivals) {
      assert.equal(r.verdict, r.matchPct >= 90 ? 'same' : r.matchPct >= 70 ? 'mostly' : 'different', record.key);
    }
    const reference = ['cctti', 'hsai', 'pcadi'].includes(record.key);
    assert.equal(Boolean(record.scores), record.evidenceLevel === 'cross-site' || reference, record.key);
    if (reference) {
      assert.equal(record.scores.rows.length, 3);
      assert.equal(record.scores.metric, 'AUC');
    }
  }
});
