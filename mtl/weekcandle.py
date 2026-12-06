"""The weekly-candle buy skip and the empty-slot haven (rule 27 of the default plan, from Dec 7, 2026, on probation).

Buy skip: no new buy of a stock whose last completed weekly candle was red (the week closed under its open) when the
decision close is under that week's low. The slot stays empty (the next stock in the ranking is not bought instead);
a stock already held is kept as usual. Applied with the other buy filters, before the buy freeze and green light (the
green light sets it aside, as it does the fading-energy filter).
- the week: Monday to Friday sessions; the last completed week is the last one that started before the decision
  close's own week, so on a Friday it is still the week before;
- the decision close is the stock's own close that day (no close that day: not skipped).

Empty slot: any slot left empty at a trade (by this rule or another buy filter) holds, until the next trade, the
strongest of ASSETS (TLT, GLD, DBMF, UUP) that is up over LOOK (63) sessions to the close before the trade, else cash.
Inside a buy freeze the freeze's own pick comes first (mtl/fractal.py: TLT / GLD if up, else DBMF); where that is cash
this pick is used.

Why: the owner asked to skip buys that a weekly chart shows breaking down (a red week, and the price already under it)
and, for the slot that leaves empty, to hold a haven that is going up rather than cash. Strict test (S&P 500 members
as of each date, 0.15% a side, from 2000; Dec 6, 2026): the skip alone 60.8% a year vs 60.6% for the plan, worst drop
-25% both, changing only 5 of 27 years (2008 +2.8 points); buying the next-ranked stock instead was worse. With the
empty slot in the strongest haven that is up: 60.84% a year, worst drop -25%, the best of the versions tried (the
slots are rarely empty: about 30 trades in 27 years). Small gains: on probation.

Pure: daily bars {ticker: [(date, open, high, low, close, ...)]}, closes {asset: {date: close}}, a session calendar."""
from bisect import bisect_right
from datetime import date, timedelta

START = '2026-12-07'
ASSETS = ('TLT', 'GLD', 'DBMF', 'UUP')
LOOK = 63
CASH = 'CASH'


def weeks(bars):
    """(weekly rows [start date, open, high, low, close], their start dates, daily dates, daily closes) from daily bars."""
    rows, cur, dd, dc = [], None, [], []
    for b in bars or []:
        d = str(b[0])[:10]
        o, h, lo, c = b[1], b[2], b[3], b[4]
        if c is None:
            continue
        key = date.fromisoformat(d).isocalendar()[:2]
        if cur is None or key != cur:
            rows.append([d, o, h, lo, c])
            cur = key
        else:
            r = rows[-1]
            r[2] = h if r[2] is None else (r[2] if h is None else max(r[2], h))
            r[3] = lo if r[3] is None else (r[3] if lo is None else min(r[3], lo))
            r[4] = c
        dd.append(d)
        dc.append(c)
    return rows, [r[0] for r in rows], dd, dc


def monday(d):
    x = date.fromisoformat(d)
    return (x - timedelta(days=x.weekday())).isoformat()


class WeekCandle:
    def __init__(self, bars, calendar):
        self.bars, self.cal = bars or {}, calendar
        self._w = {}

    def _weeks(self, t):
        if t not in self._w:
            self._w[t] = weeks(self.bars.get(t))
        return self._w[t]

    def reading(self, t, k):
        """At calendar[k]: dict(week, open, high, low, close, red, now, under, skip), or None without the bars."""
        rows, st, dd, dc = self._weeks(t)
        d = self.cal[k]
        wk0 = monday(d)
        i = bisect_right(st, wk0) - 1
        if i < 0 or st[i] >= wk0:
            i -= 1
        if i < 0:
            return None
        _, o, h, lo, c = rows[i]
        j = bisect_right(dd, d) - 1
        now = dc[j] if j >= 0 and dd[j] == d else None
        if now is None or not o or not c or lo is None:
            return None
        red, under = c < o, now < lo
        return dict(week=st[i], open=o, high=h, low=lo, close=c, red=red, now=now, under=under, skip=red and under)

    def blocked(self, t, k):
        r = self.reading(t, k)
        return bool(r and r['skip'])

    def buy_ok(self, base=None):
        """run_momentum's buy_when: the base filter, and not skipped here."""
        def ok(t, k):
            return (base(t, k) if base else True) and not self.blocked(t, k)
        return ok


def pos_pick(closes, calendar, k, look=LOOK, assets=ASSETS):
    """The empty slot's haven at calendar[k]: the asset of `assets` up most over `look` sessions if any is up, else CASH."""
    best, bv = CASH, 0.0
    if k >= look:
        for t in assets:
            a, b = (closes.get(t) or {}).get(calendar[k - look]), (closes.get(t) or {}).get(calendar[k])
            if a and b and b / a - 1 > bv:
                best, bv = t, b / a - 1
    return best


def slot_fill(picks, frozen, calendar, start, frozen_pick, open_pick, top_n=5):
    """{date: (asset, share)}: the share left empty at each trade from `start` on, held from that close to the next
    trade in frozen_pick(k) when the trade is inside a buy freeze (if that is not cash), else in open_pick(k), read at the
    close before the trade. picks [[date, holdings]] (trade days)."""
    ix = {d: i for i, d in enumerate(calendar)}
    pk = sorted((d, len(h)) for d, h in picks)
    fill = {}
    for i, (d, n) in enumerate(pk):
        if d < start or d not in ix or ix[d] < 1:
            continue
        f = max(0.0, 1 - n / top_n)
        if f <= 1e-6:
            continue
        a = frozen_pick(ix[d] - 1) if ix[d] in frozen else None
        if a in (None, CASH):
            a = open_pick(ix[d] - 1)
        if a in (None, CASH):
            continue
        nxt = pk[i + 1][0] if i + 1 < len(pk) else None
        j = ix[d]
        while j < len(calendar) - 1 and (nxt is None or calendar[j] < nxt):
            fill[calendar[j]] = (a, f)
            j += 1
    return fill
