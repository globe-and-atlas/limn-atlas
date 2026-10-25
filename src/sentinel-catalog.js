/* Scene dates are fetched through Atlas's first-party tile server. The browser
   never receives a CDSE access token or client secret. */

const CACHE_TTL_MS = 30 * 60 * 1000;
const cache = new Map();

export async function fetchValidSentinelDates(bbox, fromISO, toISO, collection = 'sentinel-2-l2a') {
    const from = fromISO.slice(0, 10);
    const to = toISO.slice(0, 10);
    const key = `${collection}|${bbox.map(value => value.toFixed(3)).join(',')}|${from}|${to}`;
    const cached = cache.get(key);
    if (cached && Date.now() - cached.fetchedAt < CACHE_TTL_MS) return cached.validDates;

    const query = new URLSearchParams({ collection, bbox: bbox.join(','), from, to });
    const response = await fetch(`/api/catalog/dates?${query}`, { credentials: 'same-origin' });
    if (!response.ok) throw new Error(`Scene catalog unavailable (HTTP ${response.status}).`);
    const data = await response.json();
    if (data.complete !== true || data.collection !== collection || !Array.isArray(data.dates)) {
        throw new Error('Scene catalog returned an incomplete response.');
    }
    const validDates = new Set(data.dates.filter(value => /^\d{4}-\d{2}-\d{2}$/.test(value)));
    if (cache.size >= 128) cache.delete(cache.keys().next().value);
    cache.set(key, { validDates, fetchedAt: Date.now() });
    return validDates;
}
