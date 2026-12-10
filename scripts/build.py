"""Build the public, self-contained Bitcoin spend ledger."""
import csv
from datetime import datetime, timezone
from hashlib import sha256
from html import escape as H
import json
from pathlib import Path
import re
import struct

root = Path(__file__).resolve().parents[1]
doc = root / 'docs'
minimum_sats = 100_000_000
minimum_btc = '1.00'
scan = json.loads((root / 'scan-coverage.json').read_text())
scan_time = scan['latest_timestamp'][:16].replace('T', ' ')
assert scan['unique_blocks'] == scan['latest_block'] - scan['first_block'] + 1
origin_index = json.loads((root / 'origin-block-times.json').read_text())
funding_block_times = origin_index['blocks']
origin_details = json.loads((root / 'ledger-origin-details.json').read_text())
address_index = json.loads((root / 'address-activity.json').read_text())
address_headers = json.loads((root / 'address-block-headers.json').read_text())
assert address_headers['through_block'] == address_index['through_block'] <= scan['latest_block']
tx_pattern = re.compile('[0-9a-f]{64}')
safe_address = re.compile('[A-Za-z0-9]{14,90}')
explorer = 'https://mempool.space'
pages = 'https://applelamps.github.io/bitcoin-mining-sweep/'

def utc(s):
    x = datetime.fromisoformat(s)
    return x.replace(tzinfo=timezone.utc) if x.tzinfo is None else x.astimezone(timezone.utc)

def remember_block_time(index, height, when):
    stamp = datetime.fromisoformat(when)
    assert stamp.tzinfo is not None and stamp.microsecond == 0, (height, when)
    normalized = stamp.astimezone(timezone.utc).isoformat(timespec='seconds')
    assert index.setdefault(height, normalized) == normalized, (height, when, index[height])


def canonical_block_times(spends):
    times = {}
    for height, when in funding_block_times.items():
        remember_block_time(times, int(height), when)
    for r in spends:
        remember_block_time(times, r['spend_height'], r['confirmed_utc'])
    for height, receipt in address_headers['blocks'].items():
        raw = bytes.fromhex(receipt['header'])
        digest = sha256(sha256(raw).digest()).digest()[::-1]
        assert len(raw) == 80 and digest.hex() == receipt['hash'], height
        timestamp, bits = struct.unpack_from('<II', raw, 68)
        exponent, mantissa = bits >> 24, bits & 0x7fffff
        assert exponent >= 3 and int.from_bytes(digest, 'big') <= mantissa << (8 * (exponent - 3)), height
        when = datetime.fromtimestamp(timestamp, timezone.utc).isoformat(timespec='seconds')
        remember_block_time(times, int(height), when)
    return times


def datetime_tag(s, short=False):
    return f'<time datetime="{H(s)}">{utc(s).strftime("%Y-%m-%d" if short else "%Y-%m-%d %H:%M:%S")}</time>'

v = json.loads((root / 'data.json').read_text())
rows = v['records']
assert rows and len({r['txid'] for r in rows}) == len(rows) == len({r['origin_height'] for r in rows})
assert all(tx_pattern.fullmatch(r['txid']) and 0 < r['origin_height'] < r['spend_height'] <= v['cutoff']
           and r['destination_sats'] > 0 and r['status'] in ('Unspent','Spent','Unverified') for r in rows)
rows.sort(key=lambda r: (r['spend_height'], r['txid']), reverse=True)
n = len(rows)
other = json.loads((root / 'separate.json').read_text())
more = json.loads((root / 'verified-additions.json').read_text())
for r in other + more:
    assert tx_pattern.fullmatch(r['origin_txid']) and 0 < r['origin_height'] < r['spend_height']
    assert isinstance(r['amount_sats'], int) and r['amount_sats'] >= minimum_sats
wide = [{**r, 'amount_sats': 5_000_000_000, 'group': 'Sweep cohort',
         'history': 'First spend of original output'} for r in rows]
wide += [{**r, 'group': 'History checked',
          'history': 'No intervening outgoing spend found for source'} for r in other + more]
wide.sort(key=lambda r: (r['spend_height'], r['txid']), reverse=True)
total = len(wide)
post_scan_count = sum(r['spend_height'] > scan['latest_block'] for r in wide)
post_scan_note = (f' Plus {post_scan_count:,} individually verified records after that block.'
                  if post_scan_count else '')
chain_times = canonical_block_times(wide)
for r in wide:
    key = f"{r['txid']}:{r.get('origin_txid') or r['origin_height']}:{r.get('origin_vout','')}"
    for field, value in origin_details.get(key, {}).items():
        assert field in {'origin_txid','origin_vout','source_address','source_script','origin_outpoints'}
        if r.get(field) is None and value is not None:
            r[field] = value
        elif value is not None:
            assert r[field] == value, (key,field)
    origin_utc = chain_times.get(r['origin_height'])
    r['origin_utc'] = origin_utc
    r['held_seconds'] = int((utc(r['confirmed_utc']) - utc(origin_utc)).total_seconds()) if origin_utc else None
    if r['held_seconds'] is not None:
        assert r['held_seconds'] > 0
    assert r.get('origin_txid') is None or tx_pattern.fullmatch(r['origin_txid'])
    assert r.get('source_address') is None or safe_address.fullmatch(r['source_address'])
    activity = address_index['addresses'].get(r.get('source_address'))
    if activity and activity['first'][0] <= r['origin_height'] <= r['spend_height'] <= activity['latest'][0] <= address_index['through_block']:
        for edge in ('first','latest'):
            height, txid = activity[edge]
            assert txid is None or tx_pattern.fullmatch(txid)
            # Use each endpoint's own block header, not the address index's timestamp.
            assert height in chain_times, (r['source_address'], edge, height)
            r.update({f'address_{edge}_block':height, f'address_{edge}_utc':chain_times[height],
                      f'address_{edge}_txid':txid})
outpoints = [o for r in wide for o in r.get('origin_outpoints') or []]
assert len(outpoints) == len(set(outpoints))
assert len({(r['txid'], r.get('origin_txid'), r.get('origin_vout'), r.get('source_address')) for r in wide}) == total
assert all(re.fullmatch('[0-9a-f]{64}:\\d+', p) for p in outpoints)
btc = f"{sum(r['amount_sats'] for r in wide) / 100_000_000:,.2f}"
first, cutoff = wide[-1], wide[0]
months = sorted({r['confirmed_utc'][:7] for r in wide})
tx_count = len({r['txid'] for r in wide})

def block_link(height):
    return f'<a href="{explorer}/block/{height}">{height:,}</a>'

def span(r, label):
    batch = {x['txid'] for x in wide if x['spend_height'] == r['spend_height']}
    when = datetime_tag(r["confirmed_utc"]) + ' UTC'
    if len(batch) == 1:
        ref = f'<a href="{explorer}/tx/{r["txid"]}">Transaction</a> · Block {block_link(r["spend_height"])}'
    else:
        ref = f'{len(batch):,} listed transactions in block {block_link(r["spend_height"])}'
    return f'<div><dt>{label}</dt><dd>{when}</dd><dd>{ref}</dd></div>'

def tx_link(txid, label):
    assert tx_pattern.fullmatch(txid), txid
    return f'<a href="{explorer}/tx/{txid}">{H(label)}</a>'

def format_btc(sats):
    return f'{sats / 100_000_000:,.2f} BTC'

def render_context_cases(cases, ledger_txids):
    cards = []
    for case in cases:
        assert re.fullmatch('[a-z0-9-]+', case['id'])
        assert safe_address.fullmatch(case['source_address'])
        batches = case['batches']
        assert len(batches) == 4 and sum(b['inputs'] for b in batches) == case['total_input_count']
        assert sum(b['in_sats'] for b in batches) == case['total_input_sats']
        assert sum(b['in_sats'] for b in batches if b['included_in_ledger']) == case['ledger_sats']
        assert case['ledger_sats'] + case['not_in_ledger_sats'] == case['total_input_sats']
        assert [b['included_in_ledger'] for b in batches] == [True, False, False, False]
        assert len({b['common_p2sh'] for b in batches}) == 1
        assert len({b['p2wsh'] for b in batches}) == len(batches)
        assert all(b['included_in_ledger'] == (b['txid'] in ledger_txids) and b['second_hop_txid'] not in ledger_txids
                   and b['second_hop_block'] == b['block'] + 1 for b in batches)
        links = []
        for b in batches:
            link = tx_link(b['txid'], 'Source spend')
            follow = tx_link(b['second_hop_txid'], 'Next-block payout')
            label = 'Counted in ledger' if b['included_in_ledger'] else 'Not counted'
            links.append(f'<li><strong>{format_btc(b["in_sats"])}</strong> · {b["inputs"]:,} inputs · {label}<br>{link} · {follow}</li>')
        source = f'<a href="{explorer}/address/{case["source_address"]}">one source address</a>'
        prior = tx_link(case['prior_outgoing_txid'], 'The June 2011 outgoing')
        cards.append(f'''
<article class="cluster" id="{case['id']}">
<p class="cluster-kind">Individually checked case · Outside the bulk scan</p>
<h3>Four transfers from one address</h3>
<p class="cluster-amount"><strong>{format_btc(case['total_input_sats'])}</strong> moved across four transactions on December 10, 2026 (UTC)</p>
<p>{case['total_input_count']:,} old inputs came from {source}. All four transfers paid the same intermediate address. Each payout moved again in the very next block, to a different output address. That links the handling, not the owner or purpose.</p>
<p>{prior} predates the ledger’s 2014 cutoff. The first {format_btc(case['ledger_sats'])} spend counts; the remaining {format_btc(case['not_in_ledger_sats'])} followed it and are not counted. The second-hop payouts are also not counted.</p>
<details class="cluster-history"><summary>View all four transfers and their next-block payouts</summary><ul>{''.join(links)}</ul></details>
</article>''')
    return ''.join(cards)


def render_clusters(path, ledger_txids):
    data = json.loads(path.read_text())
    snapshot = data['snapshot']
    assert snapshot['through_block'] <= scan['latest_block']
    threshold = snapshot['minimum_downstream_output_sats']
    assert threshold == minimum_sats
    joins = data['verified_later_joins']
    consumed = set()
    for join in joins:
        sources = join['prior_outputs']
        assert len({o['txid'] for o in sources}) == join['direct_spends'] >= 2
        assert sum(o['amount_sats'] for o in sources) == join['linked_sats']
        assert join['total_vin'] >= len(sources)
        for o in sources:
            outpoint = o['txid'], o['vout']
            assert o['txid'] in ledger_txids and o['amount_sats'] >= threshold and outpoint not in consumed
            consumed.add(outpoint)

    allowed_link = re.compile(r'https://(?:mempool\.space/(?:tx|address)/[A-Za-z0-9]+|casascius\.com/fulllist\.txt|findsatoshi\.work/cases/the-genesis-keyring)')
    def source_link(item):
        assert allowed_link.fullmatch(item['url']), item
        return f'<li><a href="{H(item["url"])}">{H(item["label"])}</a></li>'

    older = ''.join(
        f'<li><strong>{H(row["date"])}</strong>: {row["rewards"]} rewards, {format_btc(row["principal_sats"])}. '
        + tx_link(row['txid'], 'Consolidation') + ' · '
        + tx_link(row['followup_txid'], 'Follow-up split') + '</li>'
        for row in data['earlier_reward_batches'])
    cards = []
    for item in data['featured']:
        assert re.fullmatch('[a-z0-9-]+', item['id'])
        links = ''.join(source_link(link) for link in item['links'])
        more = (f'<details class="cluster-history"><summary>Six earlier reward batches</summary><ul>{older}</ul></details>'
                if item['id'] == 'january-mining-rewards' else '')
        if item['id'] == 'october-casascius':
            trace = item['trace']
            assert trace['csv'] == 'october-casascius-trace.csv'
            more = (f'<p class="hint">{trace["original_funding_transactions"]} original funding transactions, '
                    f'{trace["payout_transactions"]} payouts, one consolidation. '
                    f'<a href="{trace["csv"]}" download>Download the {trace["source_outputs"]}-output trace (CSV)</a>.</p>')
        cards.append(f"""
<article class="cluster" id="{item['id']}">
<p class="cluster-kind">{H(item['evidence_level'])}</p>
<h3>{H(item['title'])}</h3>
<p class="cluster-amount"><strong>{format_btc(item['amount_sats'])}</strong> {H(item['amount_basis'])}</p>
<p class="hint">{H(item['period'])}</p>
<p>{H(item['finding'])}</p>
<p class="hint">{H(item['limit'])}</p>
<ul class="cluster-links" aria-label="On-chain evidence">{links}</ul>{more}
</article>""")
    joined = '\n'.join(
        f'<li><div><strong>{format_btc(j["linked_sats"])}</strong> from {j["direct_spends"]} listed spends'
        f'<small>{j["total_vin"]:,} inputs / {j["total_vout"]:,} outputs in the full transaction</small></div>'
        f'<div>{tx_link(j["txid"], "Transaction " + j["txid"][:10] + "…")}'
        f'<small>Block {block_link(j["block_height"])}</small></div></li>'
        for j in joins)
    return f"""
<section class="panel clusters" aria-labelledby="related-clusters">
<h2 id="related-clusters">Possible related clusters</h2>
<p>These are on-chain connections, not identified owners. Spending the same outputs together shows shared handling at that step. A shared destination or repeated pattern is weaker. A custodian, service, or several participants can handle coins together.</p>
<p class="hint">Scope: {snapshot['spend_transactions']:,} listed spends, through block {block_link(snapshot['through_block'])}. The later-join check counts outputs of at least {format_btc(threshold)}. Shared dust is not used as evidence.</p>
<div class="cluster-grid">{''.join(cards)}</div>
{render_context_cases(data.get('context_cases', []), ledger_txids)}
<details class="cluster-history" id="verified-later-joins"><summary>{len(joins)} verified later transactions that joined ledger payouts</summary>
<p class="hint">Amounts count only the linked outputs from separate ledger spends, before the later transaction’s fee. The later transaction may have other inputs. These are links, not a count of owners, and they should not be added to ledger totals.</p>
<ul class="cluster-joins">{joined}</ul>
</details>
<p class="hint"><a href="related-clusters.json">Download cluster evidence (JSON)</a> · <a href="#ledger">Back to the dormant-spend ledger</a></p>
</section>"""

def row(i, r):
    tx = r['txid']; origin = r['origin_height']; height = r['spend_height']; group = r['group']
    source = r.get('source_address')
    ot = r.get('origin_txid')
    spend = r['confirmed_utc']
    start = r['origin_utc']
    age = r['held_seconds']
    amount = f"{r['amount_sats']/100_000_000:,.2f}"
    out = r.get('origin_outpoints') or []
    extra = f'<small>{len(out):,} old inputs</small>' if len(out)>1 else ''
    initial = f'<a href="{explorer}/tx/{ot}" title="Funding transaction {ot}">Block {origin:,}</a>' if ot else f'Block {block_link(origin)}'
    linked_src = f' · <a class="hash" href="{explorer}/address/{source}" title="{source}">{source[:10]}…</a>' if source else ''
    age_label = f'{age/(365.2425*86400):.1f} years' if age is not None else 'Not dated'
    dates = ' '.join([start[:10] if start else '', spend[:10]])
    search = H(f'{origin} {height} {tx} {group.lower()} {dates} {ot or ""} {source or ""}'.lower())
    return (f'<tr data-i="{i}" data-search="{search}" data-group="{group}" data-amount="{r["amount_sats"]}" data-held="{age if age is not None else -1}">'
            f'<td data-label="First old funding">{datetime_tag(start, True) if start else "Date not indexed"}'
            f'<small>{initial}</small></td>'
            f'<td data-label="Recorded spend">{datetime_tag(spend, True)}'
            f'<small><a class="hash" href="{explorer}/tx/{tx}" title="Spend transaction {tx}">{tx[:10]}…</a> · {height:,}</small></td>'
            f'<td data-label="BTC">{amount}{extra}</td><td data-label="Time held">{age_label}</td>'
            f'<td data-label="Verification">{group}<small><button type="button" class="record-trigger" hidden>View details</button>{linked_src}</small></td></tr>')

# Sort the rendered ledger without changing the chronological export or row IDs.
display_order = sorted(range(total), key=lambda i: -wide[i]['amount_sats'])
t = '\n'.join(row(i, wide[i]) for i in display_order)
cluster_input = root / 'related-clusters.json'
clusters = render_clusters(cluster_input, {r['txid'] for r in wide})
desc = f'Bitcoin spends of at least {minimum_btc} BTC after no outgoing spend since 2009–2013. See funding and spend dates, time held, and on-chain transaction details.'
html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dormant Bitcoin Spends | Apple Lamps</title><meta name="description" content="{H(desc)}"><link rel="canonical" href="{pages}"><meta property="og:title" content="Dormant Bitcoin Spends"><meta property="og:description" content="{H(desc)}"><meta property="og:url" content="{pages}"><meta name="twitter:card" content="summary"><link rel="icon" href="favicon.svg"><link rel="stylesheet" href="styles.css?v=ledger-6"><script src="app.js?v=ledger-7" defer></script></head>
<body><header class="mast"><span class="eyebrow">Bitcoin / On-chain record</span><a href="https://x.com/lamps_apple">Apple Lamps</a></header><main>
<section class="hero"><span class="stamp">Tracking window: January–December 2026 · UTC</span><h1>Dormant Bitcoin Spends</h1><p class="dek"><strong>At least {minimum_btc} BTC, with no outgoing spend since 2009–2013.</strong> Incoming deposits don’t break dormancy. Neither a mining reward nor a matching sweep pattern is required.</p><p class="hint">Block scan through {block_link(scan['latest_block'])} ({scan_time} UTC).{post_scan_note} This is a verified snapshot, not a live feed.</p><nav class="page-sections" aria-label="On this page"><a href="#ledger">Dormant-spend ledger</a><a href="#related-clusters">Possible related clusters</a></nav></section>
<div class="numbers"><div class="stat"><span class="big">{btc}</span><span class="units">BTC in listed inputs</span></div><div class="stat"><span class="big">{total:,}</span><span class="units">Source records</span></div><div class="stat"><span class="big">{tx_count:,}</span><span class="units">Spend transactions</span></div></div>
<section class="panel" aria-labelledby="ledger"><h2 id="ledger">Dormant-spend ledger</h2>
<dl class="ledger-range">{span(first, "First listed spend")}{span(cutoff, "Latest listed spend")}</dl>
<p class="hint">Each row traces the oldest qualifying funding in a record to the spend that moved those old coins. These dates aren’t the first or last activity for the entire address. Amounts count qualifying old inputs, not wallet balances. The minimum is {minimum_btc} BTC, with no upper limit.</p>
<div class="controls"><label id="filter-label" for="filter" hidden>Search ledger</label><input id="filter" type="search" placeholder="Address, date, block, or txid" hidden><label class="visually-hidden" for="group">Verification group</label><select id="group" hidden><option value="">All groups</option><option>History checked</option><option>Sweep cohort</option></select><label class="visually-hidden" for="sort">Sort ledger</label><select id="sort" hidden><option value="newest">Newest spends</option><option value="oldest">Oldest spends</option><option value="held">Longest held</option><option value="largest" selected>Most BTC</option></select><div class="page-size" id="page-size-control" hidden><label for="page-size">Rows per page</label><select id="page-size"><option value="25" selected>25</option><option value="50">50</option><option value="100">100</option><option value="150">150</option></select></div><a href="dormant-spends.csv" download>CSV</a><a href="dormant-spends.json">JSON</a></div>
<div class="ledger-pager" id="ledger-pager" hidden>
<p id="shown" role="status" aria-live="polite" aria-atomic="true"></p>
<nav aria-label="Ledger pages"><button type="button" id="previous-page" aria-controls="rows" disabled>Previous</button><span id="page-number"></span><button type="button" id="next-page" aria-controls="rows">Next</button></nav>
</div>
<noscript><p class="hint">All {total:,} records are in the scrollable panel and the downloads above. Turn on JavaScript to search, sort, or change pages.</p></noscript>
<div class="ledger-scroll" id="ledger-scroll" role="region" aria-label="Scrollable dormant-spend records" tabindex="0">
<table class="ledger"><thead><tr><th scope="col">First old funding</th><th scope="col">Recorded spend</th><th scope="col">BTC moved</th><th scope="col">Time held</th><th scope="col">Verification</th></tr></thead><tbody id="rows">{t}</tbody></table>
<p class="ledger-empty hint" id="ledger-empty" hidden>No records match this search.</p>
</div></section>
{clusters}
<section class="panel methods"><h2>How we classify spends</h2><details><summary>Dormancy checks</summary><p>For the {len(other)+len(more):,} history-checked records, earlier outgoing spends in 2014 or later disqualify a source. Older outgoing transactions and incoming deposits can still exist. The {n} sweep-cohort records establish the first spend of the original 50 BTC output, not complete address history.</p><p>Time held is the interval from the oldest qualifying input’s block timestamp to the spending block’s timestamp. Read it as the age of that input, not the length of total address inactivity. Dates in the ledger and address history use the timestamp in each confirmed block’s header. The funding dates come from the <a href="{origin_index['source_url']}">public Bitcoin block data</a>.</p></details>
<details><summary>Archived sweep cohort: {n} records</summary><p>Those spends shared a transaction format and co-spent both the 546-sat and 548-sat deposits associated with each mining key. The original sweep is archived here for reference. A pattern match does not identify an owner.</p><p><a href="sweeps.csv" download>Sweep-only CSV</a> · <a href="sweeps.json">Sweep-only JSON</a></p></details></section>
<dialog id="record-dialog" aria-labelledby="record-title"><div class="dialog-head"><h2 id="record-title">Transaction details</h2><form method="dialog"><button type="submit">Close</button></form></div><div id="record-body" aria-live="polite"></div></dialog>
</main><footer>Maintained by <a href="https://x.com/lamps_apple">Apple Lamps</a> · Last verified snapshot, not a live feed.</footer></body></html>"""
(doc / 'index.html').write_text(html, encoding='utf-8')
(doc / 'related-clusters.json').write_bytes(cluster_input.read_bytes())
(doc / 'october-casascius-trace.csv').write_bytes((root / 'october-casascius-trace.csv').read_bytes())
(doc / 'sweeps.json').write_text(json.dumps(v, indent=2) + '\n')
with (doc / 'sweeps.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, lineterminator='\n', fieldnames=['origin_height','spend_height','confirmed_utc','txid','destination_sats','status'])
    w.writeheader()
    w.writerows(rows)

fields = ['origin_height','origin_txid','origin_vout','origin_outpoints','source_script','source_address',
          'amount_sats','spend_height','confirmed_utc','txid','group','history','origin_utc','held_seconds',
          'address_first_block','address_first_utc','address_first_txid',
          'address_latest_block','address_latest_utc','address_latest_txid']
export = [{field: r.get(field) for field in fields} for r in wide]
meta = {'cutoff':cutoff['spend_height'],'cutoff_utc':cutoff['confirmed_utc'],
        'latest_listed_block':cutoff['spend_height'],'latest_listed_utc':cutoff['confirmed_utc'],
        'latest_listed_txids':sorted({r['txid'] for r in wide if r['spend_height']==cutoff['spend_height']}),
        'first_listed_block':first['spend_height'],'first_listed_utc':first['confirmed_utc'],
        'first_listed_txids':sorted({r['txid'] for r in wide if r['spend_height']==first['spend_height']}),
        'minimum_sats_inclusive':minimum_sats,'minimum_sats_exclusive':minimum_sats-1,
        'maximum_sats_inclusive':None,'block_scan':scan,
        'window_start':'2026-01-01','window_end':'2026-12-31','coverage':'partial',
        'address_activity_through_block':address_index['through_block']}
# Keep the download readable and avoid repeating indentation for large input lists.
with (doc / 'dormant-spends.json').open('w') as f:
    f.write(json.dumps(meta, indent=2)[:-2] + ',\n  "records": [\n')
    f.write(',\n'.join('    ' + json.dumps(r, separators=(',',':')) for r in export))
    f.write('\n  ]\n}\n')
with (doc / 'dormant-spends.csv').open('w', newline='') as f:
    w = csv.DictWriter(f, lineterminator='\n', fieldnames=fields)
    w.writeheader()
    w.writerows({**r, 'origin_outpoints': ';'.join(r['origin_outpoints'] or [])} for r in export)
