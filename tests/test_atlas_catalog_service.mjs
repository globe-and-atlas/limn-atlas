import assert from 'node:assert/strict';
import { CatalogError, createCatalogService, parseCatalogRequest } from '../server/catalog_dates.mjs';

const validQuery = new URLSearchParams({
  collection: 'sentinel-2-l2a',
  bbox: '-95.7,29.7,-95.6,29.8',
  from: '2021-01-01',
  to: '2021-12-31',
});

assert.equal(parseCatalogRequest(validQuery).collection, 'sentinel-2-l2a');
for (const [field, value] of [
  ['collection', 'unsupported'],
  ['bbox', '0,0,0,0'],
  ['from', 'not-a-date'],
]) {
  const query = new URLSearchParams(validQuery);
  query.set(field, value);
  assert.throws(() => parseCatalogRequest(query), CatalogError, `${field} is rejected`);
}

const calls = [];
const service = createCatalogService({
  env: { CDSE_CLIENT_ID: 'test-id', CDSE_CLIENT_SECRET: 'test-secret' },
  fetchImpl: async (url, options) => {
    calls.push({ url, options });
    if (url.includes('/token')) {
      return new Response(JSON.stringify({ access_token: 'private-token', expires_in: 3600 }), { status: 200 });
    }
    const body = JSON.parse(options.body);
    const payload = body.next
      ? { features: [{ properties: { datetime: '2021-06-05T09:00:00Z' } }] }
      : { features: [{ properties: { datetime: '2021-06-01T09:00:00Z' } }], context: { next: 'page-2' } };
    return new Response(JSON.stringify(payload), { status: 200 });
  },
});

const result = await service(validQuery);
assert.deepEqual(result, {
  collection: 'sentinel-2-l2a',
  dates: ['2021-06-01', '2021-06-05'],
  complete: true,
});
assert.ok(!JSON.stringify(result).includes('private-token'));
assert.equal(calls.length, 3, 'one token call and two catalog pages');
assert.equal(JSON.parse(calls[2].options.body).next, 'page-2');
await service(validQuery);
assert.equal(calls.length, 3, 'identical catalog request uses cache');

const unconfigured = createCatalogService({ env: {}, fetchImpl: () => { throw new Error('must not fetch'); } });
await assert.rejects(unconfigured(validQuery), error => error instanceof CatalogError && error.status === 503);

console.log('Atlas first-party catalog service checks passed.');
