"""The last session the backtest refresh may use: the last one that had closed when the run started.

A refresh started while the market is open downloads an unfinished bar for today, and its mid-day prices would be saved
as if they were the close (this happened on Nov 20, 2026). refresh.sh sets LAST_SESSION once, at the start, from
`python research/backtest/sessions.py`; the downloads drop every later bar, the builders drop them again, and
compare_track.py refuses to publish a file that runs past it or whose last SPY / QQQ closes don't match the page's."""
import os
import sys
from datetime import datetime, time
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from mtl.calendar_nyse import is_trading_day, previous_trading_day  # noqa: E402

CLOSED = time(16, 30)   # New York: the closing prices are out


def last_complete(now=None):
    """'YYYY-MM-DD' of the last finished NYSE session at `now` (default: this moment); LAST_SESSION overrides it."""
    if now is None and os.environ.get('LAST_SESSION'):
        return os.environ['LAST_SESSION']
    ny = (now or datetime.now(ZoneInfo('UTC'))).astimezone(ZoneInfo('America/New_York'))
    if is_trading_day(ny.date()) and ny.time() >= CLOSED:
        return ny.date().isoformat()
    return previous_trading_day(ny.date()).isoformat()


def keep(rows, last=None):
    """Rows whose first item is a date, or a {date: value} map, without anything after the last finished session."""
    last = last or last_complete()
    if isinstance(rows, dict):
        return {d: v for d, v in rows.items() if d[:10] <= last}
    return [r for r in rows if r[0][:10] <= last]


def keep_dataset(D, last=None):
    """The engine's dataset (robustness.load_data) with every price table cut at the last finished session."""
    last = last or last_complete()
    D = dict(D)
    for k in ('bars', 'bench', 'bench_raw', 'assets'):
        if k in D:
            D[k] = {t: keep(bs, last) if bs else bs for t, bs in D[k].items()}
    return D


if __name__ == '__main__':
    print(last_complete())
