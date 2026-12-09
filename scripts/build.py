"""Build the public, self-contained ledger."""
import csv
from html import escape as H
import json
from pathlib import Path
import re

root=Path(__file__).resolve().parents[1]
doc=root/'docs'
minimum_sats=100_000_000
minimum_btc=f"{minimum_sats / 100_000_000:.2f}"
scan=json.loads((root/'scan-coverage.json').read_text())
scan_time=scan['latest_timestamp'][:16].replace('T',' ')
assert scan['unique_blocks']==scan['latest_block']-scan['first_block']+1
v=json.loads((root/'data.json').read_text())
rows=v['records']
assert rows and len({r['txid'] for r in rows})==len(rows)==len({r['origin_height'] for r in rows})
assert all(re.fullmatch('[0-9a-f]{64}',r['txid']) and 0<r['origin_height']<r['spend_height']<=v['cutoff'] and r['destination_sats']>0 and r['status'] in ('Unspent','Spent','Unverified') for r in rows)
rows.sort(key=lambda r:(r['spend_height'],r['txid']),reverse=True)
n=len(rows)
other=json.loads((root/'separate.json').read_text())
more=json.loads((root/'verified-additions.json').read_text())
for r in other+more:
    assert re.fullmatch('[0-9a-f]{64}',r['origin_txid'])
    assert 0<r['origin_height']<r['spend_height']
    assert isinstance(r['amount_sats'],int) and r['amount_sats']>=minimum_sats
wide=[{**r,'amount_sats':5_000_000_000,'group':'Sweep cohort','history':'First spend of original output'} for r in rows]
wide += [{**r,'group':'History checked','history':'No intervening outgoing spend found for source'} for r in other+more]
wide.sort(key=lambda r:(r['spend_height'],r['txid']),reverse=True)
total=len(wide)
outpoints=[o for r in wide for o in r.get('origin_outpoints') or []]
assert len(outpoints)==len(set(outpoints))
assert total==len({(r['txid'],r.get('origin_txid'),r.get('origin_vout'),r.get('source_address')) for r in wide})
btc=f"{sum(r['amount_sats'] for r in wide)/100_000_000:,.2f}"
cutoff=max(wide,key=lambda r:r['spend_height'])
months=sorted({r['confirmed_utc'][:7] for r in wide})
def row(r):
    tx=r['txid']; origin=r['origin_height']; height=r['spend_height']; group=r['group']
    amount=f"{r['amount_sats']/100_000_000:,.2f}"
    ref=f"https://mempool.space/tx/{r['origin_txid']}" if r.get('origin_txid') else f"https://mempool.space/block/{origin}"
    return f'<tr data-search="{origin} {height} {tx} {group.lower()} {r["confirmed_utc"][:10]}" data-group="{group}"><td><a href="{ref}">{origin:,}</a></td><td>{amount}</td><td><a class="hash" href="https://mempool.space/tx/{tx}" aria-label="Spend transaction {tx} at block {height:,}">{tx[:9]}…</a><br><small>{height:,} · {r["confirmed_utc"][:10]}</small></td><td>{group}</td></tr>'
t=''.join(map(row,wide))
desc=f'Bitcoin spends of at least {minimum_btc} BTC after no outgoing spend since 2009–2013. Follow confirmed transactions from the January–December 2026 tracking window.'
pages='https://applelamps.github.io/bitcoin-mining-sweep/'
html=f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dormant Bitcoin Spends | Apple Lamps</title><meta name="description" content="{H(desc)}"><link rel="canonical" href="{pages}"><meta property="og:title" content="Dormant Bitcoin Spends"><meta property="og:description" content="{H(desc)}"><meta property="og:url" content="{pages}"><meta name="twitter:card" content="summary"><link rel="icon" href="favicon.svg"><link rel="stylesheet" href="styles.css"><script src="app.js" defer></script></head>
<body><header class="mast"><span class="eyebrow">Bitcoin / On-chain record</span><a href="https://x.com/lamps_apple">Apple Lamps</a></header><main>
<section class="hero"><span class="stamp">Tracking window: January–December 2026 · UTC</span><h1>Dormant Bitcoin Spends</h1><p class="dek"><strong>At least {minimum_btc} BTC, with no outgoing spend since 2009–2013.</strong> Incoming deposits don’t break dormancy. Neither a mining reward nor a matching sweep pattern is required.</p><p class="hint">Latest listed spend: <a href="https://mempool.space/block/{cutoff['spend_height']}">block {cutoff['spend_height']:,}</a>. Block scan through <a href="https://mempool.space/block/{scan['latest_block']}">block {scan['latest_block']:,}</a> ({scan_time} UTC). This is a verified snapshot, not a live feed.</p></section>
<div class="numbers"><div class="stat"><span class="big">{btc}</span><span class="units">BTC in listed inputs</span></div><div class="stat"><span class="big">{total}</span><span class="units">Source records</span></div><div class="stat"><span class="big">{len(months)}</span><span class="units">Months represented</span></div></div>
<section class="panel" aria-labelledby="ledger"><h2 id="ledger">Dormant-spend ledger</h2><p class="hint">Newest spend block first. Each row counts qualifying old inputs from one source in a spending transaction, not the destination amount. Exactly {minimum_btc} BTC qualifies.</p>
<div class="controls"><label id="filter-label" for="filter" hidden>Filter the ledger</label><input id="filter" type="search" placeholder="Block, date or txid" hidden><select id="group" aria-label="Filter by group" hidden><option value="">All groups</option><option>History checked</option><option>Sweep cohort</option></select><span id="shown" aria-live="polite">{total} records</span><a href="dormant-spends.csv" download>CSV</a><a href="dormant-spends.json">JSON</a></div>
<table class="ledger"><thead><tr><th scope="col">Origin block</th><th scope="col">BTC</th><th scope="col">Spend tx / block</th><th scope="col">Group</th></tr></thead><tbody id="rows">{t}</tbody></table></section>
<section class="panel methods"><h2>How we classify spends</h2><details><summary>Dormancy checks</summary><p>For the {len(other)+len(more)} history-checked records, the source scripts (and applicable addresses derived from the same mining keys) showed no outgoing spend between the 2009–2013 period and the listed transfer. The original {n} sweep-cohort records establish a first spend of the old output; full address-history verification is separate.</p></details>
<details><summary>Archived sweep cohort: {n} records</summary><p>Those spends shared a transaction format and co-spent both the 546-sat and 548-sat deposits associated with each mining key. The original sweep is archived here for reference. A pattern match does not identify an owner.</p><p><a href="sweeps.csv" download>Sweep-only CSV</a> · <a href="sweeps.json">Sweep-only JSON</a></p></details></section>
</main><footer>Maintained by <a href="https://x.com/lamps_apple">Apple Lamps</a> · Last verified snapshot, not a live feed.</footer></body></html>"""
(doc/'index.html').write_text(html,encoding='utf-8')
(doc/'sweeps.json').write_text(json.dumps(v,indent=2)+'\n')
with (doc/'sweeps.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,lineterminator=chr(10),fieldnames=['origin_height','spend_height','confirmed_utc','txid','destination_sats','status'])
    w.writeheader();w.writerows(rows)

fields=['origin_height','origin_txid','origin_vout','origin_outpoints','source_script','source_address','amount_sats','spend_height','confirmed_utc','txid','group','history']
export=[{field:r.get(field) for field in fields} for r in wide]
(doc/'dormant-spends.json').write_text(json.dumps({'cutoff':cutoff['spend_height'],'cutoff_utc':cutoff['confirmed_utc'],'latest_listed_block':cutoff['spend_height'],'latest_listed_utc':cutoff['confirmed_utc'],'minimum_sats_inclusive':minimum_sats,'minimum_sats_exclusive':minimum_sats-1,'block_scan':scan,'window_start':'2026-01-01','window_end':'2026-12-31','coverage':'partial','records':export},indent=2)+'\n')
with (doc/'dormant-spends.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,lineterminator=chr(10),fieldnames=fields)
    w.writeheader();w.writerows({**r,'origin_outpoints':';'.join(r['origin_outpoints'] or [])} for r in export)
