#!/usr/bin/env python3
"""Fetch a live price snapshot for every asset's TICKERS entry and write it
to documents/live.json.

Purely a display overlay for the report's ticker strip - it never touches a
published documents/<date>.json, never influences a call, and is not part
of the blindness-rule-governed data path (fetch.py's closes_through/
ohlc_through). This is "what is this instrument trading at right now",
refreshed by the same twice-daily GitHub Actions run that settles/drafts,
now that TICKERS is mostly futures and actually has something fresh to
show outside cash-market hours.

Usage:
    python scripts/fetch_live.py
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mtl.calendar_nyse import is_trading_day
from mtl.fetch import TICKERS, fetch_closes, fetch_ohlc
from mtl.live_read import latest_read


NY = ZoneInfo('America/New_York')


def close_hour(d):
    """The hour (New York time) US stocks close on trading day d: 16, or 13 on the early-close days (Christmas Eve,
    July 3 and the day after Thanksgiving)."""
    friday_after = d.month == 11 and d.weekday() == 4 and 23 <= d.day <= 29
    return 13 if (d.month, d.day) in ((12, 24), (7, 3)) or friday_after else 16


def since_close(bars, now=None):
    """The futures move since the last stock-market close, from hourly bars [(iso start, o, h, l, c)]:
    {p: latest price, base: its price at that close, d: that day, t: the time p is from}, or None when the closing bar
    is missing. An old price is kept (weekends, holidays, Yahoo running late): the card shows its time."""
    now = now or datetime.now(timezone.utc)
    rows = [(datetime.fromisoformat(b[0]).astimezone(NY), b[4]) for b in bars or []]
    if not rows:
        return None
    last, p = rows[-1]
    d = last.date()
    for _ in range(8):
        if is_trading_day(d):
            close = datetime(d.year, d.month, d.day, close_hour(d), tzinfo=NY)
            if close <= last:
                base = [c for s, c in rows if s == close - timedelta(hours=1)]
                end = close + timedelta(minutes=15) if last == close and close.hour == 13 else last + timedelta(hours=1)   # futures stop at 1:15 pm on early closes
                return dict(p=round(p, 2), base=round(base[-1], 2), d=d.isoformat(), t=int(min(now, end).timestamp())) if base else None
        d -= timedelta(days=1)
    return None


def fetch_read(ticker, hourly):
    """The latest trend read (see mtl/live_read.py). A failure here only
    drops this asset's read - it never blocks the price snapshot."""
    try:
        return latest_read(ticker, hourly,
                           fetch_ohlc(ticker, interval="1d", period="2y"))
    except Exception as e:  # noqa: BLE001 - display overlay, never fatal
        print(f"{ticker}: latest read failed: {e}")
        return None


def main():
    prices, reads = {}, {}
    for key, ticker in TICKERS.items():
        rows = fetch_closes(ticker, period="5d")
        if rows:
            as_of, price = rows[-1]
            prices[key] = dict(ticker=ticker, price=price, asOf=as_of)
        else:
            prices[key] = dict(ticker=ticker, price=None, asOf=None)
        try:
            hourly = fetch_ohlc(ticker, interval="60m", period="60d")
        except Exception as e:  # noqa: BLE001 - display overlay, never fatal
            print(f"{ticker}: hourly bars failed: {e}")
            hourly = None
        reads[key] = fetch_read(ticker, hourly) if hourly is not None else None
        if key == 'equities':   # the holdings card's S&P 500 futures line (scripts/live_quotes.py)
            prices[key]['sinceClose'] = since_close(hourly)

    out = dict(fetchedAt=datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
               prices=prices, reads=reads)
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    out_path = os.path.join(root, "documents", "live.json")
    with open(out_path, "w") as f:
        json.dump(out, f, indent=1)
        f.write("\n")
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
