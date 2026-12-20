import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { existsSync } from 'node:fs';
import { readFile } from 'node:fs/promises';
import { extname, resolve } from 'node:path';
import puppeteer from 'puppeteer-core';

const docs = resolve(import.meta.dirname, '../docs');
const executablePath = [
  '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  '/Applications/Chromium.app/Contents/MacOS/Chromium',
].find(existsSync);
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png' };
const server = createServer(async (request, response) => {
  const file = resolve(docs, '.' + new URL(request.url, 'http://localhost').pathname);
  try {
    assert.ok(file.startsWith(docs + '/'));
    response.writeHead(200, { 'Content-Type': types[extname(file)] }).end(await readFile(file));
  } catch {
    response.writeHead(404).end();
  }
});
await new Promise(done => server.listen(0, '127.0.0.1', done));
const shots = process.argv[2];
let browser;
try {
  browser = await puppeteer.launch({ executablePath, headless: true });
  const records = JSON.parse(await readFile(resolve(docs, 'rivals.json'), 'utf8'));
  for (const width of [1280, 390]) {
    const page = await browser.newPage();
    const errors = [];
    page.on('response', r => { if (r.status() >= 400) errors.push(r.url()); });
    page.on('pageerror', error => errors.push(error.message));
    page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    await page.setViewport({ width, height: 900 });
    await page.goto(`http://127.0.0.1:${server.address().port}/rivals.html`, { waitUntil: 'networkidle0' });
    const view = await page.evaluate(async () => {
      const images = [...document.querySelectorAll('#rivals img')];
      for (const image of images) image.loading = 'eager';
      await Promise.all(images.map(image => image.decode()));
      return {
        width: document.documentElement.scrollWidth,
        cards: document.querySelectorAll('#rivals .rival').length,
        rows: document.querySelectorAll('#summary tr').length - 1,
        hsai: document.querySelector('#hsai .details').innerText,
        cctti: document.querySelector('#cctti .details').innerText,
        pcadi: document.querySelector('#pcadi .details').innerText,
        images: images.length,
      };
    });
    assert.deepEqual(errors, []);
    assert.equal(view.width, width, `no sideways scroll at ${width}px`);
    assert.equal(view.cards, records.length);
    assert.equal(view.rows, records.length);
    assert.match(view.hsai, /HSAI ahead at 2/);
    assert.match(view.hsai, /check added after scoring, low NDVI/);
    assert.match(view.cctti, /NDVI ahead at 2 · 1 tied/);
    assert.match(view.pcadi, /Asphalt inconclusive/);
    assert.match(view.pcadi, /1 of 6 sites qualified/);
    assert.match(view.pcadi, /Las Vegas, Nevada\s+952\s+0\.572\s+0\.699/);
    assert.equal(view.images, records.reduce((n, r) => n + 2 + r.rivals.length, 0));
    if (shots) {
      await page.screenshot({ path: resolve(shots, `rivals-${width}-top.png`), clip: { x: 0, y: 0, width, height: 2400 }, captureBeyondViewport: true });
    }
    await page.goto(`http://127.0.0.1:${server.address().port}/evidence/components.html`, { waitUntil: 'load' });
    const plots = await page.evaluate(() => {
      const sites = document.querySelectorAll('details');
      sites.forEach(d => { d.open = true; });
      return [sites.length, document.querySelectorAll('output').length, document.documentElement.scrollWidth];
    });
    assert.deepEqual(plots, [29, 201, width]);
    assert.deepEqual(errors, []);
    await page.close();
  }
  console.log('rivals and component plots passed at 1280px and 390px');
} finally {
  await browser?.close();
  server.close();
}
