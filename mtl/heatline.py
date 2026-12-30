"""The Research tab's "Where price has been staying" card: which markets it shows, in which group (information only).

The funds' daily moves are already on the page (the clock's data, mtl/marketclock.py trend_lines); this adds the ones that
are not there, the Nasdaq-100 fund and the Boost list's stocks, from docs/ohlc.json, and the days' open, high, low and close for
the candles (docs/ohlc.json; the sector funds' from data/heat_bars.json, saved by the nightly scan). The page does the rest: each point of a
line is coloured by the days the price has spent near that level so far (render_scanner.py, HEATLINE_MATH)."""
import json
import os

from mtl import marketclock, pickchart

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
BARS = os.path.join(ROOT, 'data', 'heat_bars.json')


def save_bars(bars, as_of, path=BARS):
    """The sector funds' last ~year of daily bars {ticker: [(date, o, h, l, c)]} up to as_of, for the candles."""
    keep = {k: [b for b in bars.get(k) or [] if b[0] <= as_of] for k, _ in marketclock.TREND}
    out = pickchart.build({k: v for k, v in keep.items() if v})
    if not out['t']:
        return 0   # nothing fetched: the last file stays
    with open(path, 'w') as f:
        json.dump({'dates': out['dates'], 't': {k: [b and b[:4] for b in v] for k, v in out['t'].items()}}, f, separators=(',', ':'))
    return len(out['t'])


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
    """{'groups': [[title, [[key, name], ...]], ...], 'from': first date of x and bars, 'x': {key: moves}, 'bars': {key: [[o, h, l, c] or None]}}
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
        if by:
            bars[t] = [by.get(d) for d in days]
    return {'groups': groups, 'from': days[0] if days else None, 'x': x, 'bars': bars}
