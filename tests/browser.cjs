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
   assert.equal(await p.locator('#rows tr:visible').count(),25);
   assert.equal(await p.locator('#page-size').inputValue(),'25');
   assert.match(await p.locator('#rows tr').first().innerText(),/2,100\.00/);
   const pane=await p.locator('#ledger-scroll').evaluate(el=>({height:el.clientHeight,scroll:el.scrollHeight}));
   assert.ok(pane.scroll>pane.height && pane.height<=450,`scroll panel not bounded at ${width}px`);
   assert.equal(await p.locator('#previous-page').isDisabled(),true);
   const firstID=await p.locator('#rows tr').first().getAttribute('data-i');
   await p.locator('#next-page').click();
   assert.match(await p.locator('#shown').innerText(),/Showing 26–50/);
   assert.notEqual(await p.locator('#rows tr').first().getAttribute('data-i'),firstID);
   await p.locator('#previous-page').click();
   assert.equal(await p.locator('#rows tr').first().getAttribute('data-i'),firstID);
   for (const n of [50,100,150,25]) {
    await p.locator('#page-size').selectOption(String(n));
    assert.equal(await p.locator('#rows tr:visible').count(),n);
    assert.match(await p.locator('#page-number').innerText(),/^Page 1 of /);
   }
   await p.locator('#filter').fill('7978d946bef173f16c2ed9ed842b2be07b2420401a4011bc198240d19d8a3a00');
   const matches = p.locator('#rows tr:visible');
   assert.equal(await matches.count(),5);
   assert.deepEqual(await matches.locator('td:nth-child(3)').allTextContents(),Array(5).fill('1.00'));
   await p.locator('#filter').fill('not-a-tx');
   assert.equal(await p.locator('#rows tr:visible').count(),0);
   await p.locator('#filter').clear();
   assert.equal(await p.locator('#rows tr:visible').count(),25);
   await p.locator('#group').selectOption('History checked');
   assert.equal(await p.locator('#rows tr:visible').count(),25);
   assert.ok((await p.locator('#shown').innerText()).includes(`of ${(total-archived).toLocaleString('en-US')} records`));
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
   assert.ok((await p.locator('#rows tr').first().innerText()).includes(require('../docs/dormant-spends.json').latest_listed_utc.slice(0,10)));
   await p.locator('#verified-later-joins summary').click();
   assert.equal(await p.locator('details[open]').count(),1);
   await p.close();
  }
  const p = await browser.newPage({javaScriptEnabled:false});
  await p.goto(base);
  assert.equal(await p.locator('#rows tr:visible').count(),total);
  assert.equal(await p.locator('#filter:visible').count(),0);
  const bounded=await p.locator('#ledger-scroll').evaluate(el=>el.scrollHeight>el.clientHeight);
  assert.equal(bounded,true);
 } finally { await browser.close(); }
 console.log(`Verified scrolling, paging, and search at 320, 390 and 1280px, plus the ${total}-row no-JavaScript view.`);
})().catch(e=>{console.error(e);process.exit(1)});
