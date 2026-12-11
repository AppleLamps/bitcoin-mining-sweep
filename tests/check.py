import csv,json
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'docs'
class Ledger(HTMLParser):
 def __init__(self):
  super().__init__(); self.groups=[];self.tx_links=[];self.indices=[];self.amounts=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if tag=='tr' and 'data-search' in d:
   self.groups.append(d['data-group']);self.tx_links.append(d['data-search'].split()[2])
   self.indices.append(int(d['data-i']));self.amounts.append(int(d['data-amount']))
def load(name):
 data=json.loads((root/f'{name}.json').read_text())
 with (root/f'{name}.csv').open(newline='') as f: export=list(csv.DictReader(f))
 assert [r['txid'] for r in data['records']]==[r['txid'] for r in export]
 return data,export
data,export=load('dormant-spends')
page=(root/'index.html').read_text()
p=Ledger();p.feed(page)
rows=data['records']
assert '<option value="largest" selected>Most BTC</option>' in page
assert p.indices==sorted(range(len(rows)),key=lambda i:-rows[i]['amount_sats'])
assert [(rows[i]['txid'],rows[i]['group'],rows[i]['amount_sats']) for i in p.indices]==list(zip(p.tx_links,p.groups,p.amounts))
assert all(r['amount_sats']==int(c['amount_sats']) for r,c in zip(rows,export))
sweeps,_=load('sweeps')
assert {r['txid'] for r in rows if r['group']=='Sweep cohort'}=={r['txid'] for r in sweeps['records']}
assert len(rows)>=190 and p.groups.count('History checked')>=6
assert data['minimum_sats_inclusive']==100_000_000
assert data['maximum_sats_inclusive'] is None
assert 'with no upper limit' in page
largest='34eaa4c664e1cbfbfa89fc2a6d4a342a1a11496f496cb2347f98d74fd414a524'
assert any(r['txid']==largest and r['amount_sats']==210_000_000_000 for r in rows)
assert data['minimum_sats_exclusive']==data['minimum_sats_inclusive']-1
assert all(r['amount_sats']>=data['minimum_sats_inclusive'] for r in rows)
one_btc='7978d946bef173f16c2ed9ed842b2be07b2420401a4011bc198240d19d8a3a00'
edge=[r for r in rows if r['txid']==one_btc]
assert len(edge)==5 and len({r['source_address'] for r in edge})==5
assert all(r['amount_sats']==100_000_000 for r in edge)
assert data['block_scan']['latest_block']>=data['block_scan']['first_block']
assert f"{data['block_scan']['latest_block']:,}" in page
assert all(';'.join(r['origin_outpoints'] or [])==c['origin_outpoints'] for r,c in zip(rows,export))
assert len({o for r in rows for o in r['origin_outpoints'] or []})==sum(len(r['origin_outpoints'] or []) for r in rows)
assert 'January–December 2026' in page and 'At least 1.00 BTC' in page and '2009–2013' in page and 'ghp_' not in page
print(f'{len(rows)} spends match the combined HTML, CSV and JSON; all {len(sweeps["records"])} sweep records preserved')

assert len(rows)>=2156
assert data['first_listed_block']==min(r['spend_height'] for r in rows)
assert data['latest_listed_block']==max(r['spend_height'] for r in rows)
for side in ('first','latest'):
 endpoint=[r for r in rows if r['spend_height']==data[f'{side}_listed_block']]
 assert {r['confirmed_utc'] for r in endpoint}=={data[f'{side}_listed_utc']}
 assert sorted({r['txid'] for r in endpoint})==data[f'{side}_listed_txids']
assert 'First listed spend' in page and 'Latest listed spend' in page
assert page.count('data-label="First old funding"')==len(rows)
def t(s): return datetime.fromisoformat(s)
dated=0
for r,c in zip(rows,export):
 if not r['origin_utc']:
  assert r['held_seconds'] is None and c['origin_utc']==c['held_seconds']==''
  continue
 dated+=1
 assert t(r['origin_utc']).year in range(2009,2014)
 assert r['held_seconds']==int((t(r['confirmed_utc'])-t(r['origin_utc'])).total_seconds())>0
 assert r['origin_utc']==c['origin_utc'] and r['held_seconds']==int(c['held_seconds'])
assert dated>=2156
assert all(r['origin_txid'] and r['origin_outpoints'] and r['source_address'] for r in rows if r['group']=='Sweep cohort')
print(f'{dated} dated origins; both endpoints and exact holding intervals verified')

# All views use the same canonical header time for a given block height.
clocks={}
addresses=set()
for r,c in zip(rows,export):
 for h,when in ((r['origin_height'],r['origin_utc']), (r['spend_height'],r['confirmed_utc']),
                (r['address_first_block'],r['address_first_utc']),
                (r['address_latest_block'],r['address_latest_utc'])):
  if h is None or when is None:
   continue
  stamp=t(when)
  assert stamp.tzinfo is not None
  assert clocks.setdefault(h,stamp)==stamp, (h,when,clocks[h])
 for side in ('first','latest'):
  for part in ('block','utc','txid'):
   field=f'address_{side}_{part}'
   assert ('' if r[field] is None else str(r[field]))==c[field],field
 if r['address_latest_block'] is not None:
  addresses.add(r['source_address'])
  assert r['address_first_block']<=r['origin_height']<=r['spend_height']<=r['address_latest_block']<=data['address_activity_through_block']

# Regression: the old address timestamp previously moved this same tx across midnight.
midnight=next(r for r in rows if r['txid']=='52ea054bf29fb6370d1a25e776ae17cfe1a8cec8e93136bec9782aca007df715')
assert midnight['address_latest_txid']==midnight['txid']
assert midnight['address_latest_utc']==midnight['confirmed_utc']=='2026-07-17T00:53:26+00:00'
later=next(r for r in rows if r['source_address']=='1NB3ZXxs3vfq1hRhuSAZ3zPdQNrXBQB6ZX')
assert later['address_latest_txid']=='aa4cc0e99d2f9c4f1591a8f4b53b78309330c96e7181d129b1d8ff44f25ff413'
assert later['address_latest_block']==979242>later['spend_height']
assert t(later['address_latest_utc'])>t(later['confirmed_utc'])
print(f'Block-header timestamps agree across the ledger and {len(addresses)} address histories')

# Check the public section's anchors, evidence links, and snapshot totals.
assert 'href="#related-clusters"' in page and '<h2 id="related-clusters">Possible related clusters</h2>' in page
evidence=json.loads((root/'related-clusters.json').read_text())
assert (root/'related-clusters.json').read_bytes()==(root.parent/'related-clusters.json').read_bytes()
snapshot=evidence['snapshot']
assert snapshot['through_block']<=data['block_scan']['latest_block']
snapshot_rows=[r for r in rows if r['spend_height']<=snapshot['through_block']]
assert snapshot['spend_transactions']==len({r['txid'] for r in snapshot_rows})
assert snapshot['source_records']==len(snapshot_rows)
assert len(evidence['featured'])==5 and len(evidence['verified_later_joins'])==38
assert '38 verified later transactions that joined ledger payouts' in page
assert sorted(x['linked_sats'] for x in evidence['verified_later_joins'])==[x['linked_sats'] for x in evidence['verified_later_joins']][::-1]
for f in evidence['featured']:
 assert f'id="{f["id"]}"' in page
 assert f'{f["amount_sats"]/100_000_000:,.2f} BTC' in page
 assert all(f'href="{j["url"]}"' in page for j in f['links'])
assert all(f'href="https://mempool.space/tx/{j["txid"]}"' in page for j in evidence['verified_later_joins'])
assert len(evidence['earlier_reward_batches'])==6
assert sum(h['principal_sats'] for h in evidence['earlier_reward_batches'])==1_000_000_000_000
print('Five featured clusters, 38 verified joins, and six historical batches match the public section')

# Check that the expanded case reconciles without counting subthreshold inputs in the ledger.
case=next(f for f in evidence['featured'] if f['id']=='october-casascius')
trace=case['trace']
trace_path=root/trace['csv']
assert trace_path.read_bytes()==(root.parent/trace['csv']).read_bytes()
with trace_path.open(newline='') as f:
 trace_rows=list(csv.DictReader(f))
assert len({r['origin_outpoint'] for r in trace_rows})==len({r['source_address'] for r in trace_rows})==len(trace_rows)==trace['source_outputs']==93
assert len({r['origin_outpoint'].split(':')[0] for r in trace_rows})==trace['original_funding_transactions']==5
in_ledger=[r for r in trace_rows if r['already_in_ledger']=='true']
below=[r for r in trace_rows if r['already_in_ledger']=='false']
assert len(in_ledger)==trace['ledger_source_outputs']==35 and {r['principal_sats'] for r in in_ledger}=={'100000000'}
assert len(below)==trace['below_minimum_source_outputs']==58 and {r['principal_sats'] for r in below}=={'50000000'}
case_join=next(j for j in evidence['verified_later_joins'] if f'/tx/{j["txid"]}' in case['links'][0]['url'])
ledger_trace={(r['payout_txid'],int(r['payout_vout'])):int(r['payout_sats']) for r in in_ledger}
all_payouts={(r['payout_txid'],int(r['payout_vout'])):int(r['payout_sats']) for r in trace_rows}
assert len({(r['payout_txid'],r['payout_vout'],r['payout_sats']) for r in trace_rows})==len(all_payouts)==trace['payout_transactions']==case_join['total_vin']==25
assert len(ledger_trace)==trace['ledger_payout_transactions']==case_join['direct_spends']==4
assert ledger_trace=={(r['txid'],r['vout']):r['amount_sats'] for r in case_join['prior_outputs']}
assert sum(ledger_trace.values())==trace['ledger_payout_sats']==case_join['linked_sats']
assert sum(int(r['principal_sats']) for r in trace_rows)==case['amount_sats']==6_400_000_000
assert case['amount_sats']+trace['other_input_sats']-trace['payout_fee_sats']==sum(all_payouts.values())
assert sum(all_payouts.values())-trace['merge_fee_sats']==trace['merge_output_sats']==6_400_272_393
assert 'Download the 93-output trace (CSV)' in page and f'href="{trace["csv"]}" download' in page
print('October case reconciles 93 original outputs and 25 payouts with unchanged ledger-linked totals')

# Individually verified spends beyond the scan do not imply new contiguous coverage.
case = next(c for c in evidence['context_cases'] if c['id']=='december-10-consolidation')
post = {r['txid']:r for r in rows if r['spend_height'] > data['block_scan']['latest_block']}
first_transfer = case['batches'][0]['txid']
reward_tx = '21d712fe906a718925f30bd3ba94d6f31313457578a78c690f4199fb1316f7d3'
new_rows = {
    '806656f71e1bf809d55ef985a685d88c709f7786dc760a104ffb9c75ab5a3507': (979472, 4000000000, 3, 499550998),
    'a03abed70b5e01971949a63b68ac86826551a3bbb4084982074dc5cabf83609e': (979482, 100000000, 1, 498640173),
    '72ec6d746dfa484d731a78b13350e559c674fd7c4944989374f0e34fc0ae8f16': (979460, 100000000, 1, 480378872),
}
assert set(post) == {first_transfer, reward_tx, *new_rows}
for txid, (height, sats, count, seconds) in new_rows.items():
    row = post[txid]
    assert row['group'] == 'History checked'
    assert (row['spend_height'], row['amount_sats'], len(row['origin_outpoints']), row['held_seconds']) == (height, sats, count, seconds)
assert data['block_scan']['latest_block'] == 979453
assert post[reward_tx]['origin_height'] == 68426 and post[reward_tx]['spend_height'] == 979531
assert post[reward_tx]['held_seconds'] == 517615604
assert post[reward_tx]['amount_sats'] == 5000000000
assert post[first_transfer]['origin_height'] == 98570 and post[first_transfer]['spend_height'] == 979491
assert len(post[first_transfer]['origin_outpoints']) == 500
assert post[first_transfer]['amount_sats'] == case['ledger_sats'] == 32164000000
assert [b['txid'] in post for b in case['batches']] == [True,False,False,False]
assert case['total_input_sats'] == 56823000000 and case['not_in_ledger_sats'] == 24659000000
assert 'Plus 5 individually verified records after that block.' in page
assert 'id="december-10-consolidation"' in page
print('Five beyond-scan rows and four related payouts reconcile without double-counting')
