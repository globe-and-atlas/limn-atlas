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
const types = { '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg':'image/jpeg' };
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
  for(const width of [1280,390]){
    const page=await browser.newPage();
    const errors=[];
    page.on('pageerror',e=>errors.push(e.message));
    page.on('response',r=>{if(r.status()>=400) errors.push(r.url())});
    await page.setViewport({width,height:940});
    const base='http://127.0.0.1:'+server.address().port;
    await page.goto(base+'/index.html',{waitUntil:'networkidle0'});
    assert.equal((await page.$$('#gallery article')).length,15);
    assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
    await page.click('.levels summary');
    assert.ok(await page.$('details[open].levels'));
    await Promise.all([page.waitForNavigation(),page.click('.levels a[href="./water.html"]')]);
    assert.match(await page.$eval('#default',e=>e.textContent),/supplied water mask/);
    await page.select('#goal','flood');
    await page.click('#puno');
    assert.match(await page.$eval('#scene',e=>e.selectedOptions[0].textContent),/Puno Bay.*Q1/);
    for(const [key,value] of [['NDWI','8.5%'],['MNDWI','91.8%']]){
      await page.click('[data-method="'+key+'"]');
      assert.equal(await page.$eval('#sceneRates [aria-pressed=true]',e=>e.textContent),key+' '+value);
      assert.ok((await page.$eval('#mask',e=>e.src)).endsWith('-'+key+'.png'));
    }
    await page.select('#period','all');
    const pick=()=>page.$eval('#summary h2',el=>el.textContent);
    const report=JSON.parse(await readFile(resolve(docs,'evidence/water-seasons/summary.json'),'utf8'));
    for(const priority of ['auc','hit','falseAlarm']){
      await page.select('#priority',priority);
      for(const period of ['all','Q1','Q2','Q3','Q4']){
        await page.select('#period',period);
        const record=report[priority];
        const means=period==='all'?record.means:record.quarters[period].means;
        const best=(priority==='falseAlarm'?Math.min:Math.max)(...means);
        assert.equal(await pick(),record.order[means.indexOf(best)]);
        assert.equal((await page.$$('#rows tr')).length,await page.$$eval('#scene option',a=>a.length));
        await page.evaluate(()=>Promise.all([...document.images].map(im=>im.decode())));
      }
    }
    await page.select('#priority','auc');
    await page.click('[data-period="all"]');
    await page.evaluate(()=>scrollTo(0,0));
    assert.ok(await page.evaluate(()=>document.body.scrollWidth<=innerWidth));
    if(shots) await page.screenshot({path:resolve(shots,width+'.png')});
    await page.select('#period','pilot');
    for(const [priority,key] of [['hit','WRI'],['falseAlarm','NDWI']]){
      await page.select('#priority',priority);
      assert.equal(await pick(),key);
    }
    assert.match(await page.$eval('#stability',el=>el.textContent),/2 of 3/);
    await page.select('#bands','limited');
    assert.equal((await page.$$('#ranking button:disabled')).length,2);
    await page.select('#bands','all');
    for(const key of ['NDWI','MNDWI','WRI']){
      await page.click('[data-key="'+key+'"]');
      for(const i of ['0','1','2']){
        await page.select('#scene',i);
        await page.evaluate(()=>Promise.all([...document.images].map(im=>im.decode())));
        assert.ok((await page.$eval('#mask',el=>el.src)).endsWith('mepsi-'+i+'-'+key+'.png'));
      }
      const script=await page.$eval('#script',el=>el.textContent);
      const [a,b]=await page.evaluate(source=>{
        const f=Function(source+'\nreturn evaluatePixel')();
        return [f({B03:.3,B04:.1,B08:.1,B11:.1})[0],f({B03:.1,B04:.1,B08:.3,B11:.3})[0]];
      },script);
      assert.deepEqual([a,b],[1,0]);
    }
    for(const goal of ['city','algae','flood','ice']){
      await page.select('#goal',goal);
      assert.equal(await page.$eval('#result',el=>el.hidden),true);
      await page.click('#unsupported button');
      assert.equal(await pick(),'NDWI');
    }
    await page.goto(new URL('../docs/water.html',import.meta.url).href);
    await page.click('#puno');
    await page.$eval('#mask',e=>e.decode());
    assert.match(await page.$eval('#mask',e=>e.src),/W06-Q1-NDWI.png$/);
    assert.deepEqual(errors,[]);
    console.log('Water guide passed',width);
    await page.close();
  }
}finally{
  await browser?.close();
  server.close();
}
