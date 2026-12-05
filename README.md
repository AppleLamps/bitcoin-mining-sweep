# Dormant Bitcoin Spends
[Live ledger](https://applelamps.github.io/bitcoin-mining-sweep/)

The ledger tracks spends over 10 BTC from sources with no outgoing spend since 2009–2013. Incoming deposits do not disqualify a source. Mining rewards and ordinary transfers are both in scope; a sweep fingerprint is not required.

The August–December 2026 tracking window is still being filled in. The seed December snapshot contains 184 first spends of original 50 BTC outputs sharing the sweep pattern, and six separate spends additionally checked for earlier outgoing activity on the keys' standard addresses. Additional independently checked ledger entries are saved in verified-additions.json. This is not a complete count for the window.

Build with `python3 scripts/build.py`. GitHub Pages publishes `main:/docs`. The main exports are `dormant-spends.csv` and `dormant-spends.json`; the original sweep-only exports remain available. Run `python3 tests/check.py` to verify the static ledger against the exports.
