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
for (const k of ['filter','rows','shown','group','sort','filter-label','record-dialog','record-body'])selectors['#'+k]=new Node();
const body=selectors['#rows'], dialog=selectors['#record-dialog'], detail=selectors['#record-body'];
const sort=selectors['#sort'];
sort.value=html.match(/<option value="([^"]+)" selected>/)?.[1];
body.rows=[...all];body.querySelectorAll=()=>[];
body.append=(f)=>{body.rows=f.children;};
dialog.showModal=()=>{dialog.open=true;};
let fetches=0;
vm.runInNewContext(fs.readFileSync(require.resolve('../docs/app.js'),'utf8'),{
  document:{querySelector:(k)=>selectors[k],createElement:()=>new Node(),createDocumentFragment:()=>new Node()},
  fetch:async()=>{fetches++;return {ok:true,json:async()=>data};},
});
assert.equal(all.length,data.records.length);
assert.equal(sort.value,'largest');
const amount = r => Number(r.dataset.amount);
assert.ok(body.rows.every((r,i,a)=>i===0 || amount(a[i-1])>=amount(r)));
assert.equal(amount(body.rows[0]),210000000000);
const largest=body.rows[0];
const filter=selectors['#filter'];
filter.value='14CHCPRN17pAsioJesZ5dCFn7SFaHS2ZqJ';
filter.events.input();
const row=all.filter(x=>!x.hidden);
assert.equal(row.length,1);
sort.value='oldest';sort.events.change();
assert.equal(Number(body.rows[0].dataset.i),all.length-1);
sort.value='newest';sort.events.change();
assert.equal(Number(body.rows[0].dataset.i),0);
sort.value='held';sort.events.change();
assert.equal(Number(body.rows[0].dataset.held),Math.max(...all.map(r=>Number(r.dataset.held))));
sort.value='largest';sort.events.change();
assert.deepEqual(body.rows,all);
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
  const july=all.filter(x=>!x.hidden);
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
  console.log('Most BTC default, alternate sorts, address search, and transaction details pass.');
})().catch(e=>{console.error(e);process.exitCode=1});
