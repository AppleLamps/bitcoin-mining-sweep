/* Run against a local or public deployment with Playwright and Chromium. */
const assert = require('node:assert/strict');
const {chromium} = require('playwright');
const base = process.env.SITE_URL || 'http://127.0.0.1:8875/';
const archived = require('../docs/sweeps.json').records.length;
const total = Number(process.env.EXPECTED_ROWS || require('../docs/dormant-spends.json').records.length);
(async()=>{
 const browser = await chromium.launch({headless:true,executablePath:process.env.CHROMIUM || undefined});
 try {
  for (const width of [320,390,1280]) {
   const p = await browser.newPage({viewport:{width,height:800}});
   const reply = await p.goto(base);
   assert(reply.ok(),String(reply.status()));
   assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth),false,`overflow at ${width}px`);
   assert.equal(await p.locator('#rows tr:visible').count(),total);
   await p.locator('#filter').fill('7978d946bef173f16c2ed9ed842b2be07b2420401a4011bc198240d19d8a3a00');
   const matches = p.locator('#rows tr:visible');
   assert.equal(await matches.count(),5);
   assert.deepEqual(await matches.locator('td:nth-child(3)').allTextContents(),Array(5).fill('1.00'));
   await p.locator('#filter').fill('not-a-tx');
   assert.equal(await p.locator('#rows tr:visible').count(),0);
   await p.locator('#filter').clear();
   assert.equal(await p.locator('#rows tr:visible').count(),total);
   await p.locator('#group').selectOption('History checked');
   assert.equal(await p.locator('#rows tr:visible').count(),total-archived);
   await p.locator('#group').selectOption('');
   await p.locator('#filter').fill('14CHCPRN17pAsioJesZ5dCFn7SFaHS2ZqJ');
   assert.equal(await p.locator('#rows tr:visible').count(),1);
   await p.locator('#rows tr:visible button').click();
   await p.getByRole('link',{name:'See full address history'}).waitFor({state:'visible'});
   assert.match(await p.locator('#record-body').innerText(),/2026-01-01 01:55:25 UTC/);
   assert.match(await p.locator('#record-body').innerText(),/5f9ec0bc7a4211c75c0a1c9aef3ea43eeb1a85114afa3fd9eb9edabbe781c1e5/);
   await p.getByRole('button',{name:'Close',exact:true}).click();
   assert.equal(await p.locator('#record-dialog').isVisible(),false);
   await p.locator('#filter').clear();
   await p.locator('#sort').selectOption('oldest');
   assert.match(await p.locator('#rows tr').first().innerText(),/2026-01-01/);
   await p.locator('#sort').selectOption('newest');
   assert.match(await p.locator('#rows tr').first().innerText(),/2026-12-09/);
   await p.locator('summary').first().click();
   assert.equal(await p.locator('details[open]').count(),1);
   await p.close();
  }
  const p = await browser.newPage({javaScriptEnabled:false});
  await p.goto(base);
  assert.equal(await p.locator('#rows tr:visible').count(),total);
  assert.equal(await p.locator('#filter:visible').count(),0);
 } finally { await browser.close(); }
 console.log(`Rendered and verified ${total} rows at 320, 390 and 1280px, including the no-JavaScript view.`);
})().catch(e=>{console.error(e);process.exit(1)});
