"""Nightly: the weekly-cross watch and its paper record (mtl/crossline.py, data/cross_watch.json). Information only.

Reads about three years of dividend-adjusted daily bars for every S&P 500 stock (and any stock with a paper trade still
open), finds the weeks that look like the owner's pattern (a small cross week on a rising support line, on the daily and
the weekly chart), writes each one down before its buy week is over, and follows the paper trades to their exit.
A failure never touches the plan: the page keeps the last record and the issues log gets a line.

    python scripts/cross_watch.py"""
import json
import os
import sys
from datetime import date, datetime, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from mtl import calendar_nyse as cn, crossline as CL, health  # noqa: E402
from mtl.universe import load_sp500  # noqa: E402

OUT = os.path.join(ROOT, 'data', 'cross_watch.json')
HISTORY_DAYS = 1100   # calendar days of bars: the lines look back 250 sessions and 52 weeks, a paper trade lasts a year
ENOUGH = 0.8          # share of the stocks that must have tonight's close for the pass to run


def load(path=OUT):
    try:
        with open(path) as fh:
            return json.load(fh)
    except FileNotFoundError:
        return CL.new_doc()


def save(doc, path=OUT):
    with open(path, 'w') as fh:
        json.dump(doc, fh, separators=(',', ':'))
        fh.write('\n')


def skip(day, text):
    log = health.load()
    health.add(log, day, 'crosswatch', text)
    health.save(log)
    raise SystemExit(f'cross watch: {text}')


def main(now=None, fetch=None, path=OUT):
    from scripts.momentum_scan import fetch as scan_fetch, last_closed_session
    now = now or datetime.now(timezone.utc)
    day = last_closed_session(now)
    doc = load(path)
    names = {t: v[0] for t, v in load_sp500().items()}
    for r in doc.get('setups') or []:
        names.setdefault(r['t'], r.get('name') or r['t'])
    tickers = sorted(set(load_sp500()) | {r['t'] for r in doc.get('setups') or [] if r['status'] in ('waiting', 'open')})
    start = (date.fromisoformat(day) - timedelta(days=HISTORY_DAYS)).isoformat()
    bars = (fetch or scan_fetch)(tickers, start=start, adjusted=True)
    have = sum(1 for t in tickers if bars.get(t) and bars[t][-1][0][:10] >= day)
    if have < ENOUGH * len(tickers):
        skip(day, f"The weekly-cross watch got tonight's close for only {have} of {len(tickers)} stocks, so its update was "
                  "skipped and the page shows the last record (watch only; the plan is unaffected).")
    before = {(r['t'], r['cross']): r['status'] for r in doc.get('setups') or []}
    CL.update(doc, bars, names, day, cn.week_ended(day))
    doc['updated'] = datetime.now(timezone.utc).isoformat(timespec='seconds')
    doc['scanned'] = have
    save(doc, path)
    changed = [f"{r['t']} {r['cross']}: {r['status']}" for r in doc['setups'] if before.get((r['t'], r['cross'])) != r['status']]
    S = doc['summary']
    print(f"cross watch: {day}, {have} stocks; waiting {S['waiting']}, open {S['open']}, closed {S['closed']}, "
          f"failed {S['failed']}, skipped {S['skipped']}" + (' | ' + '; '.join(changed) if changed else ''))
    return doc


if __name__ == '__main__':
    main()
