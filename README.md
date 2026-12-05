# Bitcoin Mining Sweep Tracker

A dated, independently verifiable record of one transaction pattern on Bitcoin. The public build is confined to `docs/`, which contains only public-chain facts. The repository is private; GitHub Pages serves the site publicly.

The tracker counts one 50 BTC issuance for each distinct original mining reward, not gross transactions or balances. Separate old-reward spends are outside this tracker. Matching a pattern does not identify a person or establish ownership.

Build: `python3 scripts/build.py`. Update `data.json` only after auditing new exact outpoints and checking destination outspends. Record the verified cutoff and per-output status; don't extrapolate an old lookup. Publish GitHub Pages from `main:/docs`. The page displays the dated snapshot, not a real-time feed.

Checks: `python3 tests/check.py` compares the no-JavaScript ledger with its CSV and JSON exports. To check the responsive rendering and search, serve `docs/` with `python3 -m http.server 8875 -d docs` and run `node tests/browser.cjs` with Playwright installed.
