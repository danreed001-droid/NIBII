"""Weekly cross on a rising support line: a watch and a paper record (information only, never traded by the plan).

The owner's chart pattern (Dec 2026): after a red week, a small "cross" week whose low sits on a rising support line
drawn through three earlier lows, on both the daily chart and the weekly chart; the buy is the next week closing green
above the cross week's high, the stop is the cross week's low, and the sale is at the top of the channel (the support
line moved up to the highest high since its first point).

The rules, exactly as tested (S&P 500 members at each date, 2000-2026, 0.15% slippage; lab entry t376):

1. The cross week: body at most BODY of its range; the week before is red; the cross's range is at most RANGE_MAX of
   that red week's and its body at most BODY_PREV of the red week's body; the red week's body is at most RED_CAP times
   the average red body of the 12 weeks before it (no crosses after an unusually big red week).
2. The daily line: the last three troughs of a zigzag over the last WIN sessions (a swing counts once price moves
   max(4%, 2.5 x the average daily range)) plus the cross week's low, which must be the low of the fall in progress;
   every point within TOL of one straight line (log prices), the line rising, at least SPAN sessions long and not cut
   by more than -PRE in the PRE_BARS sessions before its first point.
3. The weekly line: three weekly swing lows (lower than the two weeks before, not above the two after), at least W_GAP
   weeks apart in the last W_LOOK weeks, plus the cross week's low, all within TOL of one line that no weekly low in
   between cuts by more than TOL; the best-fitting such line must rise and not be cut by more than -PRE just before it.
4. The owner's eye for a clean line, fitted to 44 blind chart marks: the four daily points sit on average within
   EYE_MEAN % of the chart's height from the line, and no daily low dips more than EYE_CUT % of the height under it.
5. The buy: the next week never trades under the cross low and closes above its own open and above the cross high.
   Room to the channel top must be at least RATIO times the gap to the stop.

In the test that left 8 trades in 26 years (5 won); with 5% of the account in a 3-month option on each, the plan made
62.3% a year against 60.2% alone, most of it from two trades. Too few to trade on, which is why it is only watched: each
setup found from START on is logged here before its outcome is known and followed to its exit.

Pure and network-free: bars are [(date, open, high, low, close)] oldest first, dividend-adjusted (as in the test).
"""
import math
from datetime import date
from itertools import combinations

START = '2026-12-18'   # cross weeks ending on or after this day are logged (the watch was built Dec 23, 2026)
BODY = 0.10
RANGE_MAX = 0.70
BODY_PREV = 0.05
RED_CAP = 1.12
TOL = 0.025
PRE = -0.03
SPAN = 30
WIN = 250
PRE_BARS = 20
W_GAP = 3
W_LOOK = 52
EYE_MEAN = 7.0
EYE_CUT = 9.0
RATIO = 1.0
CAP = 252              # sessions a paper trade is held at most
SLIP = 0.0015          # per side, as in the test
MIN_BARS = 300         # sessions of history a stock needs
OPT_SESSIONS = 63      # the modelled option: 3 months (63 sessions, 91 days), strike at the buy price
OPT_DAYS = 91
OPT_SPREAD = 0.05      # paid on the way in and on the way out
OPT_RATE = 0.03
OPT_VOL_FLOOR = 0.12
RESCAN_WEEKS = 10      # each run looks this many weeks back, so a missed night is caught up


def week_bounds(bars):
    """[(first index, index after the last)] of each ISO week in the bars."""
    out, a, prev = [], 0, None
    for i, b in enumerate(bars):
        k = date.fromisoformat(b[0][:10]).isocalendar()[:2]
        if prev is not None and k != prev:
            out.append((a, i))
            a = i
        prev = k
    if bars:
        out.append((a, len(bars)))
    return out


def _fit(xs, ys):
    """Least-squares line through the points: (slope, intercept)."""
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return b, my - b * mx


def _argmin(v, a, e):
    """Index of the first lowest value of v[a:e]."""
    k = a
    for i in range(a + 1, e):
        if v[i] < v[k]:
            k = i
    return k


def zigzag(h, l, thr):
    """Swing points of the highs / lows once price has moved `thr` the other way: ([('H' | 'L', index)], the leg in
    progress 'up' | 'down' | None, the index of that leg's extreme so far)."""
    piv, mode, hi, lo = [], None, 0, 0
    for i in range(len(h)):
        if mode is None:
            if h[i] > h[hi]:
                hi = i
            if l[i] < l[lo]:
                lo = i
            if h[i] >= l[lo] * (1 + thr) and lo < i:
                mode = 'up'
                piv.append(('L', lo))
                hi = i
            elif l[i] <= h[hi] * (1 - thr) and hi < i:
                mode = 'down'
                piv.append(('H', hi))
                lo = i
        elif mode == 'up':
            if h[i] > h[hi]:
                hi = i
            elif l[i] <= h[hi] * (1 - thr):
                piv.append(('H', hi))
                mode = 'down'
                lo = i
        else:
            if l[i] < l[lo]:
                lo = i
            elif h[i] >= l[lo] * (1 + thr):
                piv.append(('L', lo))
                mode = 'up'
                hi = i
    return piv, mode, (lo if mode == 'down' else hi)


def swing_size(h, l, c, e):
    """How far price must move for a swing to count at session e: max(4%, 2.5 x the average daily range)."""
    rng = [(h[i] - l[i]) / c[i] for i in range(e - 24, e - 4)]
    return max(0.04, 2.5 * sum(rng) / len(rng))


def daily_line(h, l, c, a, e):
    """The support line through the last three zigzag troughs and the low of the cross week [a..e], or None."""
    s = max(0, e - WIN + 1)
    piv, mode, cur = zigzag(h[s:e + 1], l[s:e + 1], swing_size(h, l, c, e))
    if mode != 'down':
        return None
    lows = [s + i for k, i in piv if k == 'L']
    if len(lows) < 3:
        return None
    ci = _argmin(l, a, e + 1)
    if l[ci] > l[s + cur] * 1.005:   # the cross week must make (or match) the low of the fall in progress
        return None
    pts = lows[-3:] + [ci]
    ys = [math.log(l[i]) for i in pts]
    b, a0 = _fit(pts, ys)
    i0 = pts[0]
    p0 = max(0, i0 - PRE_BARS)
    rg = math.log(max(h[i0:e + 1]) / min(l[i0:e + 1]))
    res = [math.log(l[k]) - (a0 + b * k) for k in range(i0, e + 1)]
    return dict(a0=a0, b=b, pts=pts,
                dev=max(abs(math.exp(y - (a0 + b * x)) - 1) for x, y in zip(pts, ys)),
                slope=math.exp(b * (pts[-1] - i0)) - 1, span=pts[-1] - i0,
                pre=min((l[k] / math.exp(a0 + b * k) - 1 for k in range(p0, i0)), default=0.0),
                off=max(math.log(h[k]) - (a0 + b * k) for k in range(i0, e + 1)),
                eye_mean=sum(abs(y - (a0 + b * x)) for x, y in zip(pts, ys)) / len(pts) / rg * 100 if rg > 0 else 99.0,
                eye_cut=-min(min(res), 0.0) / rg * 100 if rg > 0 else 99.0)


def weekly_line(wl, ld, j):
    """The best-fitting support line through three weekly swing lows and week j's low, or None. wl: each week's low,
    ld: the session index of that low."""
    piv = [i for i in range(max(2, j - W_LOOK), j - W_GAP + 1)
           if wl[i] < wl[i - 1] and wl[i] < wl[i - 2] and wl[i] <= wl[i + 1] and wl[i] <= wl[i + 2]]
    lw = [math.log(v) for v in wl[:j + 1]]
    best = None
    for i1, i2, i3 in combinations(piv, 3):
        if i2 - i1 < W_GAP or i3 - i2 < W_GAP:
            continue
        ks = (i1, i2, i3, j)
        xs, ys = [ld[k] for k in ks], [lw[k] for k in ks]
        b, a0 = _fit(xs, ys)
        dev = max(abs(y - (a0 + b * x)) for x, y in zip(xs, ys))
        if dev > TOL or (best and dev >= best['dev']):
            continue
        if min(lw[k] - (a0 + b * ld[k]) for k in range(i1, j + 1)) < -TOL - 1e-9:
            continue
        best = dict(dev=dev, a0=a0, b=b, pts=[ld[k] for k in ks],
                    pre=min((lw[k] - (a0 + b * ld[k]) for k in range(max(0, i1 - 4), i1)), default=0.0),
                    slope=math.exp(b * (ld[j] - ld[i1])) - 1)
    return best


def _weeks(bars):
    o, h, l, c = ([b[k] for b in bars] for k in (1, 2, 3, 4))
    wb = week_bounds(bars)
    wo = [o[a] for a, _ in wb]
    wh = [max(h[a:e]) for a, e in wb]
    wl = [min(l[a:e]) for a, e in wb]
    wc = [c[e - 1] for _, e in wb]
    ld = [_argmin(l, a, e) for a, e in wb]
    return o, h, l, c, wb, wo, wh, wl, wc, ld


def setup_at(bars, j, W=None):
    """The setup whose cross week is week j of the bars (rules 1-4 above; uses nothing after that week), or None."""
    o, h, l, c, wb, wo, wh, wl, wc, ld = W or _weeks(bars)
    if j < 30 or j >= len(wb):
        return None
    a, e1 = wb[j]
    e = e1 - 1
    if e < 60:
        return None
    rng, body = wh[j] - wl[j], abs(wc[j] - wo[j])
    if rng <= 0 or body > BODY * rng:
        return None
    if not wc[j - 1] < wo[j - 1]:                      # the week before is red
        return None
    prng, pbody = wh[j - 1] - wl[j - 1], wo[j - 1] - wc[j - 1]
    if prng <= 0 or rng / prng > RANGE_MAX or body / pbody > BODY_PREV:
        return None
    reds = [wo[k] - wc[k] for k in range(j - 13, j - 1) if wc[k] < wo[k]]
    if not reds or pbody / (sum(reds) / len(reds)) > RED_CAP:
        return None
    d = daily_line(h, l, c, a, e)
    if not d or d['dev'] > TOL or d['pre'] < PRE or d['span'] < SPAN or d['slope'] <= 0:
        return None
    if d['eye_mean'] > EYE_MEAN or d['eye_cut'] > EYE_CUT:
        return None
    w = weekly_line(wl, ld, j)
    if not w or w['pre'] < PRE or w['slope'] <= 0:
        return None
    return dict(j=j, a=a, e=e, day=bars[e][0][:10], hi=wh[j], lo=wl[j], d=d, w=w)


def top_at(s, i):
    """The channel top at session index i."""
    return math.exp(s['d']['a0'] + s['d']['b'] * i + s['d']['off'])


def entry(bars, s, complete, W=None):
    """What the week after the cross did: ('waiting', None) while it is still open and the cross low holds, ('failed',
    reason), ('skipped', buy) when it closed green above the cross high but with too little room to the channel top, or
    ('open', buy) with buy = {i, d, px, top, gap, ratio}. `complete`: whether the bars' last week has ended."""
    o, h, l, c, wb, wo, wh, wl, wc, ld = W or _weeks(bars)
    j = s['j']
    if j + 1 >= len(wb):
        return 'waiting', None
    a, e = wb[j + 1]
    if min(l[a:e]) < s['lo']:
        return 'failed', 'the cross low broke the week after'
    if j + 2 >= len(wb) and not complete:
        return 'waiting', None
    px = c[e - 1]
    if not (px > o[a] and px > s['hi']):
        return 'failed', 'the week after did not close green above the cross high'
    top, gap = top_at(s, e - 1), 1 - s['lo'] / px
    buy = dict(i=e - 1, d=bars[e - 1][0][:10], px=px, top=top, gap=gap, ratio=(top / px - 1) / gap)
    return ('open' if buy['ratio'] >= RATIO else 'skipped'), buy


def max_buy(s, i):
    """The highest buy price at session i that still leaves the channel top at least RATIO stop-gaps away."""
    return (top_at(s, i) + RATIO * s['lo']) / (1 + RATIO)


def follow(bars, i0, px, lo, top0, b):
    """A share trade bought at px at the close of session i0: out at the stop (a low under `lo`, filled at the stop or the
    open if lower), at the channel top (top0 at i0, growing b a session in logs; filled there or at the open if higher)
    or at the close CAP - 1 sessions later. {i, d, px, why, ret} once out, else {last: {d, c, ret, top}}."""
    ret = lambda x: x * (1 - SLIP) / (px * (1 + SLIP)) - 1
    for i in range(i0 + 1, min(i0 + CAP, len(bars))):
        _, o_, h_, l_, c_ = bars[i][:5]
        top = top0 * math.exp(b * (i - i0))
        if l_ < lo:
            return dict(i=i, d=bars[i][0][:10], px=min(o_, lo), why='stop', ret=ret(min(o_, lo)))
        if h_ >= top:
            return dict(i=i, d=bars[i][0][:10], px=max(o_, top), why='top', ret=ret(max(o_, top)))
    i = len(bars) - 1
    if i - i0 >= CAP - 1:
        i = i0 + CAP - 1
        return dict(i=i, d=bars[i][0][:10], px=bars[i][4], why='time', ret=ret(bars[i][4]))
    return dict(last=dict(d=bars[i][0][:10], c=bars[i][4], ret=bars[i][4] / px - 1, top=top0 * math.exp(b * (i - i0)),
                          n=i - i0))


def _ncdf(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def bs_call(s, k, t, v, r=OPT_RATE):
    if t <= 0:
        return max(s - k, 0.0)
    sd = v * math.sqrt(t)
    d1 = (math.log(s / k) + (r + 0.5 * v * v) * t) / sd
    return s * _ncdf(d1) - k * math.exp(-r * t) * _ncdf(d1 - sd)


def realized_vol(bars, i0, n=60):
    """Annualised volatility of the n daily log returns up to session i0 (floored at OPT_VOL_FLOOR)."""
    c = [b[4] for b in bars[max(0, i0 - n):i0 + 1]]
    r = [math.log(y / x) for x, y in zip(c, c[1:])]
    if len(r) < 2:
        return OPT_VOL_FLOOR
    m = sum(r) / len(r)
    return max(math.sqrt(sum((x - m) ** 2 for x in r) / len(r)) * math.sqrt(252), OPT_VOL_FLOOR)


def follow_option(bars, i0, px, lo, top0, b, vol):
    """The modelled 3-month call struck at the buy price (Black-Scholes at `vol`, OPT_SPREAD each way): sold at the stop
    or the channel top, else held to expiry. {ret, d, why} once done, else {last: value / premium - 1}; never a real quote."""
    prem = max(bs_call(px, px, OPT_DAYS / 365, vol), 0.0005 * px) * (1 + OPT_SPREAD)
    val = lambda s_, left: (bs_call(s_, px, left, vol) * (1 - OPT_SPREAD) if left > 0 else max(s_ - px, 0.0))
    for i in range(i0 + 1, min(i0 + OPT_SESSIONS, len(bars) - 1) + 1):
        _, o_, h_, l_, c_ = bars[i][:5]
        left = (OPT_SESSIONS - (i - i0)) / OPT_SESSIONS * OPT_DAYS / 365
        top = top0 * math.exp(b * (i - i0))
        if l_ < lo:
            return dict(ret=val(min(o_, lo), left) / prem - 1, d=bars[i][0][:10], why='stop')
        if h_ >= top:
            return dict(ret=val(max(o_, top), left) / prem - 1, d=bars[i][0][:10], why='top')
        if i == i0 + OPT_SESSIONS:
            return dict(ret=max(c_ - px, 0.0) / prem - 1, d=bars[i][0][:10], why='expiry')
    i = len(bars) - 1
    left = (OPT_SESSIONS - (i - i0)) / OPT_SESSIONS * OPT_DAYS / 365
    return dict(last=bs_call(bars[i][4], px, left, vol) / prem - 1 if i > i0 else -OPT_SPREAD / (1 + OPT_SPREAD))


def history(bars, member=None, since='2000-01-01'):
    """Every setup in the bars with what followed, for checking this module against the test: [{t-less rows}]. `member`:
    optional day -> bool."""
    if len(bars) < MIN_BARS:
        return []
    W = _weeks(bars)
    wb, out = W[4], []
    for j in range(30, len(wb) - 1):
        day = bars[wb[j][1] - 1][0][:10]
        if day < since or (member and not member(day)):
            continue
        s = setup_at(bars, j, W)
        if not s:
            continue
        st, buy = entry(bars, s, True, W)
        row = dict(day=day, status=st, hi=s['hi'], lo=s['lo'])
        if st in ('open', 'skipped'):
            row.update(buy=buy)
        if st == 'open':
            row.update(trade=follow(bars, buy['i'], buy['px'], s['lo'], buy['top'], s['d']['b']),
                       option=follow_option(bars, buy['i'], buy['px'], s['lo'], buy['top'], s['d']['b'],
                                            realized_vol(bars, buy['i'])))
        out.append(row)
    return out


def _r(x, n=4):
    return None if x is None else round(x, n)


def chart(bars, s, weeks=60, buy=None):
    """What the page draws for a setup: the last `weeks` weekly candles up to the latest bar, the daily line and the
    channel top at both ends, the weekly line's ends, the line points and the cross week, all in session numbers
    counted from the first candle. buy: (session index, price) of a paper buy, to mark it."""
    o, h, l, c, wb, wo, wh, wl, wc, ld = _weeks(bars)
    w0 = max(0, len(wb) - weeks)
    base = wb[w0][0]
    n = len(bars) - 1
    d, w = s['d'], s['w']
    ln = lambda p, x: _r(math.exp(p['a0'] + p['b'] * x), 3)
    return dict(d0=bars[base][0][:10], d1=bars[n][0][:10],
                w=[[a - base, e - 1 - base, _r(wo[k], 3), _r(wh[k], 3), _r(wl[k], 3), _r(wc[k], 3)]
                   for k, (a, e) in enumerate(wb) if k >= w0],
                line=[max(d['pts'][0], base) - base, ln(d, max(d['pts'][0], base)), n - base, ln(d, n)],
                top=[max(d['pts'][0], base) - base, _r(math.exp(d['a0'] + d['b'] * max(d['pts'][0], base) + d['off']), 3),
                     n - base, _r(top_at(s, n), 3)],
                wline=[max(w['pts'][0], base) - base, ln(w, max(w['pts'][0], base)), n - base, ln(w, n)],
                pts=[[p - base, _r(l[p], 3)] for p in d['pts'] if p >= base],
                wpts=[[p - base, _r(l[p], 3)] for p in w['pts'][:3] if p >= base],
                cross=[s['a'] - base, s['e'] - base], lo=_r(s['lo'], 3), hi=_r(s['hi'], 3),
                buy=[buy[0] - base, _r(buy[1], 3)] if buy and buy[0] >= base else None)


def _key(t, day):
    return f'{t}|{day}'


def new_doc():
    return dict(about='Weekly cross on a rising support line: every setup found since `start`, written down before its '
                      'outcome and followed to its exit (mtl/crossline.py). Watch only: the plan never trades on it.',
                start=START, asOf=None, setups=[])


def update(doc, bars_by_ticker, names, as_of, complete):
    """Tonight's pass over the paper record. Adds each new setup whose cross week ended on or after doc['start'], settles
    the ones that were waiting for their buy week, and follows the open paper trades to their exit. bars_by_ticker:
    {ticker: bars up to as_of}; complete: whether as_of is its week's last session. Returns the doc (changed in place)."""
    by = {_key(s['t'], s['cross']): s for s in doc['setups']}
    for t in sorted(bars_by_ticker):
        bars = [b for b in bars_by_ticker[t] if b[0][:10] <= as_of and b[4]]
        if len(bars) < MIN_BARS or bars[-1][0][:10] != as_of:
            continue
        W = _weeks(bars)
        wb = W[4]
        last = len(wb) - 1 if complete else len(wb) - 2   # the newest week that has ended
        for j in range(max(30, last - RESCAN_WEEKS + 1), last + 1):
            day = bars[wb[j][1] - 1][0][:10]
            if day < doc['start']:
                continue
            k = _key(t, day)
            row = by.get(k)
            if row and row['status'] != 'waiting':
                continue
            s = setup_at(bars, j, W)
            if not s:
                if row:   # a price revision took the setup away before its buy week ended
                    row.update(status='failed', why='it no longer qualified after a price revision', chart=None)
                continue
            if not row:
                row = dict(t=t, name=(names or {}).get(t) or t, cross=day, found=as_of, status='waiting')
                doc['setups'].append(row)
                by[k] = row
            n = len(bars) - 1
            row.update(hi=_r(s['hi'], 3), lo=_r(s['lo'], 3), b=s['d']['b'], top=_r(top_at(s, n), 3),
                       maxBuy=_r(max_buy(s, n), 3), last=dict(d=as_of, c=_r(bars[n][4], 3)),
                       rise=_r(math.exp(s['d']['b'] * 5) - 1, 5), chart=chart(bars, s))
            st, buy = entry(bars, s, complete, W)
            row['status'] = st
            if st == 'failed':
                row.update(why=buy, chart=None)
            elif st in ('open', 'skipped'):
                row['buy'] = dict(d=buy['d'], px=_r(buy['px'], 3), top=_r(buy['top'], 3), gap=_r(buy['gap'], 5),
                                  ratio=_r(buy['ratio'], 3), vol=_r(realized_vol(bars, buy['i']), 4))
                if st == 'skipped':
                    row.update(why='too little room to the channel top for the stop', chart=None)
    for row in doc['setups']:
        if row['status'] != 'open':
            continue
        bars = [b for b in (bars_by_ticker.get(row['t']) or []) if b[0][:10] <= as_of and b[4]]
        i0 = next((i for i, b in enumerate(bars) if b[0][:10] == row['buy']['d']), None)
        if i0 is None:
            continue
        f = bars[i0][4] / row['buy']['px']   # dividends and splits since the buy move every stored level together
        px, lo, top0 = bars[i0][4], row['lo'] * f, row['buy']['top'] * f
        if i0 + 1 < len(bars) and 'nextOpen' not in row['buy']:
            row['buy']['nextOpen'] = _r(bars[i0 + 1][1] / f, 3)
        tr = follow(bars, i0, px, lo, top0, row['b'])
        op = follow_option(bars, i0, px, lo, top0, row['b'], row['buy']['vol'])
        row['opt'] = {k_: (_r(v) if isinstance(v, float) else v) for k_, v in op.items()}
        if 'last' in tr:
            row['last'] = dict(d=tr['last']['d'], c=_r(tr['last']['c'] / f, 3), ret=_r(tr['last']['ret']),
                               top=_r(tr['last']['top'] / f, 3), n=tr['last']['n'])
            W = _weeks(bars)
            j = next((k for k, (_, e) in enumerate(W[4]) if bars[e - 1][0][:10] == row['cross']), None)
            s = setup_at(bars, j, W) if j is not None else None
            if s:   # tonight's picture; a price revision that loses the setup keeps the last one
                row['chart'] = chart(bars, s, buy=(i0, px))
        else:
            row.update(status='closed', exit=dict(d=tr['d'], px=_r(tr['px'] / f, 3), why=tr['why']), ret=_r(tr['ret']),
                       days=tr['i'] - i0, chart=None)
            row.pop('last', None)
    doc['asOf'] = as_of
    doc['setups'].sort(key=lambda r: (r['cross'], r['t']))
    doc['summary'] = summary(doc)
    return doc


def summary(doc):
    """Counts for the page: setups by status, and the closed paper trades' tally."""
    rows = doc.get('setups') or []
    closed = [r for r in rows if r['status'] == 'closed']
    opt = [r['opt']['ret'] for r in closed if (r.get('opt') or {}).get('ret') is not None]
    return dict(found=len(rows), **{k: sum(r['status'] == k for r in rows) for k in ('waiting', 'failed', 'skipped', 'open')},
                closed=len(closed), won=sum(r['ret'] > 0 for r in closed),
                avg=_r(sum(r['ret'] for r in closed) / len(closed)) if closed else None,
                optAvg=_r(sum(opt) / len(opt)) if opt else None, optWon=sum(x > 0 for x in opt))
