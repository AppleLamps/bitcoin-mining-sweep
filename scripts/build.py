"""Build the private repository's publishable, self-contained ledger."""
import csv
from collections import Counter
from datetime import datetime
from html import escape as H
import json
from pathlib import Path
import re

root=Path(__file__).resolve().parents[1]
doc=root/'docs'
v=json.loads((root/'data.json').read_text())
rows=v['records']
assert rows and len({r['txid'] for r in rows})==len(rows)==len({r['origin_height'] for r in rows})
assert all(re.fullmatch('[0-9a-f]{64}',r['txid']) and 0<r['origin_height']<r['spend_height']<=v['cutoff'] and r['destination_sats']>0 and r['status'] in ('Unspent','Spent','Unverified') for r in rows)
rows.sort(key=lambda r:(r['spend_height'],r['txid']),reverse=True)
n=len(rows); btc=n*50; onward=sum(r['status']=='Spent' for r in rows)
seen=sum(r['status']!='Unverified' for r in rows)
added=sum(r['spend_height']>978794 for r in rows)
revision=f'<p class="delta"><strong>+{added} rewards / {added*50:,} BTC</strong> since the 6,000 BTC checkpoint at block 978,794.</p>' if added else ""
days=Counter(r['confirmed_utc'][:10] for r in rows)
start=datetime.fromisoformat(min(days))
end=datetime.fromisoformat(max(days))
from_label=f'{start:%b} {start.day}'
if start==end:
    date_range=f'{from_label}, {end.year}'
elif start.year!=end.year:
    date_range=f'{from_label}, {start.year}–{end:%b} {end.day}, {end.year}'
elif start.month==end.month:
    date_range=f'{from_label}–{end.day}, {end.year}'
else:
    date_range=f'{from_label}–{end:%b} {end.day}, {end.year}'
peak=max(days.values())
bars=[]
for i,(date,qty) in enumerate(sorted(days.items())):
    x=38+i*178; h=112*qty/peak; y=148-h
    bars.append(f'<rect x="{x}" y="{y:.2f}" width="104" height="{h:.2f}" fill="#893a17"/><text x="{x+52}" y="{y-7:.2f}" text-anchor="middle">{qty}</text><text x="{x+52}" y="174" text-anchor="middle">{datetime.fromisoformat(date):%b %d}</text>')
width=len(days)*178
t=''.join(f'<tr data-search="{r["origin_height"]} {r["spend_height"]} {r["txid"]} {r["status"].lower()}"><td><a href="https://mempool.space/block/{r["origin_height"]}">{r["origin_height"]:,}</a></td><td>{r["spend_height"]:,}</td><td><a class="hash" href="https://mempool.space/tx/{r["txid"]}" aria-label="Bitcoin transaction {r["txid"]}">{r["txid"][:9]}…</a></td><td class="status">{r["status"]}</td></tr>' for r in rows)
desc=f'{n} confirmed original mining rewards in the Bitcoin sweep ({date_range} UTC). Follow the original block, spend and onward status.'
pages='https://applelamps.github.io/bitcoin-mining-sweep/'
html=f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Bitcoin Mining Sweep | Apple Lamps</title><meta name="description" content="{H(desc)}"><link rel="canonical" href="{pages}"><meta property="og:title" content="Bitcoin Mining Sweep"><meta property="og:description" content="{H(desc)}"><meta property="og:url" content="{pages}"><meta name="twitter:card" content="summary"><link rel="icon" href="favicon.svg"><link rel="stylesheet" href="styles.css"><script src="app.js" defer></script></head>
<body><header class="mast"><span class="eyebrow">Bitcoin / On-chain record</span><a href="https://x.com/lamps_apple">Apple Lamps</a></header><main>
<section class="hero"><span class="stamp">Sweeps recorded: {date_range} (UTC)</span><h1>Bitcoin Mining Sweep</h1><p class="dek">Original mining rewards spent in a matching series of Bitcoin transactions. Through block <a href="https://mempool.space/block/{v['cutoff']}">{v['cutoff']:,}</a> · {H(v['cutoff_utc'])} UTC.</p>{revision}</section>
<div class="numbers"><div class="stat"><span class="big">{btc:,}</span><span class="units">BTC at issuance</span></div><div class="stat"><span class="big">{n}</span><span class="units">Rewards swept</span></div><div class="stat"><span class="big">{onward}</span><span class="units">Spent onward</span></div></div>
<section class="panel" aria-labelledby="daily"><h2 id="daily">When the rewards moved</h2><figure class="plot"><svg viewBox="0 0 {width} 186" role="img" aria-label="{H('; '.join(f'{k}: {q} rewards' for k,q in sorted(days.items())))}" font-family="system-ui" font-size="16" font-weight="600" fill="#211f18"><path d="M18 148H{width-18}" stroke="#c3b698"/>{''.join(bars)}</svg><figcaption>Confirmed reward spends by block date (UTC). Each reward was originally 50 BTC.</figcaption></figure></section>
<section class="panel" aria-labelledby="ledger"><h2 id="ledger">Transaction ledger</h2><p class="hint">Newest spend block first. Status is for output 0 of the sweep, not the original mining output. {seen}/{n} outputs checked for this snapshot.</p>
<div class="controls"><label id="filter-label" for="filter" hidden>Filter the ledger</label><input id="filter" type="search" placeholder="Block or transaction ID" hidden><span id="shown" aria-live="polite">{n} rewards</span><a href="sweeps.csv" download>CSV</a><a href="sweeps.json">JSON</a></div>
<table class="ledger"><thead><tr><th scope="col">Mined block</th><th scope="col">Spend block</th><th scope="col">Spend tx</th><th scope="col">Onward</th></tr></thead><tbody id="rows">{t}</tbody></table></section>
<section class="panel methods"><details><summary>What counts as a matching sweep?</summary><p>One exact 50 BTC original pay-to-public-key mining output, co-spent with both the 546-sat and 548-sat deposits linked to that mining key. The spending transaction has version 1, locktime 0, sequence 0xfffffffd on each input and one P2WSH output with no change.</p><p>Other old mining rewards that moved are not included. The match does not identify an owner or establish why the coins moved. Amounts at issuance exclude fees and later deposits.</p></details></section>
</main><footer>Maintained by <a href="https://x.com/lamps_apple">Apple Lamps</a> · Last verified snapshot, not a live feed.</footer></body></html>"""
(doc/'index.html').write_text(html,encoding='utf-8')
(doc/'sweeps.json').write_text(json.dumps(v,indent=2)+'\n')
with (doc/'sweeps.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,lineterminator=chr(10),fieldnames=['origin_height','spend_height','confirmed_utc','txid','destination_sats','status'])
    w.writeheader();w.writerows(rows)
