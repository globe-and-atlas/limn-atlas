const TOKEN_URL = 'https://identity.dataspace.copernicus.eu/auth/realms/CDSE/protocol/openid-connect/token';
const CATALOG_URL = 'https://sh.dataspace.copernicus.eu/api/v1/catalog/1.0.0/search';
const COLLECTIONS = new Set(['sentinel-2-l2a', 'sentinel-1-grd']);
const MAX_PAGES = 25;
const CACHE_MS = 30 * 60 * 1000;

export class CatalogError extends Error {
    constructor(message, status = 502) {
        super(message);
        this.status = status;
    }
}

export function parseCatalogRequest(params) {
    const collection = params.get('collection');
    if (!COLLECTIONS.has(collection)) throw new CatalogError('Unsupported collection.', 400);

    const bbox = String(params.get('bbox') || '').split(',').map(Number);
    if (bbox.length !== 4 || bbox.some(value => !Number.isFinite(value))) {
        throw new CatalogError('Invalid bbox.', 400);
    }
    const [west, south, east, north] = bbox;
    if (west < -180 || east > 180 || south < -90 || north > 90 || west >= east || south >= north) {
        throw new CatalogError('Invalid bbox.', 400);
    }

    const from = params.get('from') || '';
    const to = params.get('to') || '';
    const datePattern = /^\d{4}-\d{2}-\d{2}$/;
    if (!datePattern.test(from) || !datePattern.test(to) || from > to
        || Number.isNaN(Date.parse(`${from}T00:00:00Z`))
        || Number.isNaN(Date.parse(`${to}T00:00:00Z`))) {
        throw new CatalogError('Invalid date range.', 400);
    }
    return { collection, bbox, from, to };
}

export function createCatalogService({ env = process.env, fetchImpl = fetch, now = () => Date.now() } = {}) {
    let token = '';
    let tokenExpiresAt = 0;
    const cache = new Map();

    async function accessToken() {
        if (token && now() < tokenExpiresAt) return token;
        const clientId = env.CDSE_CLIENT_ID;
        const clientSecret = env.CDSE_CLIENT_SECRET;
        if (!clientId || !clientSecret) throw new CatalogError('Catalog credentials are not configured.', 503);

        let response;
        try {
            response = await fetchImpl(TOKEN_URL, {
                method: 'POST',
                headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
                body: new URLSearchParams({ client_id: clientId, client_secret: clientSecret, grant_type: 'client_credentials' }),
                signal: AbortSignal.timeout(15000),
            });
        } catch {
            throw new CatalogError('Catalog authentication is unavailable.');
        }
        if (!response.ok) throw new CatalogError('Catalog authentication failed.');
        const data = await response.json();
        if (!data.access_token) throw new CatalogError('Catalog authentication returned no token.');
        token = data.access_token;
        tokenExpiresAt = now() + Math.max(0, Number(data.expires_in || 0) - 60) * 1000;
        return token;
    }

    return async function catalogDates(query) {
        const { collection, bbox, from, to } = parseCatalogRequest(query);
        const cacheKey = `${collection}|${bbox.join(',')}|${from}|${to}`;
        const cached = cache.get(cacheKey);
        if (cached && cached.expiresAt > now()) return cached.result;

        const bearer = await accessToken();
        const dates = new Set();
        let next = null;
        let page = 0;
        do {
            const body = {
                collections: [collection],
                bbox,
                datetime: `${from}T00:00:00Z/${to}T23:59:59Z`,
                limit: 100,
            };
            if (next) body.next = next;
            let response;
            try {
                response = await fetchImpl(CATALOG_URL, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${bearer}` },
                    body: JSON.stringify(body),
                    signal: AbortSignal.timeout(20000),
                });
            } catch {
                throw new CatalogError('Catalog search is unavailable.');
            }
            if (!response.ok) throw new CatalogError('Catalog search failed.');
            const data = await response.json();
            for (const feature of data.features || []) {
                const date = String(feature?.properties?.datetime || '').slice(0, 10);
                if (/^\d{4}-\d{2}-\d{2}$/.test(date)) dates.add(date);
            }
            const nextLink = Array.isArray(data.links) ? data.links.find(link => link.rel === 'next') : null;
            next = data.context?.next ?? data.next ?? nextLink?.body?.next ?? null;
            page++;
        } while (next && page < MAX_PAGES);

        if (next) throw new CatalogError('Catalog pagination was incomplete.');
        const result = { collection, dates: [...dates].sort(), complete: true };
        if (cache.size >= 128) cache.delete(cache.keys().next().value);
        cache.set(cacheKey, { result, expiresAt: now() + CACHE_MS });
        return result;
    };
}
