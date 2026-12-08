import eeImport from '@google/earthengine';
import 'dotenv/config';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { CatalogError, createCatalogService } from './catalog_dates.mjs';

const ee = eeImport.default || eeImport;
const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, '..');
const PORT = Number(process.env.PORT || 4177);
const MAP_CACHE_TTL_MS = Number(process.env.GEE_MAP_CACHE_TTL_MS || 45 * 60 * 1000);
const TILE_CACHE_TTL_MS = Number(process.env.GEE_TILE_CACHE_TTL_MS || 10 * 60 * 1000);
const TILE_CACHE_MAX = Number(process.env.GEE_TILE_CACHE_MAX || 768);
const TILE_FETCH_MAX_CONCURRENT = Number(process.env.GEE_TILE_MAX_CONCURRENT || 2);
const TILE_FETCH_RETRIES = Number(process.env.GEE_TILE_RETRIES || 4);
const TILE_FETCH_RETRY_MS = Number(process.env.GEE_TILE_RETRY_MS || 1200);
const SINGLE_DATE_LOOKBACK_DAYS = Number(process.env.GEE_SINGLE_DATE_LOOKBACK_DAYS || 30);
const SINGLE_DATE_FORWARD_DAYS = Number(process.env.GEE_SINGLE_DATE_FORWARD_DAYS || 15);
const S2_COLLECTION = process.env.GEE_S2_COLLECTION || 'COPERNICUS/S2_SR_HARMONIZED';
const S2_BANDS = ['B02', 'B03', 'B04', 'B05', 'B06', 'B07', 'B08', 'B8A', 'B11', 'B12'];
const catalogDates = createCatalogService();

let eeReadyPromise = null;
const dynamicMapCache = new Map();
const tileResponseCache = new Map();
const inFlightTileResponses = new Map();
const tileFetchQueue = [];
let activeTileFetches = 0;

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

function cacheSetLru(cache, key, value, maxEntries) {
    if (cache.has(key)) cache.delete(key);
    cache.set(key, value);
    while (cache.size > maxEntries) {
        const oldestKey = cache.keys().next().value;
        cache.delete(oldestKey);
    }
}

function stableSearch(searchParams) {
    return Array.from(searchParams.entries())
        .filter(([key]) => key !== 'key')
        .sort(([a], [b]) => a.localeCompare(b))
        .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(value)}`)
        .join('&');
}

function tileRequestKey(urlPath, searchParams) {
    const query = stableSearch(searchParams);
    return query ? `${urlPath}?${query}` : urlPath;
}

async function withTileFetchSlot(fn) {
    if (activeTileFetches >= TILE_FETCH_MAX_CONCURRENT) {
        await new Promise(resolve => tileFetchQueue.push(resolve));
    }

    activeTileFetches++;
    try {
        return await fn();
    } finally {
        activeTileFetches--;
        const next = tileFetchQueue.shift();
        if (next) setImmediate(next);
    }
}

function retryDelay(resp, attempt) {
    const retryAfter = Number(resp.headers.get('retry-after') || 0);
    if (Number.isFinite(retryAfter) && retryAfter > 0) {
        return retryAfter * 1000;
    }
    return TILE_FETCH_RETRY_MS * Math.max(1, attempt + 1);
}

async function fetchGeeTileBytes(tileUrl) {
    return withTileFetchSlot(async () => {
        let lastTile = null;
        for (let attempt = 0; attempt <= TILE_FETCH_RETRIES; attempt++) {
            const tileResp = await fetch(tileUrl);
            const contentType = tileResp.headers.get('content-type') || 'image/png';
            const body = Buffer.from(await tileResp.arrayBuffer());
            lastTile = { status: tileResp.status, contentType, body };

            if (tileResp.status !== 429 || attempt === TILE_FETCH_RETRIES) {
                return lastTile;
            }

            await sleep(retryDelay(tileResp, attempt));
        }
        return lastTile;
    });
}

function contentType(filePath) {
    const ext = path.extname(filePath).toLowerCase();
    return {
        '.html': 'text/html',
        '.js': 'text/javascript',
        '.mjs': 'text/javascript',
        '.css': 'text/css',
        '.json': 'application/json',
        '.svg': 'image/svg+xml',
        '.png': 'image/png',
    }[ext] || 'application/octet-stream';
}

function normalizePrivateKey(rawKey) {
    return rawKey.replace(/\\n/g, '\n');
}

function envSafe(value) {
    return String(value || '').toUpperCase().replace(/[^A-Z0-9]/g, '_');
}

function mapNameFor(indexKey, appName) {
    const safeIndex = envSafe(indexKey);
    const safeApp = envSafe(appName);
    const candidates = [
        safeApp && safeIndex ? `GEE_MAP_NAME_${safeApp}_${safeIndex}` : '',
        safeIndex ? `GEE_MAP_NAME_${safeIndex}` : '',
        safeApp ? `GEE_MAP_NAME_${safeApp}` : '',
        'GEE_MAP_NAME'
    ].filter(Boolean);
    const envKey = candidates.find(key => process.env[key]);
    return envKey ? process.env[envKey] : '';
}

function readServiceAccount() {
    if (process.env.GEE_SERVICE_ACCOUNT_JSON) {
        return JSON.parse(process.env.GEE_SERVICE_ACCOUNT_JSON);
    }
    if (process.env.GEE_SERVICE_ACCOUNT_JSON_PATH) {
        return JSON.parse(fs.readFileSync(process.env.GEE_SERVICE_ACCOUNT_JSON_PATH, 'utf8'));
    }
    if (process.env.GEE_SERVICE_ACCOUNT_EMAIL && process.env.GEE_PRIVATE_KEY) {
        return {
            client_email: process.env.GEE_SERVICE_ACCOUNT_EMAIL,
            private_key: normalizePrivateKey(process.env.GEE_PRIVATE_KEY)
        };
    }
    throw new Error('Set GEE_SERVICE_ACCOUNT_JSON, GEE_SERVICE_ACCOUNT_JSON_PATH, or GEE_SERVICE_ACCOUNT_EMAIL + GEE_PRIVATE_KEY. Browser API keys alone cannot create Earth Engine maps.');
}

function ensureEarthEngine() {
    if (eeReadyPromise) return eeReadyPromise;

    eeReadyPromise = new Promise((resolve, reject) => {
        const project = process.env.GEE_PROJECT || process.env.GOOGLE_CLOUD_PROJECT;
        if (process.env.GEE_API_KEY) ee.data.setApiKey(process.env.GEE_API_KEY);
        if (project) ee.data.setProject(project);

        ee.data.authenticateViaPrivateKey(
            readServiceAccount(),
            () => {
                ee.initialize(
                    null,
                    null,
                    resolve,
                    reject,
                    null,
                    project || null
                );
            },
            reject
        );
    });

    return eeReadyPromise;
}

function parseTimeWindow(searchParams) {
    const time = searchParams.get('time');
    const date = searchParams.get('date') || new Date().toISOString().slice(0, 10);
    if (time && time.includes('/')) {
        const [start, end] = time.split('/');
        return { start, end };
    }
    const target = time || date;
    return {
        start: addDays(target, -SINGLE_DATE_LOOKBACK_DAYS),
        end: addDays(target, SINGLE_DATE_FORWARD_DAYS)
    };
}

function addDays(dateStr, days) {
    const date = new Date(`${dateStr}T00:00:00Z`);
    date.setUTCDate(date.getUTCDate() + days);
    return date.toISOString().slice(0, 10);
}

function getS2Image(searchParams) {
    const { start, end } = parseTimeWindow(searchParams);
    const maxcc = Number(searchParams.get('maxcc') || 90);
    const endExclusive = addDays(end, 1);

    const collection = ee.ImageCollection(S2_COLLECTION)
        .filterDate(start, endExclusive)
        .filter(ee.Filter.lte('CLOUDY_PIXEL_PERCENTAGE', maxcc))
        .map((image) => {
            const scl = image.select('SCL');
            const clearMask = scl.eq(4)
                .or(scl.eq(5))
                .or(scl.eq(6))
                .or(scl.eq(7));
            return image.updateMask(clearMask);
        });

    // A bare /10000 is correct HERE and only here: S2_SR_HARMONIZED already
    // shifts post-baseline-04.00 scenes back into the pre-04.00 DN range, so the
    // BOA_ADD_OFFSET is spent before we see the pixels.
    return collection
        .median()
        .select(['B2', 'B3', 'B4', 'B5', 'B6', 'B7', 'B8', 'B8A', 'B11', 'B12'], S2_BANDS)
        .divide(10000);
}

function trueColor(image) {
    return {
        image,
        vis: { bands: ['B04', 'B03', 'B02'], min: 0.02, max: 0.35, gamma: 1.15 }
    };
}

// The Atlas viewer always requests tiles with app=atlas. It is a "simplified
// viewer for the Global Spectral Index Atlas" (see src/atlas-app.js) that
// renders true-color imagery for every index and lets bookmarks/context do
// the explaining, rather than rendering a distinct formula per index. There
// is no other renderer wired into this server.
function buildIndexImage(searchParams) {
    return trueColor(getS2Image(searchParams));
}

function getMapId(eeImage, vis) {
    return new Promise((resolve, reject) => {
        eeImage.getMapId(vis || {}, (mapId, err) => {
            if (err) reject(new Error(String(err)));
            else resolve(mapId);
        });
    });
}

function cacheKey(searchParams) {
    const keys = ['app', 'index', 'time', 'date', 'maxcc'];
    return keys.map(key => `${key}=${searchParams.get(key) || ''}`).join('&');
}

async function getDynamicMap(searchParams) {
    await ensureEarthEngine();
    const key = cacheKey(searchParams);
    const cached = dynamicMapCache.get(key);
    if (cached && cached.expiresAt > Date.now()) return cached.mapId;

    const { image, vis } = buildIndexImage(searchParams);
    const mapId = await getMapId(image, vis);
    dynamicMapCache.set(key, { mapId, expiresAt: Date.now() + MAP_CACHE_TTL_MS });
    return mapId;
}

async function tileUrlFromPrecreatedMap(mapName, x, y, z) {
    await ensureEarthEngine();
    const mapId = { mapid: mapName };
    return ee.data.getTileUrl(mapId, Number(x), Number(y), Number(z));
}

async function handleGeeTile(req, res, urlPath, searchParams) {
    const match = urlPath.match(/^\/api\/gee\/tiles\/(\d+)\/(\d+)\/(\d+)$/);
    if (!match) {
        res.writeHead(404, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'Invalid Earth Engine tile URL.' }));
        return;
    }

    const [, z, x, y] = match;
    const indexKey = searchParams.get('index') || 'default';
    const appName = searchParams.get('app') || 'atlas';
    const requestKey = tileRequestKey(urlPath, searchParams);
    const cachedTile = tileResponseCache.get(requestKey);

    if (cachedTile && cachedTile.expiresAt > Date.now()) {
        res.writeHead(cachedTile.status, {
            'Content-Type': cachedTile.contentType,
            'Cache-Control': 'public, max-age=300',
            'X-Limn-Tile-Cache': 'hit'
        });
        res.end(cachedTile.body);
        return;
    }

    try {
        if (!inFlightTileResponses.has(requestKey)) {
            inFlightTileResponses.set(requestKey, (async () => {
                const precreatedMapName = mapNameFor(indexKey, appName);
                const tileUrl = precreatedMapName
                    ? await tileUrlFromPrecreatedMap(precreatedMapName, x, y, z)
                    : ee.data.getTileUrl(await getDynamicMap(searchParams), Number(x), Number(y), Number(z));
                const tile = await fetchGeeTileBytes(tileUrl);

                if (tile.status >= 200 && tile.status < 300) {
                    cacheSetLru(
                        tileResponseCache,
                        requestKey,
                        { ...tile, expiresAt: Date.now() + TILE_CACHE_TTL_MS },
                        TILE_CACHE_MAX
                    );
                }

                return tile;
            })().finally(() => {
                inFlightTileResponses.delete(requestKey);
            }));
        }

        const tile = await inFlightTileResponses.get(requestKey);
        res.writeHead(tile.status, {
            'Content-Type': tile.contentType,
            'Cache-Control': tile.status >= 200 && tile.status < 300 ? 'public, max-age=300' : 'no-store',
            'X-Limn-Tile-Cache': cachedTile ? 'hit' : 'miss'
        });
        res.end(tile.body);
    } catch (err) {
        const missingAuth = /GEE_SERVICE_ACCOUNT|Browser API keys alone|authentication/i.test(err.message);
        res.writeHead(missingAuth ? 501 : 500, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({
            error: missingAuth ? 'Earth Engine credentials are not configured.' : 'Earth Engine tile proxy failed.',
            detail: err.message
        }));
    }
}

function serveStatic(urlPath, res) {
    const relativePath = urlPath === '/' ? 'atlas.html' : urlPath.slice(1);
    const publicFile = relativePath === 'atlas.html'
        || relativePath === 'style.css'
        || /^src\/[a-z0-9_-]+\.js$/i.test(relativePath);
    if (!publicFile) {
        res.writeHead(404, { 'Content-Type': 'text/plain' });
        res.end('Not found');
        return;
    }
    const filePath = path.normalize(path.join(ROOT, relativePath));
    if (!filePath.startsWith(ROOT) || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
        res.writeHead(404, { 'Content-Type': 'text/plain' });
        res.end('Not found');
        return;
    }

    const type = contentType(filePath);
    const shouldRevalidate = /\.(html?|m?js|css)$/i.test(filePath);
    res.writeHead(200, {
        'Content-Type': type,
        'Cache-Control': shouldRevalidate ? 'no-store' : 'public, max-age=300'
    });
    fs.createReadStream(filePath).pipe(res);
}

const server = http.createServer(async (req, res) => {
    let requestUrl;
    let urlPath;
    try {
        requestUrl = new URL(req.url, `http://${req.headers.host || '127.0.0.1'}`);
        urlPath = decodeURIComponent(requestUrl.pathname);
    } catch {
        res.writeHead(400, { 'Content-Type': 'text/plain' });
        res.end('Invalid request URL');
        return;
    }

    if (urlPath.startsWith('/api/gee/tiles/')) {
        await handleGeeTile(req, res, urlPath, requestUrl.searchParams);
        return;
    }

    if (urlPath === '/api/config/public.js') {
        const publicConfig = {
            ATLAS_IMAGE_PROVIDER: 'gee',
            ATLAS_GEE_TILE_ENDPOINT: '/api/gee/tiles',
            ATLAS_WMS_SOURCE: 'configured',
            ATLAS_WMS_LAYER: process.env.ATLAS_WMS_LAYER || 'SENTINEL-2-L2A',
            SH_WMS_URL: (process.env.SH_WMS_URL || process.env.ATLAS_WMS_URL || '').trim(),
            ATLAS_VIEWER_WMS_URL: process.env.ATLAS_VIEWER_WMS_URL || '',
            ATLAS_SENTINEL_MIN_ZOOM: Number(process.env.ATLAS_SENTINEL_MIN_ZOOM || 14),
        };
        res.writeHead(200, { 'Content-Type': 'text/javascript', 'Cache-Control': 'no-store' });
        res.end(`window.CONFIG = ${JSON.stringify(publicConfig).replaceAll('<', '\\u003c')};`);
        return;
    }

    if (urlPath === '/api/catalog/dates') {
        try {
            const result = await catalogDates(requestUrl.searchParams);
            res.writeHead(200, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });
            res.end(JSON.stringify(result));
        } catch (error) {
            const status = error instanceof CatalogError ? error.status : 500;
            res.writeHead(status, { 'Content-Type': 'application/json', 'Cache-Control': 'no-store' });
            res.end(JSON.stringify({ error: error instanceof CatalogError ? error.message : 'Catalog request failed.' }));
        }
        return;
    }

    serveStatic(urlPath, res);
});

server.listen(PORT, '127.0.0.1', () => {
    console.log(`Limn Atlas tile server listening at http://127.0.0.1:${PORT}`);
});
