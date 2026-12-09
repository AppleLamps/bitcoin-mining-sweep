# Dormant Bitcoin Spends
[Live ledger](https://applelamps.github.io/bitcoin-mining-sweep/)

The ledger tracks spends of at least 1.00 BTC from sources with no outgoing spend since 2009–2013. The threshold applies to the sum of eligible old inputs from one source in one spending transaction, not to the whole transaction. Incoming deposits do not disqualify a source. Mining rewards and ordinary transfers are both in scope; a sweep fingerprint is not required.

The January–December 2026 tracking window is still being filled in. The seed December snapshot contains 184 first spends of original 50 BTC outputs sharing the sweep pattern, and six separate spends additionally checked for earlier outgoing activity on the keys' standard addresses. Additional independently checked ledger entries are saved in verified-additions.json. On December 9, a bulk block scan from August 1 through block 979,453 verified 692 additions, including 667 at 1.00–10.00 BTC. The last scanned block is tracked independently of the latest qualifying spend on the site. Later December blocks are not covered by that scan. A second scan of January 1 through August 31 verified 948 more records after removing the August overlap. See scan-coverage.json for the published scan scope.

Build with `python3 scripts/build.py`. GitHub Pages publishes `main:/docs`. The main exports are `dormant-spends.csv` and `dormant-spends.json`; the original 184-record sweep-only exports are unchanged. Run `python3 tests/check.py` to verify the static ledger against the exports.
