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
body.rows=[...all];body.querySelectorAll=()=>[];
body.append=(f)=>{body.rows=f.children;};
dialog.showModal=()=>{dialog.open=true;};
let fetches=0;
vm.runInNewContext(fs.readFileSync(require.resolve('../docs/app.js'),'utf8'),{
  document:{querySelector:(k)=>selectors[k],createElement:()=>new Node(),createDocumentFragment:()=>new Node()},
  fetch:async()=>{fetches++;return {ok:true,json:async()=>data};},
});
assert.equal(all.length,data.records.length);
const filter=selectors['#filter'];
filter.value='14CHCPRN17pAsioJesZ5dCFn7SFaHS2ZqJ';
filter.events.input();
const row=all.filter(x=>!x.hidden);
assert.equal(row.length,1);
const sort=selectors['#sort'];
sort.value='oldest';sort.events.change();
assert.equal(body.rows[0],all.at(-1));
sort.value='newest';sort.events.change();
assert.equal(body.rows[0],all[0]);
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
  console.log('Address search, spend ordering, and lazy transaction details pass.');
})().catch(e=>{console.error(e);process.exitCode=1});
