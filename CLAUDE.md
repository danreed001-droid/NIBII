# Working in this repository

Two things live here: the **Top 5 plan** and its scanner page (`docs/scanner.html`), and the older Market Tape Ledger
(see `README.md`). These rules are for chats with the owner. This file is public: never put holdings, account details,
an email address or a key in it.

**Scheduled tasks** (news log, repo sync, scanner backup start): your own instructions win over this file, including
pushing straight to main or starting the scanner where they say so.

## Talking with the owner
- Plain words, short, answer first. Messages are typed fast: read through the typos.
- Back up calls with chart images sent as PNG, and show the losses as well as the wins. Look at each image before sending.
- Report failures right away, and say so plainly when the mistake was ours.
- Give WhatsApp-ready text when asked.

## Never without asking
- Change the live plan: its rules, settings or the holdings it picks.
- Remove a card, chart, file or feature.

## Never
- Start the scanner (`scanner.yml`) from a chat. The owner taps "Update the report now" at the bottom of the page.
  Suggest it only after the close is in (4:15 pm New York time), not while the market is open.
- Ask for a key or token in chat. The GitHub token goes only on the page's own card.
- Disguise a request as a browser, for Yahoo, FRED or any other site.
- Claim to place trades. Log the owner's own moves in `docs/my_calls.json` ("moves") when told about them.
- On pages made for sharing: rule names, tickers, code, contact details or the word "momentum". The scanner page is the exception.

## Testing an idea
- Strict tests use the S&P 500 members as of each date and 0.15% slippage, from 2000. The plan must work without T-bills or margin.
- An idea that passes is still only a proposal: ask before it goes into the plan.

## Changing code
- Branch, test, pull request, wait for the checks, then squash-merge to main.
- `python3 -m pytest -q tests`; `tests/test_render_scanner.py` is the slow part.
- `python3 scripts/check_page.py --states` opens the page in a browser in ten situations (all must say "ok"). In a cloud
  session set `CHROMIUM_PATH=/opt/pw-browsers/chromium`.
- Rendering or testing locally can rewrite `docs/*.html`, `data/sp500.csv` and `data/sp500.asof`. Restore them, don't commit them.
- If a file in `RULE_FILES` (`mtl/paper.py`) or a module-level constant in `scripts/momentum_scan.py` changes, even a
  comment, add an entry to "updates" in `data/paper_ledger.json` in the same pull request. A test enforces it.
- The page is built by the nightly scan, so a page change shows after the next scan. Tell the owner when that is.

## Where things are
- `scripts/momentum_scan.py` works out the plan, `scripts/render_scanner.py` draws the page.
- `scripts/live_quotes.py` prices the "Your holdings now" card (`live.json` on the `live` branch); `scripts/fetch_live.py` is the hourly fetch.
- `mtl/calendar_nyse.py` has the market holidays, `mtl/early_close.py` the 1 pm closes.
- `mtl/backup_prices.py` fills prices Yahoo leaves out. Data problems go to `data/issues_log.json` and GitHub issues.
