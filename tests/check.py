import csv,json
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
