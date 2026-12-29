"""Your record: what the viewer actually did ("You (actual)"), from Oct 14, 2026.

The viewer logs each move on the dashboard (docs/my_calls.json "moves": {date: {to, note, at}}): into 'cash',
'GLD', 'TLT', 'DBMF', or a 'mix' of up to 10 tickers with their shares (e.g. half TLT, half MRNA, bought at that
close and left to drift). A move counts from that date's close (the viewer trades on the day, not at the next
close); each switch costs SWITCH_COST of the account.

The record before the first logged move (Oct 14 to Nov 13, 2026) is kept as fixed values in docs/my_calls.json
"record_start" (it followed a stock list on the plan's timing that has since been removed); from the first move on
it is worked out from the moves and the closes."""
from mtl.rotation import SWITCH_COST

RECORD_START = '2026-10-14'
MOVES = ('cash', 'GLD', 'TLT', 'DBMF', 'mix')   # what the viewer can log moving into
MIX_MAX = 10           # tickers in one mix


def mix_of(e):
    """A logged move's mix {ticker: share} (shares add up to 1), or None when it has no valid mix."""
    m = (e or {}).get('mix') if isinstance(e, dict) else None
    if not isinstance(m, dict):
        return None
    w = {str(t).upper(): float(v) for t, v in m.items() if isinstance(v, (int, float)) and v > 0}
    w = dict(sorted(w.items(), key=lambda x: -x[1])[:MIX_MAX])
    tot = sum(w.values())
    return {t: v / tot for t, v in w.items()} if tot > 0 else None


def mix_label(w):
    """'50% TLT + 50% MRNA'."""
    return ' + '.join(f'{round(v * 100)}% {t}' for t, v in sorted(w.items(), key=lambda x: -x[1]))


def tickers_of(doc):
    """Every ticker in any logged mix."""
    out = set()
    for e in ((doc or {}).get('moves') or {}).values():
        out |= set(mix_of(e) or {})
    return out


def moves_of(doc):
    """{date: (to, note)} of the viewer's logged moves (deleted ones and unknown targets left out), oldest first;
    a mix's `to` is its {ticker: share}."""
    out = {}
    for d, e in sorted(((doc or {}).get('moves') or {}).items()):
        if isinstance(e, dict) and e.get('m') != 'del' and e.get('to') in MOVES:
            if e['to'] == 'mix':
                w = mix_of(e)
                if w:
                    out[d] = (w, str(e.get('note') or ''))
            else:
                out[d] = (e['to'], str(e.get('note') or ''))
    return out


def sales_of(doc):
    """{date: {ticker: (sale price, reference close)}} of moves into cash logged with their sale prices ("sold"): the
    record then ends the day at what the stocks were sold for, not at a close the viewer no longer held them for.
    "soldRef" holds the closes of the session before, as they were that day, so a later dividend adjustment of the
    closes doesn't distort the gain; without it the reference is None and the sale price is used as it is."""
    out = {}
    good = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0
    for d, e in ((doc or {}).get('moves') or {}).items():
        if isinstance(e, dict) and e.get('m') != 'del' and e.get('to') == 'cash' and isinstance(e.get('sold'), dict):
            ref = e.get('soldRef') if isinstance(e.get('soldRef'), dict) else {}
            w = {str(t).upper(): (float(v), float(ref[t]) if good(ref.get(t)) else None) for t, v in e['sold'].items() if good(v)}
            if w:
                out[d] = w
    return out


def start_curve(doc):
    """The saved start of the record [[date, value]] (docs/my_calls.json "record_start")."""
    c = ((doc or {}).get('record_start') or {}).get('curve') or []
    return [[d, float(v)] for d, v in c if isinstance(d, str) and isinstance(v, (int, float)) and v > 0]


def mine_curve(base, asset_px, calendar, moves, cost=SWITCH_COST, prices=None, sales=None):
    """[[date, value]] from base's first date to calendar's last: the saved start (base) until the first logged
    move, then what each move went into, from the close of the move's date (a non-session date counts at the
    session before it; one before the start at the start). A mix {ticker: share} is bought at the move's close and
    left to drift (prices: {ticker: {date: close}}, else asset_px; a missing close keeps the last one); a switch
    costs `cost` of the account. sales (sales_of): on a day in it, a mix is valued at its sale prices."""
    if not base:
        return []
    bv, end = dict(base), base[-1][0]
    ds = [d for d, _ in base] + [d for d in calendar if d > end]
    at = {}
    for m in sorted(moves):
        k = max([i for i, d in enumerate(ds) if d <= m] or [0])
        at[ds[k]] = moves[m][0]

    def ret(h, a, b):
        if h == 'base':
            return bv[b] / bv[a] if bv.get(a) and bv.get(b) else 1.0
        if h == 'cash':
            return 1.0
        p0, p1 = (asset_px.get(h) or {}).get(a), (asset_px.get(h) or {}).get(b)
        return p1 / p0 if p0 and p1 else 1.0
    px_all, last_px = dict(asset_px or {}), {}
    px_all.update(prices or {})

    def px(t, d):
        v = (px_all.get(t) or {}).get(d)
        if v:
            last_px[t] = v
        return last_px.get(t)
    out, val, held, prev, units = [], base[0][1] or 1.0, 'base', None, {}
    for d in ds:
        if isinstance(held, dict):
            sold = (sales or {}).get(d) or {} if d in at and at[d] == 'cash' else {}
            for t in held:
                before = last_px.get(t)
                px(t, d)
                if t in sold:
                    p_, ref = sold[t]
                    last_px[t] = before * p_ / ref if ref and before else p_
            if prev is not None:
                val = sum(u * (last_px.get(t) or 0) for t, u in units.items())
        elif prev is not None:
            val *= ret(held, prev, d)
        if d in at and at[d] != held:
            val *= 1 - cost
            held = at[d]
            if isinstance(held, dict):
                units = {}
                cash_share = 0.0
                for t, w in held.items():
                    p_ = px(t, d)
                    if p_:
                        units[t] = val * w / p_
                    else:
                        cash_share += w
                units['__cash__'] = val * cash_share
                last_px['__cash__'] = 1.0
        out.append([d, val])
        prev = d
    v0 = out[0][1] or 1.0
    return [[d, v / v0] for d, v in out]


def record_block(doc, asset_px, calendar, plan_curve, spy_px, k, prices=None, qqq_px=None, start=RECORD_START):
    """The dashboard's record payload at calendar[k]: You (actual) since `start` next to the default plan, SPY and
    QQQ, the logged moves and what the viewer holds now."""
    day = calendar[k]

    def rebase(c):
        pts = [[d, v] for d, v in c if start <= d <= day and v]
        return [[d, round(v / pts[0][1], 4)] for d, v in pts] if pts else []
    out = dict(start=start, plan=rebase(plan_curve), spy=rebase([[d, spy_px[d]] for d in calendar if d in spy_px]),
               qqq=rebase([[d, qqq_px[d]] for d in calendar if d in qqq_px]) if qqq_px else [])
    mv = {d: v for d, v in moves_of(doc).items() if d <= day}
    base = [[d, v] for d, v in start_curve(doc) if d <= day]
    if base:
        lab = lambda x: mix_label(x) if isinstance(x, dict) else x
        mc = mine_curve(base, asset_px, calendar[:k + 1], mv, prices=prices, sales=sales_of(doc))
        last = [to for to, _ in mv.values()]
        out.update(mine=[[d, round(v, 4)] for d, v in mc], moves=[[d, lab(to), note] for d, (to, note) in mv.items()],
                   mineHolds=('CASH' if last[-1] == 'cash' else lab(last[-1])) if last else None)
    return out
