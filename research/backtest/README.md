# Backtest engine (track record refresh)

The dashboard's growth chart and year table (`data/track_record.json`) come from this point-in-time backtest,
not from the scanner's replay. The replay uses today's S&P 500 and Nasdaq-100 members, so it never holds a
stock that later dropped out and looks better than it should. This backtest uses:

- the stocks in the S&P 500 at each date that have price history (EP and CPWR are left out because their
  tickers were reused). Since Oct 26, 2026 the member lists are the real daily ones (`data/sp500_history.csv`,
  1996 on; `membership.py` applies them after the universe load), not the ones rebuilt from Wikipedia's change
  table, which is close to complete only from 2007: in 2000 only 289 of the 493 rebuilt members were right, so the
  old backtest could buy companies years before they joined. Former members Yahoo no longer carries come from
  Tiingo (`data/sp500_delisted.json.gz`, 147 series; series that turned out to be other companies' histories are left
  out) and renamed tickers are mapped (`data/sp500_renames.json`; a renamed company whose series starts partway through
  its stretch in the index is priced from that start). Priced members: 275 of 493 in 2000, 321 of 496 in 2005, 410 of 499
  in 2010, 450 of 500 in 2015, 491 of 505 in 2020 and 499 of 503 in 2025. Most of the rest went bankrupt or were bought out before 2010 (Enron, WorldCom,
  Lehman...), so the early years are still somewhat flattered; results from 2010 on rest on nearly complete data;
- news gaps, and 0.15% slippage on every trade;
- TLT and GLD extended back with a long Treasury fund and gold futures for the years before they existed.

It starts on Jan 3, 2000. After the backtest's last day, `scripts/render_scanner.py` carries each line forward
with the scanner's daily moves.

## When it runs

The **Track record refresh** workflow (`.github/workflows/track-refresh.yml`) runs every 3 months, on Jan 5,
Apr 5, Jul 5 and Oct 5. It also runs from the **Refresh now** button at the bottom of the dashboard, which opens
the workflow on GitHub (tap **Run workflow**). A run takes about 15 minutes:

1. Rerun the backtest (`refresh.sh`).
   Only finished sessions count (`sessions.py`): a run started while the market is open leaves that day out.
2. Compare the new numbers with the published ones (`compare_track.py`). If the default plan's return a year
   moved more than 3 points, or its worst drop more than 5, it stops without publishing, because that means
   something changed in the data or the engine. Run it with **Publish even if the numbers moved a lot** ticked
   to publish anyway.
3. Rank today's stocks, render `docs/scanner.html` and `docs/events.html`, and push them with
   `data/track_record.json` and `data/plan_history.json` to main.

Since Oct 14, 2026 the narrow-market warning is read from the equal-weight index's full history (2003 on),
so the backtest includes the three cash weeks of 2006–07 that the original audit missed. That took about half
a point a year off: the default made about 36% a year from 2000. Its worst drop became −33% (May to
Oct 2006, when two of those cash weeks held gold as it fell), from −31% in 2001–02. Two runs on Oct 14, 2026
differed by 0.4 points. Yahoo's dividend-adjusted prices differ slightly from one download to the next, and that
flipped one close call between stocks, gold and bonds in Oct 2001; the difference then compounds over 25 years. So
read the figure as accurate to about half a point. Boost 100% and the plain top 5 came out the same both times.

Since Oct 14, 2026 the default (`NBup`) includes the rebound rule (`mtl/rebound.py`): while SPY is 12%+ under its
63-session high, gold or bonds is up 2%+ since that high and SPY's daily chart has made a higher low, it holds the
Boost list over every other rule. The refresh that day put the default at 37.2% a year from 2000 (worst drop −33%),
up from 36.0%; the audit data gives 37.8% vs 36.5% without it. `NBpre` is the default before the rule.

Since Oct 16, 2026 the default (`NBup`) also has the fading-energy filter (`mtl/fade.py`, the `pf` option in
`overlay/scripts/improve.py`): a top-5 stock whose volume and daily swings have both faded isn't bought and its slot
stays in cash. The whipsaw switch counts the same list with the filter off (a skipped stock as if bought; an empty slot
is never a sale), and the empty slot is plain cash, as in the live scanner (engine fix of Oct 16, 2026). Later that day
the whipsaw switch moved to the whole account (side option `share=1.0`; `NBhalf` keeps the half). The audit data gives
41.0% a year from 2000 (worst drop −34%) vs 40.3% with the half switch and 38.7% without the filter (`NBnf`). The first
refresh after the filter moved the default by about 2.7 points (published with **Publish even if the numbers moved a
lot** ticked); the engine fix moved it by about 0.2 and the whole-account switch moves it by about 0.7. The checks are
in `research/validation/README.md`.

Since Oct 19, 2026 the default (`NBup`) picks gold, bonds or cash wherever it would hold T-bills by the 3-month change
instead of the 6-month one (the `nobil_n=63` option; the rotation and the exits still pick by 6 months). `NBb6` keeps the
6-month pick. The audit data gives 42.4% a year from 2000 (worst drop −34%) vs 41.0%, 44.7% vs 43.3% from 2010, 53.2% vs
50.8% from 2016 and 77.9% vs 75.0% from 2020, so the first refresh after it moves the default by about 1.3 points.

Since Oct 20, 2026, where that pick finds neither gold nor bonds up, the default holds DBMF (a managed-futures fund)
instead of plain cash: the `nobil_fb='DBMF'` option, on any day after the fund's first close (May 2019; plain cash
before, as live). `side_data.py` writes DBMF's own prices into `spliced.json` (no stand-in). `NBc3` keeps plain cash.
The audit data gives 42.9% a year from 2000 vs 42.4% (worst drop −34% either way), 45.6% vs 44.7% from 2010, 54.6% vs
53.2% from 2016 and 80.5% vs 77.9% from 2020, so the first refresh after it moves the default by about half a point.

Since Oct 26, 2026 the backtest uses the real daily S&P 500 member lists (`membership.py`, see above). The first run on
them (PR #166) still had a few former members priced with other companies' histories (an old Paramount ticker near $90,000,
Millipore, Kerr-McGee, Wendy's, Nicor); with those fixed (PR #167) the default made 40.4% a year from 2000 (25.5% after
tax; worst drop −35%, during 2006), 44.3% from 2010, 59.5% from 2016 and 70.1% from 2020, against 46.1%, 48.7%, 58.0%
and 89.3% (worst drop −29%) on the rebuilt lists; 2000–2019 alone is about 28% a year. The refresh that day published
40.4% (worst drop −35.2%). The previous version (`NBre`, SPY as a third whipsaw-switch choice) is level (40.3%, 44.5%,
58.7%, 70.1%). The rule-by-rule with-and-without figures on the scanner page and in `data/wall_street_tests.json` were
rerun on the real lists; the rule notes in the `mtl/` modules were measured on the old lists.

## Run it by hand

```
bash research/backtest/refresh.sh
python scripts/render_scanner.py     # needs data/momentum_scan.json from python scripts/momentum_scan.py
python -m pytest -q
```

`refresh.sh` needs network access (Yahoo Finance, and Wikipedia's list of S&P 500 changes). It:

1. Checks out the engine as a temporary git worktree: the `robustness` branch at a fixed commit (`BASE` in the
   script). The commit is tagged `backtest-engine-base` (the refresh workflow re-creates the tag if it is ever
   missing, and fetches by tag first), so the branch can't take it away. The script then copies `overlay/` over the worktree.
2. Rebuilds the side series with `side_data.py`: gold, bonds, the dollar, VIX and rates.
3. Downloads the point-in-time S&P 500 universe and its prices.
4. Downloads daily volumes for those stocks, plus SPY and QQQ, with `volume_data.py`. The blow-off exit needs them.
5. Runs the backtest for the default plan (`NBup`), Boost 100% (`B1S`) and the plain top 5 (`N1`), from 2000 to
   the last close. Then it writes `data/track_record.json` with `build_track.py` and prints each line's return a
   year and worst drop.
6. Writes `data/plan_history.json` with `build_plan_history.py`: what the default plan held after each close
   (shares of stocks, gold, bonds and cash, only where they change), and the daily closes of SPY and the gold and bond
   lines the backtest used. The market events page shows the holdings under each event; the scanner page's "Where the
   plan was" chart draws the closes shaded by the holdings.

## Files

| File | What it is |
|---|---|
| `refresh.sh` | the whole rebuild, end to end |
| `side_data.py` | side series from Yahoo Finance (`xasset.json`, `vix_irx.json`, `rates/tnx.json`, `spliced.json`) |
| `volume_data.py` | daily volumes (`stock_volume.npz`, `spy_volume.json`) |
| `build_track.py` | the engine's curve dump → `data/track_record.json` |
| `build_plan_history.py` | the engine's schedule dump of the default plan → `data/plan_history.json` |
| `compare_track.py` | the published vs the rebuilt track record; exits 1 when the default moved too much |
| `overlay/scripts/improve.py` | the engine's rule variants (`NBup` is the default plan) |
| `overlay/scripts/chan_lines.py` | trendline and channel finders the trendline variants use |
| `overlay/mtl/momentum.py` | the engine's momentum module, as tested |

The engine reads the side series and volumes from `$HARNESS_SIDE` and this repo from `$NIBII_REPO`;
`refresh.sh` sets both. Some research variants also read a breadth series (`breadth_series.json`) that isn't
built here. The three variants in the track record don't use it.

When a rule changes the default plan, update its variant in `overlay/scripts/improve.py` to match. If the
variant gets a new name, update the `KEYS` in `build_track.py` and `ONLY` / `DUMP_CURVES` in `refresh.sh` too.
Then run `python research/backtest/check_sync.py --update`: it records the live rules' fingerprint in
`engine_sync.json`, and each refresh opens an issue when the live rules have changed since (it still publishes).

## Rule test (one-off, information only)

`ablate.sh` (the **Rule test** workflow, `.github/workflows/rule-test.yml`) asks how much of the default plan's backtest
rests on rules chosen with all the years in view. It reruns the plan without each added rule in turn (`ablate.py`
`RULES`), then the plan built from only the rules that helped on 2000-2018, and reads both on the years after. The
report is `research/validation/rule_test_2018.md` (numbers in the `.json`). It never writes the track record, the plan
history or the dashboard. Limits: each rule's own settings were still chosen on all the years, and dropping rules one
at a time does not see how they work together. Start it from Run workflow, or by changing
`research/validation/rule_test_kick.txt` on main.
