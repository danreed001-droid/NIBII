"""mtl/dropodds.py: the 10% SPY drop odds card (information only)."""
import math
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mtl import dropodds  # noqa: E402


def cal(n):
    d, out = date(2020, 1, 1), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def test_poisson_formula():
    assert abs(dropodds.poisson(12) - (1 - math.exp(-dropodds.RATE))) < 1e-12
    assert round(dropodds.poisson(6), 2) == 0.27 and round(dropodds.poisson(12), 2) == 0.47


def test_short_history_gives_none():
    c = cal(100)
    assert dropodds.reading({d: 100.0 for d in c}, {}, c, 99) is None


def test_rising_market_is_counting():
    c = cal(400)
    px = {d: 100 * 1.001 ** i for i, d in enumerate(c)}
    r = dropodds.reading(px, {c[-1]: 14.0}, c, 399)
    assert r['armed'] and r['near'] and r['dd'] == 0 and r['lastDrop'] is None and r['vix6'] == 0.25


def test_drop_waits_for_new_high_then_counts_again():
    c = cal(500)
    px = {}
    for i, d in enumerate(c):
        px[d] = 100 + i * 0.1 if i < 300 else (100 + 29.9) * (0.88 if i < 400 else 1.2)
    r = dropodds.reading(px, {}, c, 350)
    assert not r['armed'] and r['lastDrop'] == c[300] and round(r['lastDropDepth'], 2) == -0.12
    r2 = dropodds.reading(px, {}, c, 450)   # back above the old high: a new 52-week high re-arms the count
    assert r2['armed'] and r2['lastDrop'] == c[300]


def test_card_renders_both_states():
    from scripts import render_scanner as rs
    c = cal(400)
    px = {d: 100 * 1.001 ** i for i, d in enumerate(c)}
    r = dropodds.reading(px, {c[-1]: 17.0}, c, 399)
    h = rs.dropodds_html({'dropOdds': r})
    assert 'Counting' in h and '27%' in h and '16–20' in h
    r.update(armed=False, lastDrop=c[300], lastDropDepth=-0.115, dd=-0.06)
    h = rs.dropodds_html({'dropOdds': r})
    assert 'Waiting' in h and '11.5% below the high' in h and 'On near-high days' not in h and 'Storm level: unsettled' in h
    assert rs.dropodds_html({}) == ''


def test_recovery_odds_condition_on_time_elapsed():
    assert dropodds.recovery(9) == [(1, 0, 10), (3, 1, 10), (6, 6, 10), (12, 7, 10)]
    assert dropodds.recovery(130)[0][2] == 4   # 846, 443, 163, 321 still waiting at 130 sessions


def test_card_shows_recovery_when_waiting():
    from scripts import render_scanner as rs
    c = cal(400)
    px = {d: 100 * 1.001 ** i for i, d in enumerate(c)}
    r = dropodds.reading(px, {}, c, 399)
    r.update(armed=False, lastDrop=c[390], lastDropDepth=-0.115, dd=-0.06, sinceDrop=9, recover=dropodds.recovery(9))
    h = rs.dropodds_html({'dropOdds': r})
    assert '6 months 6 of 10' in h and 'How long until that new high' in h


def test_storm_level():
    assert dropodds.storm(None) is None
    assert dropodds.storm(12.0)['day5'] == 0.0 and dropodds.storm(29.7)['fall10'] == 0.067 and dropodds.storm(55)['day5'] == 0.332
    from scripts import render_scanner as rs
    c = cal(400)
    px = {d: 100 * 1.001 ** i for i, d in enumerate(c)}
    r = dropodds.reading(px, {c[-1]: 29.7}, c, 399)
    h = rs.dropodds_html({'dropOdds': r})
    assert 'Storm level: stormy' in h and '4.6%' in h and '6.7%' in h


def test_jumpiness():
    c = cal(60)
    assert dropodds.jumpiness([[d, 100.0] for d in c[:10]]) is None
    calm = dropodds.jumpiness([[d, 100 * 1.001 ** i] for i, d in enumerate(c)])
    assert calm['level'] == 'calm' and calm['fall1m'] == 0.11 and calm['vol'] < 0.01
    wild = dropodds.jumpiness([[d, 100 * (1.05 if i % 2 else 1.0)] for i, d in enumerate(c)])
    assert wild['level'] == 'wild' and wild['fall1m'] == 0.35 and wild['flat'] == 0
    from scripts import render_scanner as rs
    px = {d: 100 * 1.001 ** i for i, d in enumerate(cal(400))}
    r = dropodds.reading(px, {}, cal(400), 399)
    r['jumpy'] = dict(wild, vol=0.38)
    h = rs.dropodds_html({'dropOdds': r})
    assert 'Plan jumpiness: wild' in h and '38% a year' in h and '34%+' in h and 'sat out' not in h
    r['jumpy'] = dict(calm, flat=15)
    h = rs.dropodds_html({'dropOdds': r})
    assert 'Plan jumpiness: calm' in h and 'under 16%' in h and 'sat out most of that month' in h


def test_volfade_and_plan_clock():
    c = cal(300)
    assert dropodds.volfade({d: 100 for d in c[:50]}, c, 299) is None
    up = [[d, 100 * 1.001 ** i] for i, d in enumerate(c)]
    assert dropodds.plan_clock(up)['since'] == 299
    fell = up[:200] + [[d, up[199][1] * 0.85] for d in c[200:]]
    assert dropodds.plan_clock(fell)['since'] is None and dropodds.plan_clock(fell)['dd'] == -0.15
    back = fell + [[d, up[199][1] * 1.01 ** (i + 1)] for i, d in enumerate(cal(400)[300:])]
    assert dropodds.plan_clock(back)['since'] == 99
    vol = {d: (100 if i < 280 else 50) for i, d in enumerate(c)}
    v = dropodds.volfade(vol, c, 299, up)
    assert v['fading'] and abs(v['ratio'] - 50 / 90) < 0.01 and v['clock']['since'] == 299
    assert not dropodds.volfade({d: 100 for d in c}, c, 299, up)['fading']
    from scripts import render_scanner as rs
    r = dropodds.reading({d: 100 * 1.001 ** i for i, d in enumerate(cal(400))}, {}, cal(400), 399)
    r['volFade'] = v
    h = rs.dropodds_html({'dropOdds': r})
    assert 'SPY volume: fading' in h and '56% of its 100-day' in h and 'beyond the 2½-month mark' in h and '+0.7%' in h
    r['volFade'] = dict(v, fading=False, ratio=0.95, clock=dict(since=None, dd=-0.2))
    h = rs.dropodds_html({'dropOdds': r})
    assert 'SPY volume: normal' in h and 'still below its high' in h
    r['volFade'] = dict(v, clock=dict(since=30, dd=0))
    assert 'comes in 22 sessions' in rs.dropodds_html({'dropOdds': r})


def test_short_window_tiles():
    assert round(dropodds.poisson_days(5), 3) == 0.013 and round(dropodds.poisson_days(21), 3) == 0.052
    assert round(dropodds.poisson_days(21, dropodds.PLAN_RATE), 3) == 0.228
    from scripts import render_scanner as rs
    c = cal(400)
    r = dropodds.reading({d: 100 * 1.001 ** i for i, d in enumerate(c)}, {}, c, 399)
    h = rs.dropodds_html({'dropOdds': r})
    assert 'SPY 10% drop: within 1 week' in h and '1.3%' in h and '5.2%' in h and 'Plan 10% fall' not in h
    r['plan'] = dict(since=None, dd=-0.2)
    h = rs.dropodds_html({'dropOdds': r})
    assert 'Plan 10% fall (from its next high): within 1 month' in h and '22.8%' in h and '20% below its high' in h
    r['plan'] = dict(since=40, dd=-0.01)
    h = rs.dropodds_html({'dropOdds': r})
    assert 'Plan 10% fall: within 1 week' in h and '6.0%' in h and 'restarts' not in h


def test_distance_close_and_up_lines():
    assert dropodds.dist_odds(-0.07) == (0.110, 0.225, 0.399, 0.514) and dropodds.dist_odds(-0.12) is None
    assert dropodds.up_odds(35)['m3'] == 0.553 and dropodds.up_odds(12)['m5'] == 0.0 and dropodds.up_odds(None) is None
    from scripts import render_scanner as rs
    c = cal(400)
    px = {d: 100 * 1.001 ** i for i, d in enumerate(c)}
    px[c[-1]] = px[c[-2]] * 0.93   # 7% under the high, still counting
    r = dropodds.reading(px, {c[-1]: 35.0}, c, 399)
    assert r['armed'] and r['dist'][1] == 0.225 and r['up']['lo'] == 30 and r['rally'] is None
    h = rs.dropodds_html({'dropOdds': r})
    assert 'From where SPY is now' in h and '6–8%' in h and '22.5%' in h
    assert '10% below today’s close' in h and '12 months 37.4%' in h
    assert 'Big up days' in h and '55.3%' in h and '9.5%' in h and '52-week low' not in h
    # a fall to a new 52-week low arms the rally odds
    down = {d: 100 * 0.999 ** i for i, d in enumerate(c)}
    r = dropodds.reading(down, {c[-1]: 45.0}, c, 399)
    assert r['rally'] and r['rally']['lowDate'] == c[-1] and r['dist'] is None
    h = rs.dropodds_html({'dropOdds': r})
    assert 'a 10% rally means a close above' in h and '1 month 47%' in h
