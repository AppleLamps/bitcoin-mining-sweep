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
assert all(r['amount_sats']>1_000_000_000 for r in rows)
assert 'August–December 2026' in page and 'More than 10 BTC' in page and '2009–2013' in page and 'ghp_' not in page
print(f'{len(rows)} spends match the combined HTML, CSV and JSON; all {len(sweeps["records"])} sweep records preserved')
