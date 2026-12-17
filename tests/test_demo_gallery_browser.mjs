import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { existsSync } from 'node:fs';
import { mkdir, readFile } from 'node:fs/promises';
import { extname, resolve } from 'node:path';
import puppeteer from 'puppeteer-core';

const root = resolve(import.meta.dirname, '..');
const docs = resolve(root, 'docs');
const executablePath = [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Chromium.app/Contents/MacOS/Chromium',
].find(existsSync);
const mediaTypes = {
  '.html': 'text/html',
  '.js': 'text/javascript',
  '.json': 'application/json',
  '.css': 'text/css',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
};
const server = createServer(async (request, response) => {
  const pathname = new URL(request.url, 'http://localhost').pathname;
  if (!pathname.startsWith('/demo/')) {
    response.writeHead(404).end();
    return;
  }
  const file = resolve(docs, pathname.slice('/demo/'.length));
  try {
    assert.ok(file.startsWith(docs + '/'));
    const body = await readFile(file);
    response.writeHead(200, { 'Content-Type': mediaTypes[extname(file)] }).end(body);
  } catch {
    response.writeHead(404).end();
  }
});
await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
const base = `http://127.0.0.1:${server.address().port}/demo/`;
let browser;
try {
  browser = await puppeteer.launch({ executablePath, headless: true });
  const manifest = JSON.parse(await readFile(resolve(docs, 'gallery.json'), 'utf8'));
  const featured = manifest.filter(record => record.images);
  const acquisitionYears = [...new Set(featured.map(record => new Date(record.acquisitionTimestamp).getUTCFullYear()))].sort();
  const captureDir = process.argv.includes('--screenshots') ? resolve(root, '.tmp/demo_qc') : null;
  if (captureDir) await mkdir(captureDir, { recursive: true });
  for (const width of [1280, 390]) {
    const page = await browser.newPage();
    const requests = [];
    const errors = [];
    page.on('request', request => requests.push(request.url()));
    page.on('response', response => { if (response.status() >= 400) errors.push(response.url()); });
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
    await page.setViewport({ width, height: width === 390 ? 844 : 900 });
    await page.goto(`${base}index.html`, { waitUntil: 'networkidle0' });
    const view = await page.evaluate(() => ({
      width: document.documentElement.scrollWidth,
      text: document.body.innerText,
      cards: [...document.querySelectorAll('.card')].map(card => ({
        text: card.innerText,
        paired: card.querySelectorAll('figure').length === 2
          && card.querySelectorAll('figure')[0].offsetTop === card.querySelectorAll('figure')[1].offsetTop,
        loadedImages: [...card.querySelectorAll('img')].filter(image => image.complete && image.naturalWidth > 0).length,
      })),
    }));
    assert.equal(view.width, width, 'Horizontal overflow');
    assert.doesNotMatch(view.text, /detect|heat island|spill|toxic|confirmed|pollution map/i);
    assert.match(view.text, /91 records, 16 live, 0 independently validated\./);
    assert.ok(view.text.includes('1 live index is outside this gallery.'));
    assert.equal(view.cards.length, featured.length);
    if (featured.length) {
      assert.ok(view.text.includes(`Contains modified Copernicus Sentinel data ${acquisitionYears.join(', ')}, processed by Sentinel Hub.`));
    }
    for (const [index, record] of featured.entries()) {
      const card = view.cards[index];
      assert.ok(card.paired, record.key);
      assert.ok(card.text.includes(record.implementedFormula), record.key);
      assert.ok(card.text.includes(record.inferenceLimit), record.key);
      assert.ok(card.text.includes(record.evidenceNote), record.key);
      assert.equal(card.loadedImages, 2, record.key);
      assert.ok(card.text.includes(record.acquisitionTimestamp), record.key);
      assert.ok(card.text.includes(record.sceneId), record.key);
    }
    assert.ok(requests.includes(`${base}gallery.json`));
    assert.deepEqual(requests.filter(url => !url.startsWith(base)), []);
    assert.deepEqual(errors, []);
    console.log(`${width}px: ${requests.length} directory-local requests, zero page errors, no overflow`);
    if (captureDir) await page.screenshot({ path: resolve(captureDir, `gallery-${width}.png`), fullPage: true });
    await page.close();
  }
  const failed = JSON.parse(await readFile(resolve(docs, 'failed.json'), 'utf8')).filter(record => record.images);
  assert.equal(failed.length, 17, 'One frame for each withdrawn overlay');
  for (const width of [1280, 390]) {
    const page = await browser.newPage();
    const requests = [];
    const errors = [];
    page.on('request', request => requests.push(request.url()));
    page.on('response', response => { if (response.status() >= 400) errors.push(response.url()); });
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
    await page.setViewport({ width, height: width === 390 ? 844 : 900 });
    await page.goto(`${base}failed.html`, { waitUntil: 'networkidle0' });
    const view = await page.evaluate(() => ({
      width: document.documentElement.scrollWidth,
      text: document.body.innerText,
      galleryLink: Boolean(document.querySelector('nav a[href="./"]')),
      cards: [...document.querySelectorAll('.card')].map(card => ({
        text: card.innerText,
        loadedImages: [...card.querySelectorAll('img')].filter(image => image.complete && image.naturalWidth > 0).length,
      })),
    }));
    assert.equal(view.width, width, 'Horizontal overflow on the failed page');
    assert.ok(view.galleryLink, 'The failed page links to the gallery');
    assert.equal(view.cards.length, failed.length);
    for (const [index, record] of failed.entries()) {
      const card = view.cards[index];
      assert.ok(card.text.includes(record.retainedFormula), record.key);
      assert.ok(card.text.includes(record.frameLabel), record.key);
      assert.ok(card.text.includes(record.inferenceLimit), record.key);
      assert.ok(card.text.includes(record.sceneId), record.key);
      assert.equal(card.loadedImages, 2, record.key);
    }
    assert.ok(requests.includes(`${base}failed.json`));
    assert.deepEqual(requests.filter(url => !url.startsWith(base)), []);
    assert.deepEqual(errors, []);
    console.log(`failed page ${width}px: ${requests.length} directory-local requests, zero page errors, no overflow`);
    if (captureDir) await page.screenshot({ path: resolve(captureDir, `failed-${width}.png`), fullPage: true });
    await page.close();
  }
} finally {
  await browser?.close();
  await new Promise(resolve => server.close(resolve));
}
