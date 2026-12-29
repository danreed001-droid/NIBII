"""The Research tab's "What happens next, by situation" (mtl/situations.py): the numbers, the updating and the card."""
import math
import os
import re
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import render_scanner as rs  # noqa: E402
from mtl import situations as sz  # noqa: E402


def wave(n=2600):
    return [(f'{2000 + i // 336}-{i % 336 // 28 + 1:02d}-{i % 28 + 1:02d}', 100 * math.exp(.0003 * i + .12 * math.sin(i / 40) + .03 * math.sin(i / 6))) for i in range(n)]


def test_states_read_the_third_of_each_range():
    up = sz.states([100 + i for i in range(300)])
    assert up[-1] == 'HHHH' and sz.states([400 - i for i in range(300)])[-1] == 'LLLL'
    assert sz.states([100 + i for i in range(300)] + [380, 375, 370, 360, 350, 340])[-1][0] == 'L'


def test_table_matches_a_plain_count():
    pts = wave()
    c, t = [v for _, v in pts], sz.table(pts)
    n, key = len(c), sz.states(c)
    days = [i for i in range(sz.WARMUP, n - 21)]
    any_ = [(c[i + 21] / c[i] - 1) * 100 for i in days]
    assert t['rows'][0]['avg'][2]['v'] == round(sum(any_) / len(any_), 1)
    row = next(r for r in t['rows'] if r['name'] == 'Everything high')
    x = [(c[i + 21] / c[i] - 1) * 100 for i in days if key[i] == 'HHHH']
    assert row['avg'][2]['v'] == round(sum(x) / len(x), 1) and row['lost'][2]['v'] == round(100 * sum(v < 0 for v in x) / len(x))
    assert (row['avg'][2]['c'] > 0) == (sum(x) / len(x) > sum(any_) / len(any_))
    assert t['first'] == pts[sz.WARMUP][0] and t['last'] == pts[-1][0]
    assert all(len(r['avg']) == len(r['lost']) == len(sz.HORIZONS) == 16 for r in t['rows'])


def test_recent_closes_carry_the_history_on_without_a_jump():
    s = sz.carry_on([('2026-01-01', 10), ('2026-01-02', 11)], [('2026-01-01', 100), ('2026-01-02', 110), ('2026-01-05', 121)])
    assert s[-1][0] == '2026-01-05' and s[-1][1] == pytest.approx(12.1)
    with pytest.raises(ValueError):
        sz.carry_on([('2026-01-01', 10)], [('2026-02-01', 100)])


def test_card_shows_every_market_says_how_it_is_made_and_moves_on_with_the_prices():
    M = sz.build()
    assert [m['name'] for m in M] == ['SPY', 'Gold', 'Long bonds', 'Dollar'] and all(len(m['rows']) == 7 for m in M)
    import json
    assert M[0]['last'] == json.load(open(os.path.join(sz.ROOT, 'docs', 'ohlc.json')))['dates'][-1]   # up to the last saved close
    h = rs.situations_html()
    assert h.count('<tr>') == 32 and 'How this is made' in h and 'How often it lost' in h and 'nan' not in h
    assert not re.search(r'[+−]0\\.0<', h)


def test_card_is_left_out_when_the_prices_cannot_be_read(monkeypatch):
    monkeypatch.setattr(sz, 'build', lambda *a: (_ for _ in ()).throw(ValueError('bad file')))
    assert rs.situations_html() == ''


def test_card_sits_in_the_research_tab():
    page = rs.PAGE
    i = page.index('__RESEARCH__')
    assert page.rfind('data-tab="research"', 0, i) == page.rfind('data-tab="', 0, i)
