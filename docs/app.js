const filter = document.querySelector('#filter');
const body = document.querySelector('#rows');
// The page opens by amount; data-i keeps the original newest-first order.
const rows = Array.from(body.rows).sort((a,b) => Number(a.dataset.i) - Number(b.dataset.i));
const count = document.querySelector('#shown');
const group = document.querySelector('#group');
const sort = document.querySelector('#sort');
const pageSize = document.querySelector('#page-size');
const scroller = document.querySelector('#ledger-scroll');
const previous = document.querySelector('#previous-page');
const next = document.querySelector('#next-page');
const pageNumber = document.querySelector('#page-number');
const empty = document.querySelector('#ledger-empty');
const number = new Intl.NumberFormat('en-US');
const dialog = document.querySelector('#record-dialog');
let page = 1;
let matches = [];
let ordered = [];

function orderRows() {
  ordered = [...rows];
  if (sort.value === 'oldest') ordered.reverse();
  if (sort.value === 'held') ordered.sort((a,b) => Number(b.dataset.held) - Number(a.dataset.held));
  if (sort.value === 'largest') ordered.sort((a,b) => Number(b.dataset.amount) - Number(a.dataset.amount));
}

function showPage() {
  const size = Number(pageSize.value) || 25;
  const pages = Math.max(1, Math.ceil(matches.length / size));
  page = Math.max(1, Math.min(page, pages));
  const start = (page - 1) * size;
  const end = Math.min(start + size, matches.length);
  const fragment = document.createDocumentFragment();
  for (const row of matches.slice(start, end)) fragment.append(row);
  body.replaceChildren(fragment);
  scroller.scrollTop = 0;

  const format = n => number.format(n);
  count.textContent = matches.length
    ? `Showing ${format(start + 1)}–${format(end)} of ${format(matches.length)} ${matches.length === 1 ? 'record' : 'records'}`
    : 'Showing 0 records';
  pageNumber.textContent = matches.length ? `Page ${format(page)} of ${format(pages)}` : 'No pages';
  previous.disabled = page === 1;
  next.disabled = page === pages;
  empty.hidden = matches.length > 0;
}

function resetPage() {
  const query = filter.value.trim().toLowerCase().replaceAll(',', '');
  matches = ordered.filter(row => row.dataset.search.includes(query)
    && (!group.value || row.dataset.group === group.value));
  page = 1;
  showPage();
}

filter.addEventListener('input',resetPage);
group.addEventListener('change',resetPage);
sort.addEventListener('change',() => { orderRows(); resetPage(); });
pageSize.addEventListener('change',resetPage);
previous.addEventListener('click',() => { if (!previous.disabled) { page--; showPage(); } });
next.addEventListener('click',() => { if (!next.disabled) { page++; showPage(); } });

const content = document.querySelector('#record-body');
const root = 'https://mempool.space/';
let dataPromise;
function getRecords() {
  if (!dataPromise) {
    dataPromise = fetch('dormant-spends.json?v=ledger-3').then(r => {
      if (!r.ok) throw new Error('Could not load the ledger export');
      return r.json();
    }).catch(err => {dataPromise = null; throw err;});
  }
  return dataPromise;
}
function el(tag,text,cls) {
  const out = document.createElement(tag);
  if (text != null) out.textContent = text;
  if (cls) out.className = cls;
  return out;
}
function link(text,path) {
  const out = el('a',text);
  out.href = root + path;
  return out;
}
function utc(s) {
  return s ? new Date(s).toISOString().replace('T',' ').replace('.000Z',' UTC') : 'Date not indexed';
}
function btc(sat) {
  return (sat / 100000000).toLocaleString('en-US',{minimumFractionDigits:2,maximumFractionDigits:2});
}
function exactTime(sec) {
  if (sec == null) return 'Unknown';
  const days = Math.floor(sec / 86400);
  const hours = Math.floor(sec / 3600) % 24;
  const minutes = Math.floor(sec / 60) % 60;
  return `${number.format(days)} days, ${hours}h ${minutes}m`;
}
function render(r, addressCutoff) {
  const dt = el('dl',null,'record-detail');
  function field(name,...values) {
    const dd = el('dd');
    for (const value of values) dd.append(value);
    dt.append(el('dt',name),dd);
  }
  const fundingPath = r.origin_txid ? 'tx/'+r.origin_txid : 'block/'+r.origin_height;
  field('First old funding',utc(r.origin_utc),el('br'), link('Block '+number.format(r.origin_height), fundingPath));
  if (r.origin_txid) field('Funding transaction',el('code',r.origin_txid));
  field('Recorded spend',utc(r.confirmed_utc),el('br'),link('Block '+number.format(r.spend_height),'tx/'+r.txid));
  field('Spending transaction',el('code',r.txid));
  field('Amount in old inputs',btc(r.amount_sats)+' BTC');
  field('Time held',exactTime(r.held_seconds));
  if (r.source_address) field('Source address',link(r.source_address,'address/'+r.source_address));
  else field('Source address','Not indexed. See the funding transaction.');
  field('Verification',r.group+'. '+r.history+'.');
  if (r.address_first_utc && r.address_latest_utc) {
    field('First address activity',utc(r.address_first_utc),el('br'),link('Block '+number.format(r.address_first_block),
      r.address_first_txid ? 'tx/'+r.address_first_txid : 'block/'+r.address_first_block));
    field('Latest address activity in snapshot',utc(r.address_latest_utc),el('br'),link('Block '+number.format(r.address_latest_block),
      r.address_latest_txid ? 'tx/'+r.address_latest_txid : 'block/'+r.address_latest_block));
    field('Address history checked through',link('Block '+number.format(addressCutoff),'block/'+addressCutoff));
  }
  if (r.source_script) field('Locking script',el('code',r.source_script));
  const children = [dt];
  if (r.origin_outpoints?.length) {
    const list = el('ul', null, 'outpoint-list');
    for (const outpoint of r.origin_outpoints) {
      const [hash,index] = outpoint.split(':');
      const li = el('li');
      li.append(link(outpoint,'tx/'+hash+'#vout='+index));
      list.append(li);
    }
    const disclosure = el('details');
    disclosure.append(el('summary',`Qualifying outputs (${number.format(r.origin_outpoints.length)})`),list);
    children.push(disclosure);
  }
  if (r.source_address) {
    const p = el('p',null,'hint');
    p.append(link('See full address history','address/'+r.source_address),'. Funding and spend above refer only to this ledger record.');
    children.push(p);
  }
  content.replaceChildren(...children);
}
if (typeof dialog.showModal === 'function') {
  let active;
  for (const trigger of body.querySelectorAll('.record-trigger')) trigger.hidden = false;
  body.addEventListener('click',async event => {
    const trigger = event.target.closest('.record-trigger');
    if (!trigger) return;
    const row = trigger.closest('tr');
    const token = {};
    active = token;
    content.textContent = 'Loading transaction details…';
    dialog.showModal();
    try {
      const data = await getRecords();
      const r = data.records[Number(row.dataset.i)];
      if (dialog.open && active === token) {
        if (!r || !row.dataset.search.split(' ').includes(r.txid)) throw new Error('Detail record mismatch');
        render(r, data.address_activity_through_block);
      }
    } catch {
      if (dialog.open && active === token) {
        const fallback = el('a','Open the full ledger export');
        fallback.href = 'dormant-spends.json';
        content.replaceChildren('Could not load this record. ',fallback,'.');
      }
    }
  });
}

orderRows();
resetPage();
for (const el of [filter,group,sort,...['#filter-label','#page-size-control','#ledger-pager'].map(s => document.querySelector(s))]) {
  el.hidden = false;
}
