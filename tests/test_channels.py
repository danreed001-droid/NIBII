import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import render_scanner as rs  # noqa: E402
from mtl import channels as ch  # noqa: E402

WAVE = [math.exp(0.02 * math.sin(i)) for i in range(40)]


def trend(step):
    return [100 * w * math.exp(step * i) for i, w in enumerate(WAVE)]


def ohlc(px, n=40):
    dates = [f'2026-{1 + i // 28:02d}-{1 + i % 28:02d}' for i in range(n)]
    return {'dates': dates, 't': {t: [None if v is None else [v, v, v, v, 1] for v in c] for t, c in px.items()}}


THREE = {'SPY': trend(0.0), 'GLD': trend(-0.01), 'TLT': trend(0.0001)}
DAYS = ohlc(THREE)['dates']
DOLLAR = [[d, v] for d, v in zip(DAYS, trend(0.01))]


def test_direction_and_place():
    assert ch.channel(trend(0.01))['dir'] == 'up'
    assert ch.channel(trend(-0.01))['dir'] == 'down'
    assert ch.channel(trend(0.0))['dir'] == 'sideways'
    c = ch.channel(WAVE[:39] + [1.5])
    assert c['place'] == 1 and ch.place_words(c['place']) == 'near the top'
    assert ch.place_words(0) == 'near the bottom' and ch.place_words(0.5) == 'in the middle'


def test_every_close_is_inside_the_channel():
    for step in (-0.01, 0, 0.004):
        ys = trend(step)[-ch.N:]
        c = ch.channel(ys)
        for i, v in enumerate(ys):
            f = i / (ch.N - 1)
            lo, hi = (math.exp(math.log(a) + f * (math.log(b) - math.log(a))) for a, b in (c['bottom'], c['top']))
            assert lo - 1e-9 <= v <= hi + 1e-9


def test_too_few_bad_and_flat_closes():
    assert ch.channel([]) is None and ch.channel([1.0] * 29) is None
    assert ch.channel([1.0] * 29 + [0]) is None and ch.channel([1.0] * 29 + [float('nan')]) is None
    assert ch.channel([5.0] * 30)['dir'] == 'sideways'


def test_missing_days_and_assets_are_skipped():
    px = dict(THREE, GLD=[None] * 20 + trend(0)[20:], TLT=trend(0)[:-1] + [None])
    rows = ch.build(ohlc(px), DOLLAR)
    assert [r['t'] for r in rows] == ['SPY', 'TLT', 'DXY']
    assert rows[1]['date'] < rows[0]['date']


def test_section_draws_four_tiles(tmp_path):
    p = tmp_path / 'o.json'
    p.write_text(json.dumps(ohlc(THREE)))
    h = rs.channels_html({'dollarIndex': DOLLAR}, str(p))
    assert h.count('<svg') == h.count('</svg>') == 4 and '<script' not in h and 'nan' not in h
    assert 'SPY: SIDEWAYS' in h and 'GLD: DOWN' in h and 'Dollar: UP' in h
    nums = [float(v) for pts in re.findall(r'points="([^"]+)"', h) for v in re.split('[ ,]', pts)]
    assert min(nums) >= 0 and max(nums) <= 600


def test_bad_data_never_stops_the_page(tmp_path):
    assert rs.channels_html({'dollarIndex': DOLLAR}, str(tmp_path / 'none.json')) == ''
    for bad in ('', '[]', '{}', '{"dates":["x"],"t":{}}', json.dumps({'dates': ['bad'] * 40, 't': {'SPY': [[1, 1, 1, 1 + i, 1] for i in range(40)]}})):
        p = tmp_path / 'b.json'
        p.write_text(bad)
        assert rs.channels_html({}, str(p), str(p)) == ''


def test_dollar_source():
    assert ch.dollar_closes({'dollarIndex': DOLLAR}, {'days': ['x']}) == [tuple(x) for x in DOLLAR]
    hist = {'fetchedAt': DAYS[-1] + 'T16:00:00Z', 'days': DAYS, 'closes': {'DX-Y.NYB': trend(0.01)}}
    assert ch.dollar_closes({}, hist)[-1][0] == DAYS[-2]   # the fetch day itself may be a midday price
    assert ch.dollar_closes(None, None) == []


def test_dollar_reads_only_stock_market_sessions():
    rows = ch.build(ohlc(THREE), DOLLAR + [['2099-01-03', 500.0]])
    assert rows[-1]['t'] == 'DXY' and rows[-1]['date'] == DAYS[-1] and 500.0 not in rows[-1]['closes']


def test_no_dollar_keeps_the_other_three(tmp_path):
    p = tmp_path / 'o.json'
    p.write_text(json.dumps(ohlc(THREE)))
    h = rs.channels_html({}, str(p), str(tmp_path / 'none.json'))
    assert h.count('<svg') == 3 and 'Dollar:' not in h
