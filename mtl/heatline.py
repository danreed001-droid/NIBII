"""The Research tab's "Where price has been staying" card: which markets it shows, in which group (information only).

The funds' daily moves are already on the page (the clock's data, mtl/marketclock.py trend_lines); this adds the ones that
are not there, the Nasdaq-100 fund and the Boost list's stocks, from docs/ohlc.json, and the days' open, high, low and close for
the candles (docs/ohlc.json; the sector funds' from data/heat_bars.json, saved by the nightly scan). The page does the rest: each point of a
line is coloured by the days the price has spent near that level so far (render_scanner.py, HEATLINE_MATH), and is as thick as
the day's volume against the 50 days before."""
import json
import os
from datetime import date, timedelta

from mtl import marketclock, pickchart

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BARS = os.path.join(ROOT, 'data', 'heat_bars.json')
SPY = os.path.join(ROOT, 'docs', 'spy_history.json')
QQQ = os.path.join(ROOT, 'docs', 'qqq_history.json')
DAILY = os.path.join(ROOT, 'docs', 'daily')   # every day since 1993 or the listing, one file per ticker, read only when it is picked
WEEKLY = os.path.join(ROOT, 'docs', 'weekly')   # one small file per ticker, read only when it is picked


def save_bars(bars, as_of, path=BARS, volumes=None):
    """The sector funds' (and gold's, whose volume docs/ohlc.json lacks) last ~year of daily bars {ticker: [(date, o, h, l, c)]}
    up to as_of, for the candles, with the shares traded from volumes {ticker: {date: shares}} where known."""
    keep = {k: [b for b in bars.get(k) or [] if b[0] <= as_of] for k in [k for k, _ in marketclock.TREND] + ['GLD']}
    out = pickchart.build({k: v for k, v in keep.items() if v}, volumes=volumes)
    if not out['t']:
        return 0   # nothing fetched: the last file stays
    with open(path, 'w') as f:
        json.dump({'dates': out['dates'], 't': {k: [b and (b if b[4] else b[:4]) for b in v] for k, v in out['t'].items()}}, f, separators=(',', ':'))
    return len(out['t'])


def save_spy(bars, volumes, as_of, path=SPY):
    """SPY's (or with another path, QQQ's) whole daily history up to as_of for the "SPY and QQQ" card: [[date, open, high, low, close, thousands of shares], ...],
    prices as traded. A short or gappy download never replaces a longer file; returns the days saved, 0 if the last file stays."""
    out = [[b[0]] + [round(x, 2) for x in b[1:5]] + [max(1, round((volumes.get(b[0]) or 0) / 1000))]
           for b in bars or [] if b[0] <= as_of and all(x and x == x for x in b[1:5])]
    old = _read(path) or []
    if not out or len(out) < len(old) or (old and out[0][0] > old[0][0]):
        return 0
    with open(path, 'w') as f:
        json.dump(out, f, separators=(',', ':'))
    return len(out)



def weeks(bars, volumes, as_of):
    """[[last day, open, high, low, close, average thousands of shares a day], ...] for the whole weeks before as_of's own,
    from January 1 ten years before as_of's year (so the 10Y button is always covered and the file only grows during a year)."""
    end, first = date.fromisoformat(as_of), f'{int(as_of[:4]) - 10}-01-01'
    monday, out, key = (end - timedelta(days=end.weekday())).isoformat(), [], None
    for b in bars or []:
        if not first <= b[0] < monday or not all(x and x == x for x in b[1:5]):
            continue
        k, v = date.fromisoformat(b[0]).isocalendar()[:2], (volumes or {}).get(b[0]) or 0
        if k != key:
            key = k
            out.append([b[0], *b[1:5], v, 1])
        else:
            q = out[-1]
            out[-1] = [b[0], q[1], max(q[2], b[2]), min(q[3], b[3]), b[4], q[5] + v, q[6] + 1]
    return [[q[0]] + [pickchart._r(x) for x in q[1:5]] + [round(q[5] / q[6] / 1000)] for q in out]


def save_weekly(bars, volumes, as_of, folder=WEEKLY):
    """Ten years of weekly prices per ticker for the "any dates" card's 5Y and 10Y buttons: {ticker: [(date, o, h, l, c)]} to
    folder/TICKER.json. A download missing more than a tenth of the weeks the last file has keeps that file. Returns the files written."""
    os.makedirs(folder, exist_ok=True)
    n = 0
    for t, bs in bars.items():
        out, path = weeks(bs, (volumes or {}).get(t), as_of), os.path.join(folder, t + '.json')
        old = [r for r in _read(path) or [] if out and r[0] >= f'{int(as_of[:4]) - 10}-01-01']
        if not out or len(out) < .9 * len(old) or out[-1][0] < max([r[0] for r in old] or ['']):
            continue
        with open(path, 'w') as f:
            json.dump(out, f, separators=(',', ':'))
        n += 1
    return n


def _sig(x, n):
    return float(f'%.{n}g' % x) if x < 1000 else round(x, 1)


def save_daily(bars, volumes, as_of, folder=DAILY):
    """Whole daily histories to folder/TICKER.json as {"d": first day, "g": days from each row to the next, "o"/"h"/"l"/"c": prices,
    "v": thousands of shares}. The page adds the days since from the prices it already has, so a file needs a fresh copy only now and
    then (daily_due). A download missing more than a hundredth of the days the last file has keeps that file. Returns the files written."""
    os.makedirs(folder, exist_ok=True)
    n = 0
    for t, bs in bars.items():
        rows, path = [b for b in bs or [] if b[0] <= as_of and all(x and x == x and x > 0 for x in b[1:5])], os.path.join(folder, t + '.json')
        bad = [i for i in range(1, len(rows)) if rows[i][0] < '2000' and rows[i][4] > 3 * rows[i - 1][4]]
        rows = rows[bad[-1]:] if bad else rows   # Yahoo's 1990s hold a few broken starts (Hubbell x10 on Oct 31, 1994)
        old = _read(path) or {}
        if len(rows) < 15 or len(rows) < .99 * len(old.get('c') or []):
            continue
        ds, vs = [date.fromisoformat(b[0]).toordinal() for b in rows], (volumes or {}).get(t) or {}
        out = {'d': rows[0][0], 'g': [b - a for a, b in zip(ds, ds[1:])], 'o': [_sig(b[1], 4) for b in rows], 'h': [_sig(b[2], 4) for b in rows],
               'l': [_sig(b[3], 4) for b in rows], 'c': [_sig(b[4], 5) for b in rows], 'v': [int(float('%.3g' % ((vs.get(b[0]) or 0) / 1000))) for b in rows]}
        with open(path, 'w') as f:
            json.dump(out, f, separators=(',', ':'))
        n += 1
    return n


def daily_due(tickers, as_of, most=40, days=90, folder=DAILY):
    """The tickers whose daily history is missing or ended over `days` days ago, oldest first, at most `most` a night."""
    due = []
    for t in tickers:
        j = _read(os.path.join(folder, t + '.json'))
        end = date.fromisoformat(j['d']).toordinal() + sum(j['g']) if j else 0
        if date.fromisoformat(as_of).toordinal() - end > days:
            due.append((end, t))
    return [t for _, t in sorted(due)[:most]]


def _read(path):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):   # the lines still show
        return {}


def stocks(scan):
    """The Boost 100% list the page shows now: [(ticker, name)]."""
    x = (((scan.get('plan') or {}).get('auto') or {}).get('boostx')) or {}
    names = {r.get('t'): r.get('n') for r in x.get('rows') or []}
    return [(t, names.get(t) or t) for t in x.get('holdings') or []]


def build(scan, path=None, bars_path=None):
    """{'groups': [[title, [[key, name], ...]], ...], 'from': first date of x and bars, 'x': {key: moves}, 'bars': {key: [[o, h, l, c, thousands of shares where known] or None]}}
    or None without the clock's prices.

    x holds moves in basis points on the clock's dates from 'from' on; a name with no saved price is left out."""
    C = scan.get('marketClock') or {}
    T = C.get('trend') or {}
    have = {k: n for k, n in T.get('names') or [] if (T.get('r') or {}).get(k)}
    if not C.get('dates') or 'SPY' not in have:
        return None
    oh, hb = _read(path or os.path.join(ROOT, 'docs', 'ohlc.json')), _read(bars_path or BARS)
    first = (oh.get('dates') or ['9999'])[0]
    days, x = [d for d in C['dates'] if d >= first], {}

    def add(t):
        px = {d: b[3] for d, b in zip(oh.get('dates') or [], (oh.get('t') or {}).get(t) or []) if b and b[3]}
        if len(px) > 30:
            x[t] = marketclock.bps(px, days)
        return t in x
    groups = [['The market', [['SPY', 'S&P 500']] + ([['QQQ', 'Nasdaq-100']] if add('QQQ') else [])],
              ['Boost list', [[t, n] for t, n in stocks(scan) if add(t)]],
              ['Safe havens', [[k, have[k]] for k in ('TLT', 'GLD', 'DBMF') if k in have]],
              ['Sectors', [[k, n] for k, n in marketclock.TREND if k in have]]]
    groups, bars = [g for g in groups if g[1]], {}
    for t in [k for g in groups for k, _ in g[1]]:
        src = oh if t in (oh.get('t') or {}) else hb
        by = {d: b[:4] for d, b in zip(src.get('dates') or [], (src.get('t') or {}).get(t) or []) if b and all(b[:4])}
        for f in (hb, src):   # the day's volume, from either file
            for d, b in zip(f.get('dates') or [], (f.get('t') or {}).get(t) or []):
                if d in by and b and len(b) > 4 and b[4]:
                    by[d] = by[d][:4] + [max(1, round(b[4] / 1000))]
        if by:
            bars[t] = [by.get(d) for d in days]
    return {'groups': groups, 'from': days[0] if days else None, 'x': x, 'bars': bars}
