"""Odds of a 10% SPY drop (information only: no plan rule reads it; owner's ask, Dec 6, 2026).

A drop counts on the first close 10%+ below SPY's 52-week (252-session) closing high. After one, the next can only
count once SPY closes at a fresh 52-week high again (so one long fall is one drop, not several). Between a drop and
that new high the count is "waiting".

Study (Dec 6, 2026, SPY closes Jan 2000 to Dec 4, 2026, research test 337): 11 drops (2000, 2008, 2010, 2011, 2015,
2018 twice, 2020, 2022, 2025, Nov 20 2026). The yearly counts fit a Poisson distribution (years with no drop 17 vs
17.7 expected, one drop 8 vs 6.8, two 1 vs 1.3), so drops come at a steady average rate with no memory: about 0.64 a
year counted over the time a drop could start (SPY was 'armed' 64% of days). Poisson then gives the chance of at least
one in t years as 1 - exp(-0.64 t). From days within 2% of the high it said 15% / 27% / 47% within 3 / 6 / 12
months; what happened was 12% / 26% / 49%. A 10% fall below that day's own close: 8% / 18% / 30%. It gives the
odds, not the timing. By VIX on near-high days, 6 months: under 13 22%, 13-16 25%, 16-20 33%, 20+ 32% (few
episodes, so weak). Time since the last drop did not raise the odds (4+ years: 8%): no 'overdue' effect.
"""
import math

RATE = 0.636          # drops a year while armed (11 over 17.3 armed years, 2000-2026)
DROP = 0.10
NEAR = 0.02
HORIZONS = ((3, 63), (6, 126), (12, 252))           # months, sessions
HIST = {3: 0.12, 6: 0.26, 12: 0.49}                 # what happened from near-high days, 2000-2026
HIST_CLOSE = {3: 0.08, 6: 0.18, 12: 0.30}           # 10% below that day's own close
VIX6 = ((0, 13, 0.22), (13, 16, 0.25), (16, 20, 0.33), (20, 999, 0.32))   # 6-month odds by VIX, near-high days
# storm level (Dec 6, 2026 study, research test 347; S&P 500 1990-2026): by the VIX at a close, the share of days followed
# within 21 sessions by a -5% day and by a 10% fall. Every -5% day since 1990 came with the VIX already 23+ the day before.
STORM = ((0, 13, 0.000, 0.005), (13, 16, 0.005, 0.012), (16, 20, 0.010, 0.022), (20, 25, 0.032, 0.062),
         (25, 30, 0.046, 0.067), (30, 40, 0.074, 0.098), (40, 999, 0.332, 0.312))


def storm(vix):
    """{'lo', 'hi', 'day5', 'fall10'} for a VIX level, or None."""
    if vix is None:
        return None
    return next(({'lo': lo, 'hi': hi, 'day5': a, 'fall10': b} for lo, hi, a, b in STORM if lo <= vix < hi), None)


# sessions from each past drop day to SPY's next close at a new 52-week high (Dec 6, 2026 study, research test 344)
RECOVER = (846, 443, 117, 126, 163, 123, 81, 114, 321, 72)
RECOVER_H = ((1, 21), (3, 63), (6, 126), (12, 252))


def recovery(elapsed):
    """[(months, hits, of)]: of the past drops still short of a new high `elapsed` sessions after the drop day, how many
    reached one within each horizon from here."""
    alive = [x for x in RECOVER if x > elapsed]
    return [(m, sum(1 for x in alive if x <= elapsed + h), len(alive)) for m, h in RECOVER_H]


# the plan's jumpiness (Dec 6, 2026 study, research test 352; the default plan's own value, strict test 2000 to Nov 25, 2026): its
# day-to-day swings over the last 21 sessions as a yearly figure, in fifths of the days a 10% fall in the plan could start
# (it was at or back near a high), with the share of those days followed within a month by a 10% fall in the plan.
# Stepping aside or scaling down on it cost more than it saved (all 7 versions made less), so it is a heads-up only.
JUMPY = ((0, 0.16, 'calm', 0.11), (0.16, 0.20, 'steady', 0.14), (0.20, 0.25, 'lively', 0.29), (0.25, 0.34, 'jumpy', 0.30),
         (0.34, 99, 'wild', 0.35))
JUMPY_N = 21


def jumpiness(plan_values, n=JUMPY_N):
    """{'date', 'vol', 'lo', 'hi', 'level', 'fall1m'} from the plan's daily values ([[date, value], ...], oldest first),
    or None with too few."""
    pts = [(d, v) for d, v in (plan_values or []) if v]
    if len(pts) < n + 1:
        return None
    lr = [math.log(pts[i][1] / pts[i - 1][1]) for i in range(len(pts) - n, len(pts))]
    mu = sum(lr) / n
    vol = (sum((x - mu) ** 2 for x in lr) / (n - 1)) ** 0.5 * 252 ** 0.5
    lo, hi, level, f = next(b for b in JUMPY if b[0] <= vol < b[1] or b[1] == 99)
    return dict(date=pts[-1][0], vol=round(vol, 4), lo=lo, hi=hi, level=level, fall1m=f,
                flat=sum(1 for x in lr if abs(x) < 1e-9))


# SPY volume fading late in a run (Dec 6, 2026 study, research tests 353-354; the default plan, strict test 2000 to Nov 25,
# 2026): SPY's 20-day average volume under 80% of its 100-day. From 52 sessions (2.5 months, the typical wait to the plan's
# next 10% fall) after the plan's first new high following a 10% fall, the plan's next month was +0.7% (median) on fading days
# vs +3.5% on the others. Getting out on it made less in every version (best 59.9% vs 60.6% a year), so a heads-up only.
VFADE_TH = 0.80
VFADE_CLOCK = 52
VFADE_NEXT = (0.007, 0.035)   # plan's median next month in the clock window: volume fading, not fading


def plan_clock(plan_values, fall=DROP):
    """Where the plan is on the clock: {'since': sessions since its first new high after its last 10% fall (None while it
    is still below that fall's high), 'dd': its fall from its high} from [[date, value], ...] (oldest first)."""
    pk, armed, start, n = None, True, None, 0
    for i, (_, v) in enumerate(p for p in (plan_values or []) if p[1]):
        n = i
        if pk is None or v >= pk:
            pk = v
            if not armed or start is None:
                armed, start = True, i
        if armed and v <= pk * (1 - fall):
            armed, start = False, None
        last = v
    if pk is None:
        return None
    return dict(since=(n - start) if armed and start is not None else None, dd=round(last / pk - 1, 4))


def volfade(spy_vol, calendar, k, plan_values=None):
    """{'ratio': SPY's 20-day average volume over its 100-day, 'fading', 'clock' (plan_clock)} at calendar[k], or None."""
    vs = [spy_vol.get(d) for d in calendar[max(0, k - 99):k + 1]]
    vs = [v for v in vs if v]
    if len(vs) < 80:
        return None
    a, b = sum(vs[-20:]) / len(vs[-20:]), sum(vs) / len(vs)
    return dict(ratio=round(a / b, 3), fading=a < VFADE_TH * b, clock=plan_clock(plan_values))


PAST = (('2000', -0.34), ('2008', -0.51), ('2010', -0.16), ('2011', -0.19), ('2015', -0.13), ('2018', -0.10),
        ('2018', -0.19), ('2020', -0.34), ('2022', -0.24), ('2025', -0.19), ('2026', -0.11))   # 11 drops, worst fall


# short windows (Dec 6, 2026 check): Poisson vs what happened on every day a drop could start, 2000 to Nov 25, 2026.
# SPY 10% drop (52-week high, 0.63 a year): 1 week 1.3% vs 1.2%, 1 month 5.2% vs 4.9%. The plan's 10% fall from its own high
# (3.11 a year while it could start one, strict test): 1 week 6.0% vs 6.2%, 1 month 22.8% vs 23.8%.
SHORT = (('1 week', 5), ('1 month', 21))
SHORT_HIST = {5: 0.012, 21: 0.049}
PLAN_RATE = 3.11
PLAN_SHORT_HIST = {5: 0.062, 21: 0.238}


# distance-aware odds (Dec 6, 2026 check, SPY 2000 to Nov 25, 2026): on days a drop could start, by how far SPY already was
# below its 52-week high, the share that reached the 10% mark within 1 week / 1 month / 3 months / 6 months
DIST = ((0.00, 0.02, (0.002, 0.028, 0.113, 0.255)), (0.02, 0.04, (0.004, 0.049, 0.153, 0.246)),
        (0.04, 0.06, (0.019, 0.079, 0.230, 0.344)), (0.06, 0.08, (0.110, 0.225, 0.399, 0.514)),
        (0.08, 0.10, (0.250, 0.429, 0.643, 0.679)))
DIST_H = ('1 week', '1 month', '3 months', '6 months')
# a close 10% below today's close (any day, SPY 2000 to Nov 25, 2026), within 1 week / 1 month / 3 / 6 / 12 months
FROM_CLOSE = (('1 week', 0.006), ('1 month', 0.049), ('3 months', 0.164), ('6 months', 0.262), ('12 months', 0.374))
# big up days (Dec 6, 2026 study, research test 357; S&P 500 and VIX 1990-2026): by the VIX at a close, the share of days
# followed within 1 week / 1 month by a +3% day and by a +5% day. Not a steady-rate (Poisson) event: they bunch up in storms.
UP = ((0, 13, 0.000, 0.004, 0.000, 0.000), (13, 16, 0.000, 0.013, 0.000, 0.003), (16, 20, 0.001, 0.030, 0.001, 0.005),
      (20, 25, 0.027, 0.136, 0.003, 0.022), (25, 30, 0.090, 0.289, 0.009, 0.057), (30, 40, 0.231, 0.553, 0.027, 0.095),
      (40, 999, 0.692, 0.981, 0.308, 0.543))
# a 10% rally: the first close 10%+ above the lowest close since a new 52-week low (15 since 1991, Poisson fit: 15% / 48% / 86%
# within 1 week / 1 month / 3 months vs 15% / 47% / 86% actual; 6 of 15 saw a lower low within 6 months)
RALLY = (('1 week', 0.15), ('1 month', 0.47), ('3 months', 0.86))


def dist_odds(dd):
    """The DIST row for a fall of `dd` (negative) below the high, or None at 10%+ below."""
    x = -dd
    return next((r for lo, hi, r in DIST if lo <= x < hi), None)


def up_odds(vix):
    """{'lo', 'hi', 'w3', 'm3', 'w5', 'm5'} for a VIX level, or None."""
    if vix is None:
        return None
    return next((dict(lo=lo, hi=hi, w3=a, m3=b, w5=c, m5=d) for lo, hi, a, b, c, d in UP if lo <= vix < hi), None)


def poisson_days(sessions, rate=RATE):
    """Chance of at least one event within `sessions` trading days at `rate` a year."""
    return 1 - math.exp(-rate * sessions / 252)


def poisson(months, rate=RATE):
    """Chance of at least one drop within `months`."""
    return 1 - math.exp(-rate * months / 12)


def _filled(px, calendar):
    out, last = [], None
    for d in calendar:
        v = px.get(d)
        if v:
            last = v
        out.append(last)
    return out


def reading(spy_px, vix_px, calendar, k):
    """The state at calendar[k] ({date: close} inputs), or None with under a year of SPY closes."""
    c = _filled(spy_px, calendar[:k + 1])
    first = next((i for i, x in enumerate(c) if x), None)
    if first is None or k - first < 251:
        return None
    armed, last_drop, last_hi = True, None, None
    r_armed, r_low, r_low_i = False, None, None
    for i in range(first + 251, k + 1):
        hi = max(c[max(first, i - 251):i + 1])
        if c[i] >= hi:
            last_hi = i
        if c[i] <= min(c[max(first, i - 251):i + 1]):
            r_armed = True
        if r_armed:
            if r_low is None or c[i] <= r_low:
                r_low, r_low_i = c[i], i
            if c[i] >= r_low * 1.10:
                r_armed, r_low, r_low_i = False, None, None
        if armed and c[i] <= hi * (1 - DROP):
            armed, last_drop = False, i
        elif not armed and c[i] >= hi:
            armed = True
    win = c[k - 251:k + 1]
    hi = max(win)
    hi_k = k - 251 + max(i for i, x in enumerate(win) if x == hi)
    dd = c[k] / hi - 1
    v = vix_px.get(calendar[k]) if vix_px else None
    if v is None and vix_px:
        prior = [d for d in vix_px if d <= calendar[k]]
        v = vix_px[max(prior)] if prior else None
    v6 = next((p for lo, hi_, p in VIX6 if v is not None and lo <= v < hi_), None)
    drop_low = min(c[last_drop:k + 1]) if last_drop is not None else None
    peak_before = max(c[max(first, last_drop - 251):last_drop + 1]) if last_drop is not None else None
    return dict(date=calendar[k], close=round(c[k], 2), high=round(hi, 2), highDate=calendar[hi_k], dd=round(dd, 4),
                armed=armed, near=dd >= -NEAR, vix=None if v is None else round(v, 2), vix6=v6,
                lastDrop=None if last_drop is None else calendar[last_drop],
                lastDropDepth=None if drop_low is None else round(drop_low / peak_before - 1, 4),
                toNewHigh=round(hi / c[k] - 1, 4),
                storm=storm(None if v is None else round(v, 2)),
                sinceDrop=None if last_drop is None or armed else k - last_drop,
                recover=None if last_drop is None or armed else recovery(k - last_drop),
                odds={m: round(poisson(m), 3) for m, _ in HORIZONS}, hist=HIST, histClose=HIST_CLOSE, rate=RATE,
                dist=dist_odds(dd) if armed else None, up=up_odds(None if v is None else round(v, 2)),
                rally=dict(low=round(r_low, 2), lowDate=calendar[r_low_i], target=round(r_low * 1.10, 2),
                           toTarget=round(r_low * 1.10 / c[k] - 1, 4)) if r_armed else None)
