"""Market channels for the scanner page's Market tab (information only, not a rule): which way the S&P 500, gold, long
bonds and the dollar have been heading over their last 30 sessions.

The channel is the best straight line through the log closes, moved up to the furthest close above it and down to the
furthest close below it. UP / DOWN = the line moved more than half the channel's own width over the window; otherwise
SIDEWAYS. Place = where the last close sits between the two lines (top / bottom quarter, or the middle).

Tested Dec 28, 2026 (lab tests 396 and 398): the direction says where price has been. It did not forecast the next month,
and channels held no longer than those of randomly shuffled prices, so nothing here feeds the plan.

Pure: closes, oldest first."""
from math import exp, log

N = 30          # sessions in the channel
LEAD = 4        # closes drawn before it, for context
ASSETS = (('SPY', 'S&P 500'), ('GLD', 'Gold'), ('TLT', 'Long bonds'), ('DXY', 'US dollar'))   # DXY = the dollar index itself: the dollar fund (UUP) drops when it pays out
EDGE = 0.25     # within this share of the width from a line = near it


def channel(closes, n=N):
    """dict(dir, place, top=(start, end), bottom=(start, end), mid=(start, end)) of the last n closes, or None when there
    are too few or one is not a positive number."""
    ys = list(closes or [])[-n:]
    if n < 3 or len(ys) < n or any(isinstance(y, bool) or not isinstance(y, (int, float)) or not 0 < y < float('inf') for y in ys):
        return None
    ly = [log(y) for y in ys]
    mx, my = (n - 1) / 2, sum(ly) / n
    k = sum((i - mx) * (v - my) for i, v in enumerate(ly)) / sum((i - mx) ** 2 for i in range(n))
    line = [my + k * (i - mx) for i in range(n)]
    gap = [v - m for v, m in zip(ly, line)]
    hi, lo, rise = max(gap), min(gap), k * (n - 1)
    w = hi - lo
    if w < 1e-9:   # a perfectly straight line has no width: the direction is the line's own
        d, p = ('up' if rise > 1e-9 else 'down' if rise < -1e-9 else 'sideways'), 0.5
    else:
        d, p = ('up' if rise > w / 2 else 'down' if rise < -w / 2 else 'sideways'), (gap[-1] - lo) / w
    ends = lambda off: (exp(line[0] + off), exp(line[-1] + off))   # noqa: E731
    return dict(dir=d, place=p, top=ends(hi), bottom=ends(lo), mid=ends(0.0))


def place_words(p):
    return 'near the top' if p > 1 - EDGE else 'near the bottom' if p < EDGE else 'in the middle'


def dollar_closes(scan=None, history=None):
    """[(date, close)] of the dollar index: the scan's own ('dollarIndex'), else the growth grid's daily history
    (docs/growth_history.json) up to the day before it was fetched, because its last day may be a midday price."""
    own = [(d, v) for d, v in (scan or {}).get('dollarIndex') or [] if v]
    if len(own) >= N:
        return own
    h = history or {}
    end = (h.get('fetchedAt') or '')[:10]
    return [(d, v) for d, v in zip(h.get('days') or [], (h.get('closes') or {}).get('DX-Y.NYB') or []) if v and d < end]


def build(ohlc, dollar=None, assets=ASSETS, n=N, lead=LEAD):
    """[dict(t, name, date, closes, dir, place, top, bottom, mid)] from docs/ohlc.json's data ({'dates', 't': {ticker:
    [[o, h, l, c, v] or None per date]}}) and the dollar index's [(date, close)], read on the stock market's sessions only;
    an asset without n closes is left out."""
    dates, out = ohlc['dates'], []
    days = set(dates)
    for t, name in assets:
        px = [(d, v) for d, v in dollar or [] if d in days] if t == 'DXY' else [
            (d, b[3]) for d, b in zip(dates, ohlc['t'].get(t) or []) if b and len(b) > 3 and b[3]]
        c = channel([v for _, v in px], n)
        if c:
            out.append(dict(c, t=t, name=name, date=px[-1][0], closes=[v for _, v in px][-(n + lead):]))
    return out
