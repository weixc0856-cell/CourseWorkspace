// Offline acceptance check of the generated catalogue. No vendor demo execution.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require('playwright');

async function check() {
  const file = path.resolve(__dirname, '../../runtime/integration-checks/style-center/index.html');
  const browser = await chromium.launch({channel:'chrome', headless:true});
  try {
    const page = await browser.newPage({offline:true});
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('request', r => {if (/^https?:/.test(r.url())) errors.push(r.url())});
    await page.goto(pathToFileURL(file).href);
    const cards = page.locator('#cards article');
    assert.equal(await cards.count(), 133);
    assert.equal(new Set(await cards.locator('code').allTextContents()).size, 133);
    await page.selectOption('#state', '已批准');
    assert.equal(await cards.count(), 0);
    await page.click('#reset');
    await page.selectOption('#media','yes');
    const previews = await cards.count();
    if (previews) {
      assert.equal(previews,1);
      await page.click('#cards button:text("播放样片")');
      await page.waitForFunction(()=>document.querySelector('video').videoWidth===960,null,{timeout:5000});
      await page.click('#close');
    }
    await page.selectOption('#media','no');
    assert.equal(await cards.count(),133-previews);
    await page.click('#reset');
    await page.fill('#q','inflation-basket-shrink');
    assert.equal(await cards.count(),1);
    await page.click('#cards button:text("加入对照")');
    await page.fill('#q','finance-diorama-3d');
    await page.click('#cards button:text("加入对照")');
    assert.equal(await page.locator('#compare article').count(),2);
    await page.click('summary');
    await page.fill('#notes','review only');
    async function download(id) {
      const [d] = await Promise.all([page.waitForEvent('download'),page.click(id)]);
      return JSON.parse(fs.readFileSync(await d.path(),'utf8'));
    }
    const review = await download('#export');
    assert.equal(review.notes,'review only');
    assert.deepEqual(review.ids,['inflation-basket-shrink','finance-diorama-3d']);
    assert.equal((await download('#list')).items.length,1);
    await page.click('#reset');
    await page.selectOption('#group',{index:1});
    await page.selectOption('#ratio','16:9');
    assert.ok(await cards.count()>0 && await cards.count()<133);
    for(const width of [390,1440]){
      await page.setViewportSize({width,height:900});
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    }
    assert.deepEqual(errors,[]);
    console.log('Catalog OK: 133 unique candidates,',previews,'verified preview(s), offline filters, comparison and exports');
  } finally {await browser.close()}
}
check().catch(e=>{console.error(e);process.exitCode=1});
