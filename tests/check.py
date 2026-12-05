import csv,json
from html.parser import HTMLParser
from pathlib import Path
root=Path(__file__).resolve().parents[1]
class Ledger(HTMLParser):
 def __init__(self):
  super().__init__(); self.rows=0;self.tx_links=[]
 def handle_starttag(self,tag,attrs):
  d=dict(attrs)
  if tag=='tr' and 'data-search' in d:self.rows+=1
  if tag=='a' and d.get('href','').startswith('https://mempool.space/tx/'):self.tx_links.append(d['href'].split('/')[-1])
data=json.loads((root/'docs/sweeps.json').read_text())
with (root/'docs/sweeps.csv').open(newline='') as f: export=list(csv.DictReader(f))
page=(root/'docs/index.html').read_text()
p=Ledger();p.feed(page)
n=len(data['records']); ids=[r['txid'] for r in data['records']]
assert ids==[r['txid'] for r in export]==p.tx_links
assert p.rows==n and n==len(set(ids))
assert f'{n*50:,}' in page and f"{data['cutoff']:,}" in page
assert all(int(b['destination_sats'])==a['destination_sats'] for a,b in zip(data['records'],export))
assert 'ghp_' not in page
print(f'HTML, CSV and JSON agree on {n} exact rewards')
