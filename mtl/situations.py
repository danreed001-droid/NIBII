"""What happened next, by situation: SPY, gold, long bonds and the dollar (information only, nothing trades on it).

Each day is described by where the close sits inside its 1-week, 1-month, 6-month and 1-year range: the top third is "high",
the bottom third "low". Six combinations have a name (SITUATIONS). For each, the average move (and how often the price was
lower) 1 week to 14 months later is set against any day, with the same test in each half of the data. Worked out from the
saved closes every time the page is rendered, so it moves on by itself."""
import json
import os
import re
from collections import OrderedDict

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
RANGES = (5, 21, 126, 252)          # 1 week, 1 month, 6 months, 1 year in sessions
WARMUP = 756                        # three years of closes before the first day counted
HORIZONS = [('1 wk', 5), ('2 wks', 10)] + [(f'{m} mo', 21 * m) for m in range(1, 15)]
SITUATIONS = [
    ('Everything high', 'all four high', 'HHHH'),
    ('Dip in a climb', 'week, month low; rest high', 'LLHH'),
    ('Deep dip', 'low to 6 mo; 1 yr not low', 'LLL[MH]'),
    ('Everything low', 'all four low', 'LLLL'),
    ('Bounce in a slide', 'week, month high; rest low', 'HHLL'),
    ('Climbing back', 'week, month high; 6 mo middle', 'HHM.'),
]
BEFORE, AFTER = list(range(-252, 0, 6)), list(range(0, 295, 6))   # the small line's points, in sessions from the day
MARKETS = (('SPY', 'SPY'), ('Gold', 'GLD'), ('Long bonds', 'TLT'), ('Dollar', None))
FILES = ('data/track_record.json', 'data/plan_history.json', 'data/dollar_broad.json', 'docs/ohlc.json', 'docs/growth_history.json')
_CACHE = OrderedDict()


def carry_on(base, more):
    """base [(date, close)] continued with `more` after its last date, scaled to meet it on the last date they share."""
    base = [(d, float(v)) for d, v in base if v]
    m = {d: float(v) for d, v in more if v}
    shared = [d for d, _ in base if d in m]
    if not shared:
        raise ValueError('the saved history and the recent closes share no date')
    k = dict(base)[shared[-1]] / m[shared[-1]]
    return base + [(d, m[d] * k) for d in sorted(m) if d > base[-1][0]]


def series(root=ROOT):
    """{market: [(date, close)]} from the saved files."""
    def read(p):
        with open(os.path.join(root, p)) as f:
            return json.load(f)
    tr, ph, usd, oh, gh = (read(p) for p in FILES)

    def recent(t):
        return [(d, b[3]) for d, b in zip(oh['dates'], oh['t'][t]) if b]
    p = ph['prices']
    fetched = gh['fetchedAt'][:10]   # the dollar's last day may be a midday price: only days before it was fetched
    dxy = [(d, v) for d, v in zip(gh['days'], gh['closes']['DX-Y.NYB']) if v and d < fetched]
    return {'SPY': carry_on(tr['series']['SPY'], recent('SPY')), 'Gold': carry_on(zip(p['dates'], p['gold']), recent('GLD')),
            'Long bonds': carry_on(zip(p['dates'], p['bonds']), recent('TLT')), 'Dollar': carry_on(zip(usd['dates'], usd['closes']), dxy)}


def states(c):
    """Per day four letters (L, M, H): the close's third of its 1-week, 1-month, 6-month and 1-year range."""
    c = np.asarray(c, float)
    out = []
    for k in RANGES:
        w = np.lib.stride_tricks.sliding_window_view(c, k + 1)
        lo, hi = w.min(1), w.max(1)
        with np.errstate(invalid='ignore', divide='ignore'):
            pos = np.nan_to_num((c[k:] - lo) / (hi - lo))
        out.append(np.r_[np.zeros(k, int), np.minimum((pos * 3).astype(int), 2)])
    return [''.join('LMH'[z] for z in day) for day in zip(*out)]


def table(points):
    """One market's rows: the first is any day, then the six situations. `c` is the colour's strength, -1 (red) to 1 (green)."""
    dates, c = [d for d, _ in points], np.array([v for _, v in points], float)
    n = len(c)
    if n < WARMUP + 400:
        raise ValueError('too few closes')
    key, day = states(c), np.arange(n)
    ok, first = day >= WARMUP, day < (WARMUP + n) // 2
    fwd = [np.r_[c[h:] / c[:-h] - 1, np.full(h, np.nan)] * 100 for _, h in HORIZONS]

    def lost(x):
        return float((x < 0).mean() * 100) if len(x) else np.nan

    def path(mask):
        i, out = np.flatnonzero(mask), []
        for d in BEFORE + AFTER:
            j = i + d
            g = (j >= 0) & (j < n)
            out.append(round(float((c[j[g]] / c[i[g]] - 1).mean() * 100), 2))
        return out
    rows = [dict(name='Any day', when='', times=None, path=path(ok), avg=[], lost=[])]
    for f in fwd:
        x = f[ok & np.isfinite(f)]
        rows[0]['avg'].append(dict(v=round(float(x.mean()), 1), c=0, both=False))
        rows[0]['lost'].append(dict(v=round(lost(x)), c=0, both=False))
    for name, when, pat in SITUATIONS:
        m = ok & np.array([bool(re.fullmatch(pat, k)) for k in key])
        i = np.flatnonzero(m)
        if not len(i):
            continue
        r = dict(name=name, when=when, times=int(1 + (np.diff(i) > 21).sum()), path=path(m), avg=[], lost=[], now=bool(m[-1]))
        for f in fwd:
            v = ok & np.isfinite(f)
            a, base = f[m & v], f[v]
            if not len(a):
                r['avg'].append(None)
                r['lost'].append(None)
                continue
            half = [(f[m & v & h], f[v & h]) for h in (first, ~first)]
            same = [all(len(p) for p, _ in half) and bool(np.prod([g(p) - g(q) for p, q in half]) > 0) for g in (np.mean, lost)] \
                if all(len(p) for p, _ in half) else [False, False]
            clip = lambda z: round(max(-1.0, min(1.0, z)), 2)   # noqa: E731
            r['avg'].append(dict(v=round(float(a.mean()), 1), c=clip((a.mean() - base.mean()) / base.std() / .55), both=same[0]))
            r['lost'].append(dict(v=round(lost(a)), c=clip((lost(base) - lost(a)) / 45 / .55), both=same[1]))
        rows.append(r)
    return dict(first=dates[WARMUP], last=dates[-1], rows=rows)


def build(root=ROOT):
    """[{name, first, last, rows}] per market; kept until one of the files changes."""
    k = tuple((p, os.path.getmtime(os.path.join(root, p)), os.path.getsize(os.path.join(root, p))) for p in FILES)
    if k not in _CACHE:
        s = series(root)
        _CACHE[k] = [dict(name=n, **table(s[n])) for n, _ in MARKETS]
        while len(_CACHE) > 2:
            _CACHE.popitem(last=False)
    return _CACHE[k]
