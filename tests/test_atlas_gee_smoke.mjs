import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import puppeteer from 'puppeteer-core';

const ROOT = path.resolve(import.meta.dirname, '..');
const TRANSPARENT_PNG = Buffer.from(
  'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==',
  'base64'
);
const CHROME_PATHS = [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Chromium.app/Contents/MacOS/Chromium',
];

let atlasGeeTileHits = 0;
let nonAtlasGeeTileHits = 0;
let catalogEnabled = false;
let holdNextCatalogResponse = false;
let heldCatalogResponse = null;
let resolveHeldCatalog;
const catalogCollections = [];
const renderedDates = [];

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

function createStaticServer() {
  return http.createServer((req, res) => {
    const requestUrl = new URL(req.url, 'http://127.0.0.1');
    const urlPath = decodeURIComponent(requestUrl.pathname);
    if (urlPath === '/api/config/public.js') {
      res.writeHead(200, { 'Content-Type': 'text/javascript' });
      res.end('window.CONFIG = Object.assign(window.CONFIG || {}, { IMAGE_PROVIDER: "gee", GEE_TILE_ENDPOINT: "/api/gee/tiles", ATLAS_GEE_TILE_ENDPOINT: "/api/gee/tiles" });');
      return;
    }

    if (urlPath === '/api/catalog/dates') {
      catalogCollections.push(requestUrl.searchParams.get('collection'));
      if (holdNextCatalogResponse) {
        holdNextCatalogResponse = false;
        heldCatalogResponse = res;
        resolveHeldCatalog?.();
        return;
      }
      if (!catalogEnabled) {
        res.writeHead(503, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'test catalog unavailable' }));
        return;
      }
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ collection: requestUrl.searchParams.get('collection'), dates: ['2018-10-10'], complete: true }));
      return;
    }

    if (urlPath.startsWith('/api/gee/tiles/')) {
      renderedDates.push(requestUrl.searchParams.get('date'));
      if (requestUrl.searchParams.get('app') === 'atlas') atlasGeeTileHits++;
      else nonAtlasGeeTileHits++;
      res.writeHead(200, { 'Content-Type': 'image/png' });
      res.end(TRANSPARENT_PNG);
      return;
    }

    const relativePath = urlPath === '/' ? 'atlas.html' : urlPath.slice(1);
    const filePath = path.normalize(path.join(ROOT, relativePath));
    if (!filePath.startsWith(ROOT) || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
      res.writeHead(404, { 'Content-Type': 'text/plain' });
      res.end('Not found');
      return;
    }

    res.writeHead(200, { 'Content-Type': contentType(filePath) });
    fs.createReadStream(filePath).pipe(res);
  });
}

async function listen(server) {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  return server.address().port;
}

const executablePath = CHROME_PATHS.find(candidate => fs.existsSync(candidate));
if (!executablePath) {
  throw new Error(`No Chrome/Chromium executable found. Checked: ${CHROME_PATHS.join(', ')}`);
}

const server = createStaticServer();
const port = await listen(server);
const browser = await puppeteer.launch({
  executablePath,
  headless: true,
  args: ['--no-sandbox', '--disable-setuid-sandbox'],
});

try {
  const page = await browser.newPage();
  const pageErrors = [];
  const sentinelRequests = [];
  page.on('pageerror', err => pageErrors.push(err.toString()));
  page.on('request', req => {
    const url = req.url();
    if (url.includes('sh.dataspace.copernicus.eu')) sentinelRequests.push(url);
  });

  await page.goto(`http://127.0.0.1:${port}/atlas.html`, { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => document.querySelector('.atlas-btn.active') && document.getElementById('atlas-map')?._leaflet_id, { timeout: 15000 });
  await page.waitForFunction(
    () => document.getElementById('atlas-date-availability')?.textContent.includes('No catalog scenes confirmed'),
    { timeout: 10000 },
  );
  const dateFallback = await page.evaluate(() => ({
    marked: Array.from(document.querySelectorAll('#date-input option')).some(option => option.textContent.includes('[S]')),
    optionCount: document.querySelectorAll('#date-input option').length,
    label: document.querySelector('label[for="date-input"]')?.textContent.trim(),
    opacityLabel: document.querySelector('label[for="opacity-slider"]')?.textContent.trim(),
    cloudLabel: document.querySelector('label[for="maxcc-slider"]')?.textContent.trim(),
  }));
  if (dateFallback.marked || dateFallback.optionCount < 1 || dateFallback.label !== 'Date'
    || dateFallback.opacityLabel !== 'Opacity' || dateFallback.cloudLabel !== 'Cloud') {
    throw new Error(`Unverified Atlas dates must remain usable without scene markers: ${JSON.stringify(dateFallback)}`);
  }
  const sensorNote = await page.$eval('#sensor-note', element => element.textContent);
  if (!sensorNote.includes('True Color context only')) {
    throw new Error(`Default GEE mode must identify context imagery: ${sensorNote}`);
  }
  const landmarks = await page.evaluate(() => ({
    mainCount: document.querySelectorAll('main').length,
    headingCount: document.querySelectorAll('h1').length,
    skipTarget: document.querySelector('.skip-link')?.getAttribute('href'),
  }));
  if (landmarks.mainCount !== 1 || landmarks.headingCount !== 1 || landmarks.skipTarget !== '#atlas-map-area') {
    throw new Error(`Atlas landmarks or skip link are incomplete: ${JSON.stringify(landmarks)}`);
  }
  await page.click('#about-btn');
  const dialogFocus = await page.evaluate(() => document.activeElement?.id);
  if (dialogFocus !== 'about-close') throw new Error(`About dialog did not receive focus: ${dialogFocus}`);
  await page.keyboard.press('Tab');
  const trappedFocus = await page.evaluate(() => document.activeElement?.id);
  if (trappedFocus !== 'about-close') throw new Error(`About dialog did not contain focus: ${trappedFocus}`);
  await page.keyboard.press('Escape');
  const returnedFocus = await page.evaluate(() => document.activeElement?.id);
  if (returnedFocus !== 'about-btn') throw new Error(`About dialog did not return focus: ${returnedFocus}`);
  await page.evaluate(() => { window.location.hash = '#date=2021-07-01'; });
  await page.waitForFunction(() => document.getElementById('date-input')?.value === '2021-07-01', { timeout: 5000 });
  catalogEnabled = true;
  await page.evaluate(() => document.querySelector('.atlas-btn[data-key="fcli"]').click());
  await page.waitForFunction(
    () => document.getElementById('date-input')?.value === '2018-10-10'
      && document.getElementById('atlas-date-availability')?.textContent.includes('S2 catalog dates'),
    { timeout: 10000 },
  );
  await page.waitForFunction(() => Array.from(document.querySelectorAll('#date-input option')).every(option => option.textContent.includes('[S]')), { timeout: 5000 });
  await new Promise(resolve => setTimeout(resolve, 500));
  if (!renderedDates.includes('2018-10-10') || !catalogCollections.includes('sentinel-2-l2a')) {
    throw new Error(`Catalog snap did not update GEE rendering: ${JSON.stringify({ renderedDates, catalogCollections })}`);
  }

  const catalogHeld = new Promise(resolve => { resolveHeldCatalog = resolve; });
  holdNextCatalogResponse = true;
  await page.evaluate(() => {
    document.querySelector('[data-sidebar-mode="domains"]').click();
    document.querySelector('[data-key="smpdi"]').click();
  });
  await Promise.race([
    catalogHeld,
    new Promise((_, reject) => setTimeout(() => reject(new Error('Timed out waiting for held catalog response.')), 5000)),
  ]);
  await page.evaluate(() => document.querySelector('[data-key="fcli"]').click());
  heldCatalogResponse.writeHead(200, { 'Content-Type': 'application/json' });
  heldCatalogResponse.end(JSON.stringify({ collection: 'sentinel-2-l2a', dates: ['2022-07-02'], complete: true }));
  await new Promise(resolve => setTimeout(resolve, 150));
  const staleProbeState = await page.evaluate(() => ({
    date: document.getElementById('date-input').value,
    verified: Array.from(document.querySelectorAll('#date-input option')).some(option => option.textContent.includes('[S]')),
  }));
  if (staleProbeState.date !== '2018-10-15' || staleProbeState.verified) {
    throw new Error(`Stale catalog response changed a newly selected bookmark: ${JSON.stringify(staleProbeState)}`);
  }
  await new Promise(resolve => setTimeout(resolve, 1000));

  const renamedRecord = await page.evaluate(() => {
    const search = document.getElementById('idx-search');
    search.value = 'Cover Crop Termination Timing Index';
    search.dispatchEvent(new Event('input', { bubbles: true }));
    const record = document.querySelector('[data-key="cctti"]');
    const foundByAlias = record?.style.display !== 'none' && Boolean(record);
    record?.click();
    const alias = document.getElementById('info-v3-name');
    return {
      foundByAlias,
      title: document.getElementById('info-name').textContent,
      alias: alias.hidden ? '' : alias.textContent,
    };
  });
  if (!renamedRecord.foundByAlias
    || renamedRecord.title !== 'Single-Scene Cover Greenness and Bare-Soil Contrast'
    || !renamedRecord.alias.includes('Cover Crop Termination Timing Index')) {
    throw new Error(`V3 alias is missing from search or the selected record: ${JSON.stringify(renamedRecord)}`);
  }

  if (pageErrors.length) {
    throw new Error(`Atlas smoke saw page errors: ${pageErrors.join(' | ')}`);
  }
  if (sentinelRequests.length) {
    throw new Error(`Atlas made Sentinel Hub requests under GEE default: ${sentinelRequests.slice(0, 3).join(' | ')}`);
  }
  if (atlasGeeTileHits < 1) {
    throw new Error('Atlas did not request any GEE tiles with app=atlas.');
  }
  if (nonAtlasGeeTileHits > 0) {
    throw new Error(`Atlas made ${nonAtlasGeeTileHits} GEE tile requests without app=atlas.`);
  }
} finally {
  await browser.close();
  await new Promise(resolve => server.close(resolve));
}

console.log(`Atlas GEE smoke OK (${atlasGeeTileHits} tile requests)`);
