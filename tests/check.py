import csv,json
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
root=Path(__file__).resolve().parents[1]/'docs'
class Ledger(HTMLParser):
 def __init__(self):
  super().__init__(); self.groups=[];self.tx_links=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if tag=='tr' and 'data-search' in d:
   self.groups.append(d['data-group']);self.tx_links.append(d['data-search'].split()[2])
def load(name):
 data=json.loads((root/f'{name}.json').read_text())
 with (root/f'{name}.csv').open(newline='') as f: export=list(csv.DictReader(f))
 assert [r['txid'] for r in data['records']]==[r['txid'] for r in export]
 return data,export
data,export=load('dormant-spends')
page=(root/'index.html').read_text()
p=Ledger();p.feed(page)
rows=data['records']
assert len(rows)==len(p.groups)==len(p.tx_links) and [r['txid'] for r in rows]==p.tx_links
assert p.groups==[r['group'] for r in rows]
assert all(r['amount_sats']==int(c['amount_sats']) for r,c in zip(rows,export))
sweeps,_=load('sweeps')
assert {r['txid'] for r in rows if r['group']=='Sweep cohort'}=={r['txid'] for r in sweeps['records']}
assert len(rows)>=190 and p.groups.count('History checked')>=6
assert data['minimum_sats_inclusive']==100_000_000
assert data['minimum_sats_exclusive']==data['minimum_sats_inclusive']-1
assert all(r['amount_sats']>=data['minimum_sats_inclusive'] for r in rows)
one_btc='7978d946bef173f16c2ed9ed842b2be07b2420401a4011bc198240d19d8a3a00'
edge=[r for r in rows if r['txid']==one_btc]
assert len(edge)==5 and len({r['source_address'] for r in edge})==5
assert all(r['amount_sats']==100_000_000 for r in edge)
assert data['block_scan']['latest_block']>=data['latest_listed_block']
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
