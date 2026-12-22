"""My plans: the viewer's own named stock lists, each timed by the default plan (Boost + rotation).

The viewer saves a list under a name on the dashboard (docs/my_calls.json "plans": {name: {date: {stocks, note,
at}}}). Whenever the default plan holds the Boost list, a plan holds its own list instead, in equal weights;
whenever the default plan is out of stocks (the rotation, the downtrend and lower-high exits, the narrow-market
cash week, no T-bills) or holds the whipsaw half, the plan does exactly the same, and the rebound rule puts it back
in its stocks. Like the default plan, a list (or a switch) decided at a close is traded at the next close.

It also follows the plan's fading-energy filter (mtl/fade.py): a stock on the list whose volume and daily swings
have both faded when the list is bought isn't bought; its share stays in cash and it is checked again at each
week's last close, then bought at the next close once it no longer fades."""
from mtl.rotation import CASH, SWITCH_COST, WHIP_SHARE, rotation_curve

LIST_MAX = 10          # stocks in one list


def _source(doc, name):
    return ((doc or {}).get('plans') or {}).get(name) or {}


def entries_of(doc, name):
    """{date: [tickers]} of the named plan `name` (deleted entries left out)."""
    out = {}
    for d, e in _source(doc, name).items():
        if isinstance(e, dict) and e.get('m') != 'del' and e.get('stocks'):
            out[d] = [t for t in e['stocks']][:LIST_MAX]
    return out


def notes_of(doc, name):
    """{date: note} for the named plan's entries (the viewer's reason for each list)."""
    return {d: str(e.get('note') or '') for d, e in _source(doc, name).items() if isinstance(e, dict) and e.get('stocks')}


def plan_names(doc):
    """The viewer's named plans with at least one live list, in the order first saved."""
    out = []
    for nm, ent in ((doc or {}).get('plans') or {}).items():
        if isinstance(ent, dict) and entries_of(doc, nm):
            out.append((min(entries_of(doc, nm)), nm))
    return [nm for _, nm in sorted(out)]


def tickers_of(doc):
    """Every ticker on any named plan's lists."""
    return {t for nm in plan_names(doc) for l in entries_of(doc, nm).values() for t in l}


def active_list(entries, day):
    """The list decided at or before `day`'s close (the newest entry dated <= day), or []."""
    keys = [k for k in sorted(entries) if k <= day]
    return entries[keys[-1]] if keys else []


def _week_end(calendar, k):
    from datetime import date
    return k + 1 >= len(calendar) or date.fromisoformat(calendar[k + 1]).isocalendar()[:2] != date.fromisoformat(calendar[k]).isocalendar()[:2]


def picks_curve(entries, prices, calendar, start, cost=SWITCH_COST, skip=None):
    """[[date, value]] from 1.0 at `start`: the list's stocks in equal weights, bought at the close after the
    list's date and left to drift until the next list (changing the list costs `cost`); cash before the first
    list is traded. prices: {ticker: {date: close}}; a stock with no price on a day keeps its value.
    skip(t, k) -> True: don't buy t at the close after calendar[k] (the fading-energy filter); its equal share stays
    in cash and it is bought once skip is False at a week's last close."""
    idx = {d: i for i, d in enumerate(calendar)}
    ds = [d for d in calendar if d >= start]
    out, w, cur, prev, waiting = [], {}, None, None, []
    val = 1.0
    for d in ds:
        if prev is not None and w:
            for t in w:
                if t == CASH:
                    continue
                p0, p1 = prices.get(t, {}).get(prev), prices.get(t, {}).get(d)
                if p0 and p1:
                    w[t] *= p1 / p0
            val = sum(w.values())
        k = idx[d]
        lst = active_list(entries, calendar[k - 1]) if k > 0 else []   # decided yesterday, traded at today's close
        lst = [t for t in lst if prices.get(t, {}).get(d)]
        if lst and lst != cur:
            val *= 1 - (cost if cur else 0.0)
            waiting = [t for t in lst if skip and k > 0 and skip(t, k - 1)]
            share = val / len(lst)
            w = {t: share for t in lst if t not in waiting}
            if waiting:
                w[CASH] = share * len(waiting)
            cur = lst
        elif waiting and k > 0 and _week_end(calendar, k - 1):
            for t in [t for t in waiting if not skip(t, k - 1)]:
                amt = min(w.get(CASH, 0.0), val / len(cur))
                w[CASH] = w.get(CASH, 0.0) - amt
                w[t] = amt
                waiting.remove(t)
        out.append([d, val])
        prev = d
    return out


def list_curve(entries, prices, asset_px, calendar, modes, half, start, skip=None):
    """[[date, value]] from 1.0 at `start`: picks_curve while the default plan holds stocks, the plan's own holding
    (rotation_curve on the same modes and whipsaw half) otherwise."""
    pc = picks_curve(entries, prices, calendar, start, skip=skip)
    if not pc:
        return []
    cv = rotation_curve(pc, asset_px, calendar, modes, half=half)
    v0 = cv[0][1] or 1.0
    return [[d, v / v0] for d, v in cv]


def holding(modes, half, calendar, k):
    """What a plan holds after calendar[k]'s close: 'stocks', an asset (TLT / GLD / CASH), or the whipsaw switch's
    asset ('stocks+X' while the switch kept part in stocks; what the plan decided at the previous close, traded
    at this one)."""
    y = calendar[k - 1] if k > 0 else calendar[k]
    m = modes.get(y, 'boost')
    if m != 'boost':
        return 'cash' if m == CASH else m
    h = (half or {}).get(y)
    return (h if WHIP_SHARE >= 1 else f'stocks+{h}') if h else 'stocks'


def block(doc, name, prices, asset_px, calendar, modes, half, plan_curve, spy_px, k, start, skip=None, why=None):
    """The dashboard's payload for the named plan `name` at calendar[k]: its entries, today's list, what it holds now
    and after the next close, and its value since `start` next to the default plan's and SPY's.
    skip(t, k): the fading-energy filter (stocks on today's list it flags are listed under `fading`, with
    why(t, k) -> (volume ratio, swing ratio) when given).
    Each entry is [date, tickers, note, its return, the default plan's return] over the span the list was held
    (from the date's close to the next list's date or today; None before it is traded)."""
    entries = entries_of(doc, name)
    notes = notes_of(doc, name)
    day = calendar[k]

    def rebase(c):
        pts = [[d, v] for d, v in c if start <= d <= day and v]
        return [[d, round(v / pts[0][1], 4)] for d, v in pts] if pts else []
    curve = list_curve(entries, prices, asset_px, calendar[:k + 1], modes, half, start, skip=skip) if entries else []
    fading = []
    for t in active_list(entries, day) if skip else []:
        if prices.get(t, {}).get(day) and skip(t, k):
            vr, sr = why(t, k) if why else (None, None)
            fading.append(dict(t=t, vol=None if vr is None else round(vr, 3), swing=None if sr is None else round(sr, 3)))
    nxt = modes.get(day, 'boost')
    pc = rebase(plan_curve)

    def span(c, a, b):
        pts = [v for d, v in c if a <= d <= b]
        return round(pts[-1] / pts[0] - 1, 4) if len(pts) >= 2 and pts[0] else None
    ds_ = sorted(entries)
    cal_k = calendar[:k + 1]

    def traded(d):   # a list decided at d's close is bought at the next session's close
        nxt_ = [x for x in cal_k if x > d]
        return nxt_[0] if nxt_ else None
    rows = []
    for i, d in enumerate(ds_):
        a = traded(d)
        b = (traded(ds_[i + 1]) or day) if i + 1 < len(ds_) else day
        rows.append([d, entries[d], notes.get(d, ''), span(curve, a, b) if a else None, span(pc, a, b) if a else None])
    return dict(start=start, entries=rows, stocks=active_list(entries, day),
                holds=holding(modes, half, calendar, k),
                next='stocks' if nxt == 'boost' and not (half or {}).get(day) else
                ((half[day] if WHIP_SHARE >= 1 else 'stocks+' + half[day]) if nxt == 'boost' else ('cash' if nxt == CASH else nxt)),
                curve=[[d, round(v, 4)] for d, v in curve], plan=pc,
                spy=rebase([[d, spy_px[d]] for d in calendar if d in spy_px]),
                missing=sorted({t for l in entries.values() for t in l if not prices.get(t, {}).get(day)}), fading=fading)


def plans_block(doc, prices, asset_px, calendar, modes, half, plan_curve, spy_px, k, skip=None, why=None):
    """{name: block} for each of the viewer's named plans, each from its first list's date."""
    out = {}
    for nm in plan_names(doc):
        st = min(entries_of(doc, nm))
        if st <= calendar[k]:
            out[nm] = block(doc, nm, prices, asset_px, calendar, modes, half, plan_curve, spy_px, k, st, skip=skip, why=why)
    return out
