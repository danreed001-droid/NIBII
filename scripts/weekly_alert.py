#!/usr/bin/env python3
"""Week-end alert: writes a GitHub issue title/body when the next session's trade has anything to do -
stock swaps (also the News boost list's), a sleeve switch, or a change in the Auto, Boost, Guard or Steps
mix (including the bear guard turning on or off). Signals come from the week's last NYSE session (usually
Friday's close) and trade at the next session's close (usually Monday). The title leads with the default
plan (Boost + rotation). Midweek, an alert goes out when Boost + rotation switches, its whipsaw switch
moves, or the blow-off or surge exit sells a stock: all trade at the next session's close. Information-only
warnings (downtrend, RSI support line, SPY trendline, choppy-market watch) go out the evening they turn on. Data problems
found by the scan are added to the alert, or sent on their own.

Reads data/momentum_scan.json (written by scripts/momentum_scan.py). When nothing changes it writes
nothing and the workflow skips the issue.

Usage:
    python scripts/weekly_alert.py OUT_DIR [owner]     # writes OUT_DIR/alert_title.txt + alert_body.md
"""
import json
import os
import sys
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = 'https://danreed001-droid.github.io/NIBII/scanner.html'


def fmt(d):
    x = date.fromisoformat(d)
    return x.strftime('%a %b ') + str(x.day)


def pctw(w):
    return f"{round(w * 100)}%"


def pct1(w):
    return f"{w * 100:+.1f}%"


ROT_WHY = {'rotate': 'SPY in a daily downtrend while {to} makes higher highs and lows, up most over 6 months (led for the confirmation period)',
           'rotate-end': "{frm}'s daily uptrend broke", 'exit': "SPY's weekly downtrend: last lower high below the 150-day average, SPY below it, lower lows falling slowly",
           'switch': 'still out of stocks; {to} is now the rising asset up most over 6 months', 'above': 'SPY closed back above its 150-day average',
           'steeper': "SPY's daily higher lows are steeper than TLT's and GLD's",
           'narrow': "narrow-market cash week: a week ago SPY sat within 2% of its 52-week high on a calm VIX while the "
                     "equal-weight S&P lagged it by more than 1.5% over 3 months; out of stocks for a week ({to}: the stronger of TLT / GLD "
                     "if it is up over 3 months, else DBMF managed futures), then back to the plan",
           'narrow-end': 'the narrow-market cash week is over: back to what the plan holds',
           'lowerhigh': "lower-high exit: SPY's weekly chart made a lower high (or an early one with the daily chart already "
                        "turned down) and SPY closed below it; {to} for two weeks (the stronger of TLT / GLD; if neither is rising, "
                        "the one up more over 3 months if it is up, else DBMF managed futures), then back to the plan",
           'lowerhigh-end': 'the two weeks out after the lower high are over: back to what the plan holds',
           'nobills': 'no T-bills: {to} is now the stronger of TLT / GLD over 3 months (DBMF managed futures when neither is up)',
           'rebound': "rebound rule: SPY is 12%+ under its 3-month high, gold or bonds is up 2%+ since that high and SPY's "
                      "daily chart has made a higher low, so the plan holds the Boost list whatever the other rules say",
           'rebound-end': 'the rebound rule no longer holds: back to what the plan holds',
           'pricebreak': "price-break rule: SPY closed under its 100-day average (first time) while that average and its 7-day "
                         "average were both lower than 5 sessions ago; {to} for 10 sessions (the stronger of TLT / GLD over 3 months if it is up, "
                         "else DBMF managed futures)",
           'pricebreak-end': 'the price-break stay is over: back to what the plan holds',
           'reentry': "break re-entry rule: after a 10%+ drop SPY broke its downtrend on the weekly chart and on the daily "
                      "chart (that one on fading volume) within 21 sessions, so the plan holds the Boost list for 21 sessions "
                      "whatever the other rules say",
           'reentry-end': 'the break re-entry stay is over: back to what the plan holds',
           'candle': "candle re-entry rule: after a 12-30% drop SPY made a fresh 20-day low on two red days and then closed "
                     "above both of their opens, so the plan holds the Boost list for 10 sessions whatever the other rules say",
           'candle-end': 'the candle re-entry stay is over: back to what the plan holds',
           'stretchwarn': "stretched-and-warned exit: 3 or more of the eight dominoes are down and SPY is 2+ standard errors "
                          "above its 52-week trend line; {to} for 20 sessions (the stronger of TLT / GLD over 3 months if it is up, "
                          "else DBMF managed futures)",
           'stretchwarn-end': 'the stretched-and-warned stay is over: back to what the plan holds',
           'jobwarn': "unemployment step-aside: the unemployment rate has started to climb (its 3-month average 0.3 points above its "
                      "low of the year before) while SPY is under its 150-day average; {to} for 21 sessions",
           'jobwarn-end': 'the unemployment step-aside is over: back to what the plan holds'}


def rot_name(m):
    return ('the Boost 100% stock list' if m == 'boost' else 'cash (no T-bills)' if m == 'CASH'
            else 'DBMF (managed futures)' if m == 'DBMF' else m)


def rotation_line(rt, as_of):
    """The Boost + rotation switch decided at the last close (None when it holds)."""
    if not rt or not rt.get('trade'):
        return None
    frm, to = rt.get('held'), rt.get('mode')
    log = rt.get('log') or []
    why = log[0][3] if log and log[0][0] == as_of else None
    reason = ROT_WHY.get(why, '').format(frm=rot_name(frm), to=rot_name(to))
    return (f"**Boost + rotation (the default plan):** sell {rot_name(frm)}, buy **{rot_name(to)}** with the whole account"
            + (f" ({reason})" if reason else ''))


def warn_line(rt):
    """Information only: SPY in a daily downtrend below its 150-day average while TLT or GLD rises."""
    if not rt or not rt.get('warn'):
        return None
    return (f"**Downtrend warning (information only):** SPY's daily chart is in a downtrend and SPY is below its "
            f"{rt.get('ma', 150)}-day average, while {rt['warn']} is rising (up most over 6 months). "
            + (f"Boost + rotation is already out of stocks (100% {rt['whip']['half']}, whipsaw switch). " if _whip_full(rt) else
               f"Boost + rotation keeps the stocks until its {rt.get('confirm', 15)}-session confirmation; stepping into {rt['warn']} "
               f"earlier is your call (as an automatic rule it fixed late 2018 but cost about 2 points a year over 2000-2026). ")
            + f"Record your out / stay call with the buttons under the warning "
            f"on the dashboard; it is scored 3 months later (stay = what the plan made, out = half bonds, half gold)."
            + (f" Breadth: {(rt.get('breadth') or {}).get('down', 0) * 100:.0f}% of stocks are down 10%+ over the last month"
               f" ({'a broad selloff' if (rt.get('breadth') or {}).get('down', 0) >= 0.2 else 'a narrow one'})." if (rt.get('breadth') or {}).get('down') is not None else ''))


def rsi_line(rt):
    """Information only: SPY's RSI(14) broke its support line with SPY near or below its 150-day average."""
    w = (rt or {}).get('rsiWarn') or {}
    if not w.get('on'):
        return None
    return (f"**RSI support-line warning (information only):** SPY's 14-day RSI closed below a support line through its swing lows "
            f"on {fmt(w['date'])} (line {w.get('line')}, RSI now {w.get('rsi')}), and SPY is {pct1(w.get('gap') or 0)} vs its 150-day average. "
            "It fired before the August 2015 and October 2018 drops but also on dips that reversed; as an automatic exit it made "
            "about 2 points a year less than Boost + rotation over 2000-2026.")


def trend_line(rt):
    """Information only: SPY closed under its rising weekly trendline (touched 3 or 4 times about evenly)."""
    t = (rt or {}).get('trendWatch') or {}
    b = t.get('last') or {}
    if not t.get('on') or not b:
        return None
    return (f"**SPY trendline warning (information only):** SPY closed under its rising weekly trendline on {fmt(b['date'])} "
            f"(line {b['level']:.2f}, close {b['close']:.2f}; drawn through the {fmt(b['a'][0])} and {fmt(b['b'][0])} lows and touched "
            f"{len(b.get('touches') or [])} times about evenly). It caught October 2014 but cost 2000 and 2018; as a two-week exit it made "
            "about the same as Boost + rotation over 2000-2026 (37.4% vs 37.8% a year), so it is a heads-up, not a trade.")


def chop_line(rt):
    """Information only: the choppy-market watch (mtl/chop.py) - ON when the default plan moved the whole account
    3+ times in the last 40 sessions, OFF when that count drops back under 3 (None while it stays as it was)."""
    c = (rt or {}).get('chop') or {}
    if c.get('on') == c.get('prevOn'):
        return None
    if not c.get('on'):
        return (f"**Choppy-market watch OFF (information only):** the default plan moved the whole account {c.get('n', 0)} "
                f"time{'' if c.get('n') == 1 else 's'} in the last {c.get('look', 40)} sessions, under the {c.get('need', 3)} that turn it on.")
    mv = '; '.join(f"{fmt(d)} {rot_name(a) if a != 'boost' else 'stocks'} → {rot_name(b) if b != 'boost' else 'stocks'}"
                   for d, a, b in c.get('moves') or [])
    return (f"**Choppy-market watch ON (information only):** the default plan has now moved the whole account {c.get('n')} times "
            f"in the last {c.get('look', 40)} sessions ({mv}). That is how late 2015 looked (17 moves in four months; the plan lost "
            "12% while SPY rose 7%). Keep following the plan: holding still, holding the stocks, holding the strongest of "
            "SPY / gold / bonds or parking in cash or DBMF in these spells all made less from every start year since 2000, "
            "because the same flipping also starts real crashes (2008, 2020, 2022). It is a heads-up, not a trade.")


def chop_now(rt):
    """The watch's standing line while it stays on (None otherwise)."""
    c = (rt or {}).get('chop') or {}
    if not (c.get('on') and c.get('prevOn')):
        return None
    return (f"- **Choppy-market watch still ON (information only):** {c.get('n')} whole-account moves in the last "
            f"{c.get('look', 40)} sessions" + (f", on since {fmt(c['since'])}" if c.get('since') else '') + "; keep following the plan.")


def whip_line(rt):
    """The whipsaw switch's move decided at the last close (None when it holds)."""
    w = (rt or {}).get('whip') or {}
    if not w.get('trade'):
        return None
    full = (w.get('part') or 0.5) >= 1       # the whole account moves (since Oct 16, 2026), not half
    that = 'the account' if full else 'that half'
    why = (f"{w.get('lost')} of the Boost list's last {w.get('n')} sales ({w.get('look', 126)} sessions) were losers, "
           f"{pctw(w.get('share') or 0)} against the {pctw(w.get('loss', 0.65))} that switches it on")
    chg = ', '.join(f"{t} {pct1(v)}" for t, v in (w.get('chg') or {}).items() if v is not None)
    if not w.get('half') and w.get('on') and (w.get('regime') or {}).get('on'):
        return (f"**Boost + rotation, whipsaw switch stands aside:** sell {w['held']}, put {that} back into the Boost list "
                f"(the 10-year yield and gold are both up over 3 months, so the plan stays fully in stocks)")
    if not w.get('held'):
        return (f"**Boost + rotation, whipsaw switch ON:** sell {'the' if full else 'half the'} Boost list, buy **{w['half']}** with {that} ({why}; "
                f"3-month change {chg}, weekly downtrends skipped)")
    if not w.get('half'):
        return (f"**Boost + rotation, whipsaw switch OFF:** sell {w['held']}, put {that} back into the Boost list "
                f"(losing sales now {pctw(w.get('share') or 0)} of {w.get('n')})")
    return (f"**Boost + rotation, whipsaw switch:** sell {w['held']}, buy **{w['half']}** with {that} "
            f"(it is now up most over 3 months: {chg}, weekly downtrends skipped)")


def whip_tag(rt):
    w = (rt or {}).get('whip') or {}
    return (f"whipsaw → {w['half']}" if w.get('half') else "whipsaw off") if w.get('trade') else None


def _whip_full(rt):
    """True while the whipsaw switch holds the whole account (the plan would otherwise be in the Boost list)."""
    w = (rt or {}).get('whip') or {}
    return bool(w.get('on', True) and w.get('half') and ((w.get('part') or 0.5) >= 1))


def rotation_now(rt):
    if not rt:
        return None
    m, h = rt.get('mode'), ((rt.get('whip') or {}).get('half'))
    p = (rt.get('whip') or {}).get('part') or 0.5
    return ("- **Boost + rotation:** " + ((f"100% {h} (whipsaw switch)" if p >= 1 else f"{pctw(1 - p)} the Boost 100% stock list, {pctw(p)} {h} (whipsaw switch)") if m == 'boost' and h
                                          else "in the Boost 100% stock list" if m == 'boost' else f"out of stocks, 100% in {m}"))


def data_lines(scan):
    """Data problems found tonight (scripts/momentum_scan.py data_problems), as alert lines."""
    return [f"- {x}" for x in scan.get('dataIssues') or []]


def with_data(res, scan, owner=None):
    """Adds tonight's data problems to an alert, or makes one of its own when there is nothing else to send."""
    dl = data_lines(scan)
    if not dl:
        return res
    head = ['### Data problem', *dl, '']
    if res:
        title, body = res
        return title, '\n'.join(head) + '\n' + body
    lines = [*head, "The plan's rules ran on the data that came in; the lines above say what that changes. "
             "The next run tries again.", '', f"Details: {PAGE}", '',
             (f"@{owner} " if owner else '') + "- sent automatically by the Top 5 Strongest update."]
    return f"Data problem {fmt(scan['asOf'])}: {(scan.get('dataIssues') or [''])[0]}"[:240], '\n'.join(lines) + '\n'


def vw_split(bx):
    """The buying-volume weighting's split of the stock money (rule 12, mtl/volweight.py) when it isn't equal."""
    st = ((bx or {}).get('vw') or {}).get('stocks') or []
    if not st or all(abs((x.get('w') or 0) - 0.2) < 1e-6 for x in st):
        return ''
    why = lambda x: ', '.join(r for r, on in (('2x buying volume', x.get('buying')), ('2x earnings jump', (x.get('earn') or {}).get('hit')),
                                             ('2x near its high', (x.get('near') or {}).get('hit'))) if on)
    return '; split the stock money ' + ', '.join(f"{x['t']} {x['w'] * 100:.1f}%" + (f' ({why(x)})' if why(x) else '') for x in st) + \
        ' (reset to these weights at the trade)'


def default_line(rt, bx):
    """The default plan (Boost + rotation) in one line when it has no switch tonight: what it holds and its stock swaps."""
    m = (rt or {}).get('mode')
    if not m:
        return None, None
    if m != 'boost':
        return (f"**Default plan (Boost + rotation):** out of stocks, 100% in {rot_name(m)}: nothing to do",
                f"default plan: nothing to do (in {'cash' if m == 'CASH' else m})")
    w = (rt.get('whip') or {})
    if w.get('half') and (w.get('part') or 0.5) >= 1:
        return (f"**Default plan (Boost + rotation):** 100% {w['half']} (whipsaw switch): nothing to do",
                f"default plan: nothing to do ({w['half']})")
    xs, xb = (bx or {}).get('sell') or [], (bx or {}).get('buy') or []
    split = vw_split(bx)
    if xs or xb:
        acts = ', '.join([f"sell {t}" for t in xs] + [f"buy {t}" for t in xb])
        return f"**Default plan (Boost + rotation), in stocks:** {acts}{split}", f"default plan: {acts}"
    return f"**Default plan (Boost + rotation):** in stocks, no changes{split}", "default plan: no change"


def build(scan, owner=None):
    """(title, body) or None when there's nothing to do Monday (or, midweek, no rotation switch or blow-off sale);
    tonight's data problems are added, or sent on their own."""
    return with_data(build_trades(scan, owner), scan, owner)


def build_trades(scan, owner=None):
    if not scan.get('signalDay'):
        return midweek(scan, owner)
    ch = scan.get('changes') or {}
    sells, buys = ch.get('sell') or [], ch.get('buy') or []
    sl = scan.get('sleeve') or {}
    auto = (scan.get('plan') or {}).get('auto') or {}
    steps = auto.get('steps') or {}
    guard = auto.get('guard') or {}
    items, tags = [], []
    rt = auto.get('rotation') or {}
    rl = rotation_line(rt, scan['asOf'])
    if rl:
        items.append(rl)
        tags.append(f"rotation → {rot_name(rt['mode']) if rt['mode'] != 'boost' else 'stocks'}")
    wh = whip_line(rt) if not rl else None
    if wh:
        items.append(wh)
        tags.append(whip_tag(rt))
    lead_tag, standing = None, set()
    if not rl and not wh:
        dl_, lead_tag = default_line(rt, auto.get('boostx') or {})
        if dl_:
            items.append(dl_)
            standing.add(dl_)
    if rt.get('mode') and rt['mode'] != 'boost':
        items.append(f"Boost + rotation is out of stocks ({rt['mode']}): the stock changes below don't apply to it")
        standing.add(items[-1])
    elif rt.get('mode') == 'boost' and _whip_full(rt):
        items.append(f"Boost + rotation is out of stocks (100% {rt['whip']['half']}, whipsaw switch): the stock changes below apply only when it goes back")
        standing.add(items[-1])
    wl = warn_line(rt)
    if wl and not rt.get('prevWarn'):
        items.append(wl)
        tags.append(f"downtrend warning ({rt['warn']})")
    rl_ = rsi_line(rt)
    if rl_ and not ((rt.get('rsiWarn') or {}).get('prevOn')):
        items.append(rl_)
        tags.append("RSI support-line warning")
    tl_ = trend_line(rt)
    if tl_ and not ((rt.get('trendWatch') or {}).get('prevOn')):
        items.append(tl_)
        tags.append("SPY trendline warning")
    ch_ = chop_line(rt)
    if ch_ and (rt.get('chop') or {}).get('on'):
        items.append(ch_)
        tags.append("choppy-market watch on")
    elif ch_:
        items.append(ch_)
        standing.add(ch_)       # turning off rides along with a trade, it is not an alert on its own
    if sells or buys:
        items.append('**Stocks:** ' + ', '.join([f"sell {t}" for t in sells] + [f"buy {t}" for t in buys]))
        tags.append(', '.join([f"sell {t}" for t in sells] + [f"buy {t}" for t in buys]))
    if sl.get('held') and sl.get('prevHeld') and sl['held'] != sl['prevHeld']:
        items.append(f"**Sleeve pick:** switch {sl['prevHeld']} → {sl['held']} (matters whenever your mix holds the sleeve)")
        tags.append(f"sleeve {sl['prevHeld']}→{sl['held']}")
    if auto.get('split') and auto.get('prevSplit') and auto['split'] != auto['prevSplit']:
        items.append(f"**Auto mix:** {auto['prevSplit']} → **{auto['split']}** (top 5 / sleeve; {len(auto.get('down') or [])} holdings in a lower-low downtrend: {', '.join(auto.get('down') or []) or 'none'})")
        tags.append(f"auto {auto['split']}")
    if guard and guard.get('bear') != guard.get('prevBear'):
        on = guard.get('bear')
        items.append(f"**Bear guard {'ON' if on else 'OFF'}:** SPY {guard.get('spyNow')} vs {guard.get('spyYearAgo')} a year ago → "
                     + (f"move {pctw(guard.get('share', 0.5))} of the stock part into SPY (Guard mix)" if on else "move the SPY part back into the top 5 (Guard mix)"))
        tags.append(f"bear guard {'ON' if on else 'OFF'}")
    elif guard and guard.get('weights') != guard.get('prevWeights') and guard.get('bear'):
        items.append("**Guard mix:** weights changed with the Auto mix (see below)")
    if steps.get('split') and steps.get('prevSplit') and steps['split'] != steps['prevSplit']:
        items.append(f"**Steps mix:** {steps['prevSplit']} → **{steps['split']}**")
        tags.append(f"steps {steps['split']}")
    boost = auto.get('boost') or {}
    if boost.get('sell') or boost.get('buy'):
        bs, bb = boost.get('sell') or [], boost.get('buy') or []
        if (bs, bb) != (sells, buys):
            items.append('**If you follow Boost (news boost list):** ' + ', '.join([f"sell {t}" for t in bs] + [f"buy {t}" for t in bb]))
            tags.append('boost: ' + ', '.join([f"sell {t}" for t in bs] + [f"buy {t}" for t in bb]))
    bx = auto.get('boostx') or {}
    if bx.get('sell') or bx.get('buy'):
        xs, xb = bx.get('sell') or [], bx.get('buy') or []
        if (xs, xb) != (sells, buys):
            blown, surged = set(bx.get('blown') or []), set(bx.get('surged') or [])
            items.append('**If you follow Boost 100% or Boost + cushion (boost list + blow-off and surge exits):** '
                         + ', '.join([f"sell {t}" + (" (blow-off exit)" if t in blown else " (surge exit)" if t in surged else "") for t in xs] + [f"buy {t}" for t in xb]))
            tags.append('boost 100%: ' + ', '.join([f"sell {t}" for t in xs] + [f"buy {t}" for t in xb]))
        cl = call_line(bx, xb, xs)
        if cl:
            items.append(cl)
    sgl = surge_line(bx)
    if sgl:
        items.append(sgl)
    fd = bx.get('fade') or {}
    if fd.get('skipped') and rt.get('mode', 'boost') == 'boost':
        sk = ', '.join(f"{s['t']} (#{s['rank']}: volume {round((s.get('vol') or 0) * 100)}% of normal, swings {round((s.get('swing') or 0) * 100)}%)" for s in fd['skipped'])
        items.append(f"**Cash slot (fading-energy filter):** {sk} {'is' if len(fd['skipped']) == 1 else 'are'} in the top 5 but not bought. "
                     f"Keep {'its' if len(fd['skipped']) == 1 else 'their'} {20 * len(fd['skipped'])}% in cash until it drops out of the top 5 or picks up again")
        tags.append('cash slot: ' + ', '.join(s['t'] for s in fd['skipped']))
    fz = rt.get('fractal') or {}   # the two-scale buy rules (mtl/fractal.py, since Oct 26, 2026)
    if fz and rt.get('mode', 'boost') == 'boost':
        if fz.get('green'):
            items.append(f"**Green light** for the next {fz.get('greenFor')} sessions: SPY's weekly and daily charts both show a higher low, "
                         "so empty slots fill at once (the fading filter and any buy freeze stand aside) and a narrow-market cash week is skipped")
            tags.append('green light')
        elif fz.get('frozen'):
            items.append(f"**Buy freeze** for the next {fz.get('frozenFor')} sessions: SPY is near a lower high on both its weekly and daily charts, "
                         "so the plan buys no new stocks; keep what you hold"
                         + (f", and put any empty slot in {fz['slot']} (the haven pick) instead of cash" if fz.get('slot') else ''))
            tags.append('buy freeze')
    if bx and 'armedAt' in bx and bx.get('armedAt') != bx.get('prevArmed'):
        on = bx['armedAt']
        items.append(f"**Blow-off exit {'ON' if on else 'OFF'}** (Boost 100% and Boost + cushion): "
                     + (f"SPY closed below its {bx.get('ma', 150)}-day average, so from now on a holding whose last month's gain is more than "
                        f"{bx.get('mult', 2):g}x its prior 5 months' is sold - an alert goes out the evening it happens"
                        if on else f"SPY is back above its {bx.get('ma', 150)}-day average, so holdings are kept through blow-offs again"))
        tags.append(f"blow-off exit {'on' if on else 'off'}")
    if boost.get('split') and boost.get('prevSplit') and boost['split'] != boost['prevSplit']:
        items.append(f"**Boost mix:** {boost['prevSplit']} → **{boost['split']}** (Boost 100% stays fully in the stocks: nothing to change)")
    cush = auto.get('cushion') or {}
    if cush.get('split') and cush.get('prevSplit') and cush['split'] != cush['prevSplit']:
        to_sleeve = cush['split'] != '100/0'
        cr = cush.get('credit')
        items.append(f"**Boost + cushion:** {cush['prevSplit']} → **{cush['split']}** (SPY {pct1(cush.get('spyGap') or 0)} vs its {cush.get('ma', 150)}-day average"
                     + (f", junk vs quality bonds {pct1(cr)} over {cush.get('creditLook', 21)} sessions" if cr is not None else '') + '; '
                     + ("both say weak: move 25% of the stocks into the sleeve" if to_sleeve else "move the sleeve part back into the Boost list") + ")")
        tags.append(f"cushion {cush['split']}")
    if all(x in standing for x in items):
        return None       # only the default plan's standing lines: nothing to do under any plan
    if lead_tag and lead_tag not in tags:
        tags.insert(0, lead_tag)
    hold = [h['t'] for h in sorted(scan.get('holdings') or [], key=lambda h: h.get('rank') or 99)]
    gw = guard.get('weights') or [1, 0, 0]
    a_s = int((auto.get('split') or '100/0').split('/')[0]) / 100
    lines = [f"Signal from {fmt(scan['asOf'])}'s close. **Trade {fmt(scan['tradeDate'])}, 3:30–4:00 pm ET.**", '',
             f"### What to do {date.fromisoformat(scan['tradeDate']).strftime('%A')}", *[f"- {x}" for x in items], '',
             '### After the trades', f"- **Top 5:** {', '.join(hold)} (equal amounts)",
             *([f"- **Boost list:** {', '.join(boost['holdings'])}"] if boost.get('holdings') and set(boost['holdings']) != set(hold) else []),
             *([f"- **Boost 100% / cushion list:** {', '.join(bx['holdings'])}"] if bx.get('holdings') and set(bx['holdings']) != set(boost.get('holdings') or hold) else []),
             *([rotation_now(rt)] if rt else []),
             *([f"- {wl}"] if wl and rt.get('prevWarn') else []),
             *([f"- {rl_}"] if rl_ and (rt.get('rsiWarn') or {}).get('prevOn') else []),
             *([f"- {tl_}"] if tl_ and (rt.get('trendWatch') or {}).get('prevOn') else []),
             *([chop_now(rt)] if chop_now(rt) else []),
             f"- **Sleeve pick:** {sl.get('held')}" + (f" ({sl.get('n')})" if sl.get('n') else ''),
             *([cushion_check(cush)] if cush.get('split') else []), '',
             '| Mix | Top 5 | Sleeve | SPY | Calls |', '|---|---|---|---|---|',
             f"| Auto | {pctw(a_s)} | {pctw(1 - a_s)} | 0% | 0% |",
             f"| Guard | {pctw(gw[0])} | {pctw(gw[1])} | {pctw(gw[2])} | 0% |"]
    if rt.get('mode'):
        wh_ = (rt.get('whip') or {}).get('half')
        wp_ = (rt.get('whip') or {}).get('part') or 0.5
        if rt['mode'] != 'boost':
            lines.append(f"| Boost + rotation | 0% (100% {rt['mode']}) | 0% | 0% | 0% |")
        elif wh_ == 'SPY':
            lines.append(f"| Boost + rotation | {pctw(1 - wp_)} | 0% | {pctw(wp_)} | 0% |")
        elif wh_:
            lines.append(f"| Boost + rotation | {pctw(1 - wp_)} (+{pctw(wp_)} {wh_}, whipsaw switch) | 0% | 0% | 0% |")
        else:
            lines.append("| Boost + rotation | 100% | 0% | 0% | 0% |")
    if boost.get('split'):
        b_s = int(boost['split'].split('/')[0]) / 100
        lines.append(f"| Boost | {pctw(b_s)} | {pctw(1 - b_s)} | 0% | 0% |")
        lines.append("| Boost 100% | 100% | 0% | 0% | 0% |")
        if bx.get('calls'):
            lines.append(f"| Boost 100% + calls | {pctw(1 - (bx.get('callSleeve') or 0.2))} | 0% | 0% | {pctw(bx.get('callSleeve') or 0.2)} (about {pctw(bx.get('callBudget') or 0.1)} in calls, rest T-bills) |")
    if cush.get('split'):
        c_s = int(cush['split'].split('/')[0]) / 100
        lines.append(f"| Boost + cushion | {pctw(c_s)} | {pctw(1 - c_s)} | 0% | 0% |")
        if bx.get('calls'):
            cs_ = 1 - (bx.get('callSleeve') or 0.2)
            lines.append(f"| Boost + cushion + calls | {pctw(c_s * cs_)} | {pctw((1 - c_s) * cs_)} | 0% | {pctw(bx.get('callSleeve') or 0.2)} (about {pctw(bx.get('callBudget') or 0.1)} in calls, rest T-bills) |")
    if steps.get('split'):
        s_s = int(steps['split'].split('/')[0]) / 100
        lines.append(f"| Steps | {pctw(s_s)} | {pctw(1 - s_s)} | 0% | 0% |")
    lines += calls_table(bx)
    lines += ['', f"Exact dollars and shares for your account: {PAGE} (type your amount in the Account box).", '',
              (f"@{owner} " if owner else '') + "— sent automatically by the Top 5 Strongest update. Close this issue once you've traded."]
    title = f"Trade {fmt(scan['tradeDate'])}: " + '; '.join(tags)
    return title[:240], '\n'.join(lines) + '\n'


def calls_table(bx):
    """The call sleeve's calls for the Boost 100% list after the trades, with the best-case limits."""
    calls = bx.get('calls') or {}
    rows = [t for t in (bx.get('holdings') or []) if calls.get(t)]
    if not rows:
        return []
    out = ['', f"### Call sleeve - best-case pricing only (bid/ask <= {round((bx.get('callSpread') or 0.04) * 100)}% of mid)",
           '| Stock | Call | Expiry | Pay at most | Per contract | Max IV | Live check |', '|---|---|---|---|---|---|---|']
    for t in rows:
        c, q = calls[t], calls[t].get('quote') or {}
        live = 'best case' if q.get('ok') else 'skip' if q.get('ok') is False else 'check at the open'
        out.append(f"| {t} | ${c['strike']:g} | {fmt(c['expiry'])} {c['expiry'][:4]} | ${c['maxPrice']:.2f} | "
                   f"${c['maxPrice'] * 100:,.0f} | {round(c['maxIv'] * 100)}% | {live} |")
    return out


def cushion_check(cush):
    """One line with both cushion checks: SPY vs its average and junk vs quality bonds."""
    g, cr = cush.get('spyGap'), cush.get('credit')
    weak, stress = g is not None and g < 0, cr is None or cr < 0
    why = ('both weak' if weak and stress else 'SPY weak but credit calm - likely a false alarm, no cushion' if weak
           else 'SPY above its average')
    return (f"- **Cushion check:** SPY {pct1(g or 0)} vs its {cush.get('ma', 150)}-day average, junk vs quality bonds "
            + (f"{pct1(cr)} over {cush.get('creditLook', 21)} sessions" if cr is not None else 'no data')
            + f" → **{'on' if cush.get('split') != '100/0' else 'off'}** ({why})")


def call_line(bx, buys, sells):
    """The call sleeve: on each new stock, a best-case-priced 6-month call 20% out of the money; sell it with the stock."""
    calls, parts = bx.get('calls') or {}, []
    bud = round((bx.get('callBudget') or 0.10) * 100)
    for t in buys:
        c = calls.get(t)
        if not c:
            continue
        q = c.get('quote') or {}
        live = (' - live check: best case' if q.get('ok') else ' - live check: NOT best case, skip unless it improves'
                if q.get('ok') is False else '')
        parts.append(f"buy {t} ${c['strike']:g} call exp {fmt(c['expiry'])} {c['expiry'][:4]} - pay at most ${c['maxPrice']:.2f} "
                     f"(${c['maxPrice'] * 100:,.0f}/contract), only if IV <= {round(c['maxIv'] * 100)}% and bid/ask <= "
                     f"{round((bx.get('callSpread') or 0.04) * 100)}% of mid; otherwise skip{live}")
    parts += [f"sell your {t} call" for t in sells]
    if not parts:
        return None
    return (f"**Call sleeve (20% OTM, best-case pricing only, ~{bud}% of the account split across the calls held):** "
            + '; '.join(parts))


def surge_line(bx):
    """Heads-up for surge-exit sales already scheduled (a 5%+ up day on 4x+ volume -> sold a week later)."""
    g = (bx or {}).get('surge') or {}
    pend = g.get('pending') or []
    if not pend:
        return None
    return ('**Surge exit scheduled** (Boost 100%, cushion, and Boost + rotation while in stocks): '
            + '; '.join(f"{p['t']} closed {p['up'] * 100:+.0f}% on {p['x']:.1f}x its normal volume on {fmt(p['d'])}, so it is sold at the close on {fmt(p['sell'])}"
                        for p in pend)
            + " unless another rule sells it first. An alert goes out the evening before.")


def midweek(scan, owner=None):
    """A Boost + rotation switch or a blow-off exit sale decided at a weekday close other than
    Friday's: it fills at the next close."""
    auto = (scan.get('plan') or {}).get('auto') or {}
    bx = auto.get('boostx') or {}
    rt = auto.get('rotation') or {}
    mw = bx.get('midweek')
    rl = rotation_line(rt, scan['asOf'])
    if rl:
        lines = [f"**Trade at the close on {fmt(rt['trade'])}:** {rl}.", '',
                 "Decided at today's close; the rest of the plans (Auto, Boost, Steps, Boost 100%, cushion) have nothing to do"
                 + (" except the blow-off sale below." if mw and (mw.get('sell') or mw.get('buy')) else "."), '',
                 rotation_now(rt)]
        ch_ = chop_line(rt)
        if ch_:
            lines += ['', ch_]
        if mw and (mw.get('sell') or mw.get('buy')):
            lines += ['', f"**Boost 100% / cushion exit, same close:** "
                      + ', '.join([f"sell {t}" for t in mw.get('sell') or []] + [f"buy {t}" for t in mw.get('buy') or []])]
        lines += ['', f"Details: {PAGE}", '',
                  (f"@{owner} " if owner else '') + "- sent automatically by the Top 5 Strongest update. Close this issue once you've traded."]
        title = (f"Trade {fmt(rt['trade'])}: Boost + rotation → {rot_name(rt['mode']) if rt['mode'] != 'boost' else 'back into stocks'}"
                 + ("; choppy-market watch on" if ch_ and rt['chop'].get('on') else ''))
        return title[:240], '\n'.join(lines) + '\n'
    wh = whip_line(rt)
    if wh and not (mw and (mw.get('sell') or mw.get('buy'))):
        w = rt['whip']
        ch_ = chop_line(rt)
        lines = [f"**Trade at the close on {fmt(w['trade'])}:** {wh}.", '',
                 "Decided at today's close; the other plans have nothing to do.", '', rotation_now(rt),
                 *(['', ch_] if ch_ else []), '', f"Details: {PAGE}", '',
                 (f"@{owner} " if owner else '') + "- sent automatically by the Top 5 Strongest update. Close this issue once you've traded."]
        return (f"Trade {fmt(w['trade'])}: Boost + rotation {whip_tag(rt)}"
                + ("; choppy-market watch on" if ch_ and rt['chop'].get('on') else ''))[:240], '\n'.join(lines) + '\n'
    if not mw or not (mw.get('sell') or mw.get('buy')):
        wl = warn_line(rt) if not rt.get('prevWarn') else None
        rl_ = rsi_line(rt) if not ((rt.get('rsiWarn') or {}).get('prevOn')) else None
        tl_ = trend_line(rt) if not ((rt.get('trendWatch') or {}).get('prevOn')) else None
        cl_ = chop_line(rt) if (rt.get('chop') or {}).get('on') else None
        if wl or rl_ or tl_ or cl_:
            lines = [x for x in (wl, rl_, tl_, cl_) if x] + ['', "Nothing to trade under any plan: this is a heads-up, not a signal.", '', f"Details: {PAGE}", '',
                     (f"@{owner} " if owner else '') + "- sent automatically by the Top 5 Strongest update."]
            what = (f"SPY downtrend below its 150-day, {rt['warn']} rising" if wl else "SPY RSI broke its support line" if rl_
                    else "SPY closed under its rising trendline" if tl_ else "choppy market, the plan is whipsawing")
            return f"Warning {fmt(scan['asOf'])}: {what}"[:240], '\n'.join(lines) + '\n'
        return None
    blown, surged = set(mw.get('blown') or []), set(mw.get('surged') or [])
    acts = [f"sell {t}" + (" (blow-off exit)" if t in blown else " (surge exit)" if t in surged else "") for t in mw.get('sell') or []] + [f"buy {t}" for t in mw.get('buy') or []]
    g = bx.get('surge') or {}
    why = []
    if blown:
        why.append(f"The blow-off exit fired at today's close ({fmt(scan['asOf'])}): the sold stock's last month's gain is more than "
                   f"{bx.get('mult', 2):g}x its gain over the 5 months before. The exit is on because SPY is below its "
                   f"{bx.get('ma', 150)}-day average.")
    if surged:
        why.append(f"The surge exit fired at today's close ({fmt(scan['asOf'])}): {', '.join(sorted(surged))} closed "
                   f"{g.get('up', 0.05) * 100:.0f}%+ up on at least {g.get('vol', 4):g}x its 50-day average volume {g.get('delay', 5)} trading days ago.")
    if not why:
        why.append(f"A Boost 100% sale or refill was decided at today's close ({fmt(scan['asOf'])}).")
    lines = [f"**Trade at the close on {fmt(mw['date'])}:** Boost 100%, Boost + cushion, and Boost + rotation while it holds stocks: " + ', '.join(acts), '',
             ' '.join(why) + " Swap the same dollar amount; the rest of the account stays as it is.",
             *(['', call_line(bx, mw.get('buy') or [], mw.get('sell') or [])] if call_line(bx, mw.get('buy') or [], mw.get('sell') or []) else []),
             *(['', whip_line(rt)] if whip_line(rt) else []),
             *(['', chop_line(rt)] if chop_line(rt) else []),
             '', "Auto, Boost and Steps: nothing to do." + (f" Boost + rotation is out of stocks ({rt['mode']}): nothing to do." if rt.get('mode') and rt['mode'] != 'boost'
                                                           else f" Boost + rotation is out of stocks (100% {rt['whip']['half']}, whipsaw switch): nothing to do." if _whip_full(rt)
                                                           else " Boost + rotation (in the Boost list): make the same swap" + (f" with its half in the stocks ({rt['whip']['half']} is the other half)." if (rt.get('whip') or {}).get('half') and ((rt.get('whip') or {}).get('part') or 0.5) < 1 else ".")), '',
             f"Details: {PAGE}", '',
             (f"@{owner} " if owner else '') + "- sent automatically by the Top 5 Strongest update. Close this issue once you've traded."]
    title = f"Trade {fmt(mw['date'])}: Boost 100% / cushion {'surge' if surged and not blown else 'blow-off'} exit: " + ', '.join(acts)
    return title[:240], '\n'.join(lines) + '\n'


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else '.'
    owner = sys.argv[2] if len(sys.argv) > 2 else None
    scan = json.load(open(os.path.join(ROOT, 'data', 'momentum_scan.json')))
    res = build(scan, owner)
    if not res:
        print("no Monday actions - no alert", file=sys.stderr)
        return
    title, body = res
    with open(os.path.join(out, 'alert_title.txt'), 'w') as f:
        f.write(title)
    with open(os.path.join(out, 'alert_body.md'), 'w') as f:
        f.write(body)
    print(title, file=sys.stderr)


if __name__ == '__main__':
    main()
