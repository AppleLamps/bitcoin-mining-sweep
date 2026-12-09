# Dormant Bitcoin Spends
[Live ledger](https://applelamps.github.io/bitcoin-mining-sweep/)

The ledger tracks spends of at least 1.00 BTC from sources with no outgoing spend since 2009–2013. The threshold applies to the sum of eligible old inputs from one source in one spending transaction, not to the whole transaction or address balance. There is no upper amount cutoff. Incoming deposits do not disqualify a source. Mining rewards and ordinary transfers are both in scope; a sweep fingerprint is not required.

The January–December 2026 tracking window is still being filled in. The seed December snapshot contains 184 first spends of original 50 BTC outputs sharing the sweep pattern, and six separate spends additionally checked for earlier outgoing activity on the keys' standard addresses. Additional independently checked ledger entries are saved in verified-additions.json. On December 9, a bulk block scan from August 1 through block 979,453 verified 692 additions, including 667 at 1.00–10.00 BTC. The last scanned block is tracked independently of the latest qualifying spend on the site. Later December blocks are not covered by that scan. A second scan of January 1 through August 31 verified 948 more records after removing the August overlap. See scan-coverage.json for the published scan scope.

Build with `python3 scripts/build.py`. GitHub Pages publishes `main:/docs`. The main exports are `dormant-spends.csv` and `dormant-spends.json`; the original 184-record sweep-only exports are unchanged. Run `python3 tests/check.py` to verify the static ledger against the exports.

## Transaction details

The first and latest listed spends are shown above the ledger. Each history row links the earliest qualifying funding transaction, or its block, to the transaction that spent those inputs. It shows both UTC timestamps, the time held, source address when indexed, and the original outputs where available. Address links lead to full public explorer history; the dates in a ledger row are not the address’s first or last transaction.

`origin-block-times.json` maps funding blocks to UTC timestamps from [AWS Public Bitcoin Blockchain Data](https://registry.opendata.aws/aws-public-blockchain/). `ledger-origin-details.json` supplies missing funding transaction references and source details from exact public outputs and previously verified sweep receipts. The broader CSV and JSON include `origin_utc` and `held_seconds`; sweep-only exports are unchanged.

Where the cached explorer history accounts for every indexed transaction of a source address, the row details and downloads separately list first and latest confirmed address activity through the indexed block cutoff. This is the history of that address, not of a whole wallet. An ambiguous endpoint within a single block links to the block rather than assigning an unverified transaction order. Other sources link to the explorer where a standard address is known. All timestamps use the actual confirming block header, not timestamps from the cached address history. The build joins each endpoint to its own block height using verified funding and spend times, plus the raw header receipts in `address-block-headers.json` for other heights. This preserves cases where the last recorded address activity is a different transaction from the tracked spend.

## Possible related clusters

The public section at `#related-clusters` highlights verified funding and spending paths without assigning ownership. `related-clusters.json` records the evidence scope, featured examples, and exact prior outputs in 38 later merges drawn from the ledger snapshot at block 979,453. Only prior outputs of at least 1 BTC count toward a later merge. A shared receiver or transaction pattern is not an identity claim, and later flows are not added to ledger totals.

The interactive ledger starts with 25 records per page, with 50, 100, and 150 available. Search, group filters, and sorting apply to the full ledger before paging. The panel keeps its own scroll position separate from the rest of the page. Without JavaScript all records remain available inside the same bounded panel.
