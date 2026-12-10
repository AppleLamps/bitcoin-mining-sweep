/* DOM-level interaction checks without a browser download. */
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');
const data=require('../docs/dormant-spends.json');
const html=fs.readFileSync(require.resolve('../docs/index.html'),'utf8');
class Node {
  constructor() {this.children=[];this.events={};this.textContent='';this.value='';this.hidden=true;}
  addEventListener(name,fn){this.events[name]=fn;}
  replaceChildren(...children){this.children=children;}
  append(...children){this.children.push(...children);}
}
const all = [...html.matchAll(/<tr data-i="(\d+)" data-search="([^"]+)" data-group="([^"]+)" data-amount="(\d+)" data-held="(-?\d+)"/g)]
  .map((m)=>Object.assign(new Node(),{dataset:{i:m[1],search:m[2],group:m[3],amount:m[4],held:m[5]},hidden:false}));
const selectors={};
for (const k of [
  'filter','rows','shown','group','sort','filter-label','record-dialog','record-body',
  'page-size','ledger-scroll','previous-page','next-page','page-number','ledger-empty',
  'page-size-control','ledger-pager',
])selectors['#'+k]=new Node();
const body=selectors['#rows'], dialog=selectors['#record-dialog'], detail=selectors['#record-body'];
const sort=selectors['#sort'], filter=selectors['#filter'], group=selectors['#group'];
const size=selectors['#page-size'], previous=selectors['#previous-page'], next=selectors['#next-page'];
const shown=selectors['#shown'], pageNumber=selectors['#page-number'], scroller=selectors['#ledger-scroll'];
sort.value=html.match(/<option value="(largest)" selected>/)?.[1];
size.value=html.match(/<option value="(\d+)" selected>/)?.[1];
assert.equal(size.value,'25');
assert.deepEqual([...html.match(/<select id="page-size">([\s\S]*?)<\/select>/)[1].matchAll(/value="(\d+)"/g)].map(m=>Number(m[1])),[25,50,100,150]);
body.rows=[...all];body.querySelectorAll=()=>[];
body.replaceChildren=(f)=>{body.rows=f.children;};
dialog.showModal=()=>{dialog.open=true;};
let fetches=0;
vm.runInNewContext(fs.readFileSync(require.resolve('../docs/app.js'),'utf8'),{
  document:{querySelector:(k)=>selectors[k],createElement:()=>new Node(),createDocumentFragment:()=>new Node()},
  fetch:async()=>{fetches++;return {ok:true,json:async()=>data};},
});
assert.equal(all.length,data.records.length);
assert.equal(sort.value,'largest');
const amount = r => Number(r.dataset.amount);
assert.deepEqual(body.rows,all.slice(0,25));
assert.ok(body.rows.every((r,i,a)=>i===0 || amount(a[i-1])>=amount(r)));
assert.equal(amount(body.rows[0]),210000000000);
const largest=body.rows[0];
assert.equal(previous.disabled,true);
assert.equal(next.disabled,false);
assert.ok(shown.textContent.includes(`Showing 1–25 of ${data.records.length.toLocaleString('en-US')} records`));
scroller.scrollTop=300;
next.events.click();
assert.equal(scroller.scrollTop,0);
assert.deepEqual(body.rows,all.slice(25,50));
assert.equal(previous.disabled,false);
assert.match(pageNumber.textContent,/Page 2 of 87/);
previous.events.click();
assert.deepEqual(body.rows,all.slice(0,25));
for (const n of [50,100,150,25]) {
  size.value=String(n);size.events.change();
  assert.deepEqual(body.rows,all.slice(0,n));
  assert.equal(previous.disabled,true);
}
// Walk every page, including the partial last page, without dropping rows or repeating one.
const walked=[...body.rows];
while (!next.disabled) {
  next.events.click();walked.push(...body.rows);
}
assert.deepEqual(walked,all);
assert.equal(body.rows.length,data.records.length % 25 || 25);
assert.equal(pageNumber.textContent,'Page 87 of 87');
// Find an address not on page 1 and reset to the first page of matching records.
filter.value='14CHCPRN17pAsioJesZ5dCFn7SFaHS2ZqJ';
filter.events.input();
const row=[...body.rows];
assert.equal(row.length,1);
assert.equal(previous.disabled,true);
assert.equal(next.disabled,true);
assert.match(shown.textContent,/Showing 1–1 of 1 record/);
group.value='Sweep cohort';
group.events.change();
assert.equal(body.rows.length,0);
assert.equal(selectors['#ledger-empty'].hidden,false);
group.value='';group.events.change();
assert.equal(body.rows.length,1);
assert.equal(selectors['#ledger-empty'].hidden,true);
filter.value='';filter.events.input();
sort.value='oldest';sort.events.change();
assert.equal(Number(body.rows[0].dataset.i),all.length-1);
sort.value='newest';sort.events.change();
assert.equal(Number(body.rows[0].dataset.i),0);
sort.value='held';sort.events.change();
assert.equal(Number(body.rows[0].dataset.held),Math.max(...all.map(r=>Number(r.dataset.held))));
sort.value='largest';sort.events.change();
assert.deepEqual(body.rows,all.slice(0,25));
assert.equal(fetches,0);
function findText(node){
  if (typeof node==='string')return node;
  return [node.textContent,...node.children.map(findText)].join(' ');
}
(async()=>{
  const trigger={closest:()=>row[0]};
  await body.events.click({target:{closest:()=>trigger}});
  assert.equal(fetches,1);
  assert.equal(dialog.open,true);
  const text=findText(detail);
  assert.match(text,/2026-01-01 01:55:25 UTC/);
  assert.match(text,/Funding transaction\s+5f9ec0bc7a4211c75c0a1c9aef3ea43eeb1a85114afa3fd9eb9edabbe781c1e5/);
  assert.match(text,/First address activity/);
  assert.match(text,/Latest address activity in snapshot/);
  assert.match(text,/See full address history/);
  await body.events.click({target:{closest:()=>trigger}});
  assert.equal(fetches,1);
  filter.value='1DvQC1MsFHTYR3Mw8c9fz7pje2M6gdZmVK';
  filter.events.input();
  const july=body.rows;
  assert.equal(july.length,1);
  await body.events.click({target:{closest:()=>({closest:()=>july[0]})}});
  const corrected=findText(detail);
  assert.match(corrected,/Recorded spend\s+2026-07-17 00:53:26 UTC/);
  assert.match(corrected,/Latest address activity in snapshot\s+2026-07-17 00:53:26 UTC/);
  assert.doesNotMatch(corrected,/2026-07-16 23:36:49/);
  filter.value='';filter.events.input();
  await body.events.click({target:{closest:()=>({closest:()=>largest})}});
  const topDetail=findText(detail);
  assert.match(topDetail,/2,100\.00 BTC/);
  assert.match(topDetail,/34eaa4c664e1cbfbfa89fc2a6d4a342a1a11496f496cb2347f98d74fd414a524/);
  console.log('25/50/100/150 rows, all page boundaries, filtering, sorting, and transaction details pass.');
})().catch(e=>{console.error(e);process.exitCode=1});
