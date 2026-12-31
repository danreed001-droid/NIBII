"""The Research tab's "Where price has been staying" (mtl/heatline.py): the groups, the heat and the card."""
import json
import os
import re
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import render_scanner as rs  # noqa: E402
from mtl import heatline  # noqa: E402

DAYS = [f'2026-{m:02d}-{d:02d}' for m in range(1, 5) for d in range(1, 26)]


@pytest.fixture
def scan():
    r = {k: [0] + [10] * (len(DAYS) - 1) for k in ('SPY', 'TLT', 'GLD', 'DBMF', 'XLE')}
    names = [['XLE', 'Energy'], ['GLD', 'Gold'], ['TLT', 'Long bonds'], ['DBMF', 'Futures'], ['SPY', 'S&P 500']]
    return {'marketClock': {'dates': DAYS, 'trend': {'names': names, 'r': r}},
            'plan': {'auto': {'boostx': {'holdings': ['AAA', 'GONE', 'BBB'], 'rows': [{'t': 'AAA', 'n': 'Alpha </script>'}]}}}}


@pytest.fixture
def ohlc(tmp_path):
    bars = [[1, 2, 1, 100 + i, 5] for i in range(60)]
    p = tmp_path / 'ohlc.json'
    p.write_text(json.dumps({'dates': DAYS[40:], 't': {'QQQ': bars, 'AAA': bars, 'BBB': [None] * 10 + bars[10:]}}))
    return str(p)


def test_groups_follow_the_boost_list(scan, ohlc):
    d = heatline.build(scan, ohlc, 'none')
    assert [(g, [k for k, _ in rows]) for g, rows in d['groups']] == [
        ('The market', ['SPY', 'QQQ']), ('Boost list', ['AAA', 'BBB']), ('Safe havens', ['TLT', 'GLD', 'DBMF']), ('Sectors', ['XLE'])]
    assert d['from'] == DAYS[40] and set(d['x']) == {'QQQ', 'AAA', 'BBB'} and all(len(v) == 60 for v in d['x'].values())
    assert d['x']['AAA'][:2] == [0, 100] and d['x']['BBB'][:11] == [None] * 10 + [0]
    scan['plan']['auto']['boostx']['holdings'] = ['BBB']
    assert heatline.build(scan, ohlc, 'none')['groups'][1] == ['Boost list', [['BBB', 'BBB']]]


def test_candles_come_from_the_page_bars_and_the_sector_file(scan, ohlc, tmp_path):
    p = str(tmp_path / 'hb.json')
    rows = [(d, 5.0, 6.0, 4.0, 5.5) for d in DAYS]
    assert heatline.save_bars({'XLE': rows, 'SPY': rows}, DAYS[-2], p) == 1   # sector funds only, nothing after the scan's date
    d = heatline.build(scan, ohlc, p)
    assert d['bars']['XLE'][0] == [5, 6, 4, 5.5] and d['bars']['XLE'][-1] is None and len(d['bars']['XLE']) == 60
    assert d['bars']['QQQ'][1] == [1, 2, 1, 101, 1] and 'SPY' not in d['bars']
    assert heatline.save_bars({}, DAYS[-1], p) == 0 and json.load(open(p))['t']   # a failed fetch keeps the last file


def test_volume_comes_with_the_candles(scan, ohlc, tmp_path):
    p = str(tmp_path / 'hb.json')
    rows = [(d, 5.0, 6.0, 4.0, 5.5) for d in DAYS]
    assert heatline.save_bars({'XLE': rows, 'GLD': rows}, DAYS[-1], p, volumes={'XLE': {d: 2000000 for d in DAYS[1:]}, 'GLD': {DAYS[-1]: 7000}}) == 2
    j = json.load(open(ohlc))
    j['t']['GLD'] = [[5, 6, 4, 5.5, None]] * 60   # gold's prices are in the page's file without volume
    with open(ohlc, 'w') as f:
        json.dump(j, f)
    d = heatline.build(scan, ohlc, p)
    assert d['bars']['XLE'][-1] == [5, 6, 4, 5.5, 2000]   # thousands of shares
    assert d['bars']['GLD'][-1] == [5, 6, 4, 5.5, 7] and d['bars']['GLD'][0] == [5, 6, 4, 5.5]


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_thickness_is_volume_against_the_50_days_before():
    fn = re.search(r'  function relVol.*?\n  }\n', rs.HEATLINE_JS, re.S).group(0)
    r = node(fn + """
      var b = [], i; for (i = 0; i < 80; i++) b.push([1, 1, 1, 1, i === 79 ? 300 : i === 78 ? 50 : 100]);
      console.log(JSON.stringify({ v: relVol(b, 3), none: relVol(b.map(function (q) { return q.slice(0, 4); }), 3), gap: relVol(b.concat([null]), 1) }));""")
    assert r['v'] == [1, .5, 3]   # capped at 3x
    assert r['none'] is None and r['gap'] == [1]   # no saved volume: the plain line; a missing day counts as normal


def test_spy_history_only_grows(tmp_path):
    p = str(tmp_path / 's.json')
    rows = [(d, 5.0, 6.0, 4.0, 5.5) for d in DAYS]
    assert heatline.save_spy(rows, {DAYS[0]: 4000}, DAYS[-2], p) == len(DAYS) - 1   # nothing after the scan's date
    assert json.load(open(p))[0] == [DAYS[0], 5, 6, 4, 5.5, 4]
    assert heatline.save_spy(rows[5:], {}, DAYS[-1], p) == 0 and heatline.save_spy(None, {}, DAYS[-1], p) == 0   # a short or failed download
    assert len(json.load(open(p))) == len(DAYS) - 1 and heatline.save_spy(rows, {}, DAYS[-1], p) == len(DAYS)
    root = os.path.join(os.path.dirname(__file__), '..')
    assert 'docs/spy_history.json' in open(os.path.join(root, '.github', 'workflows', 'scanner.yml')).read()
    assert 'docs/qqq_history.json' in open(os.path.join(root, '.github', 'workflows', 'scanner.yml')).read()
    q = json.load(open(heatline.QQQ))
    assert q[0][0] == '1999-03-10' and len(q) > 6900 and [r[0] for r in q] == sorted({r[0] for r in q})
    h = json.load(open(heatline.SPY))
    assert h[0][0] == '1993-01-29' and len(h) > 8500 and [r[0] for r in h] == sorted({r[0] for r in h})


def test_the_scan_saves_and_commits_the_sector_bars():
    root = os.path.join(os.path.dirname(__file__), '..')
    assert 'heatline.save_bars(ck_bars, as_of, volumes=ck_vol)' in open(os.path.join(root, 'scripts', 'momentum_scan.py')).read()
    assert 'data/heat_bars.json' in open(os.path.join(root, '.github', 'workflows', 'scanner.yml')).read() and os.path.exists(heatline.BARS)


def test_funds_show_without_the_stock_prices_and_nothing_without_the_clock(scan, tmp_path):
    d = heatline.build(scan, str(tmp_path / 'none.json'), 'none')
    assert [g for g, _ in d['groups']] == ['The market', 'Safe havens', 'Sectors'] and d['x'] == {}
    assert rs.heatline_html({}) == '' and rs.heatline_html({'marketClock': {'dates': DAYS}}) == ''
    assert rs.heatline_html({'marketClock': {'dates': 5, 'trend': 7}}) == ''   # a bad file never stops the page


def test_card_is_in_the_research_tab_and_escapes_names(scan, ohlc):
    h = rs.heatline_html(scan, ohlc)
    assert h.count('</script>') == 2 and '__MATH__' not in h and 'How this is made' in h
    assert json.loads(re.search(r'id="hl-data">(.*?)</script>', h, re.S).group(1).replace('<\\/', '</'))['groups'][1][1][0][1] == 'Alpha </script>'
    assert 'id="hl-any"' in h and h.count('<canvas id=') == 6   # two large charts, the big view, the two for any ticker and SPY's history
    assert '<section id="spyall">' in h and h.count('<section') == h.count('</section>') == 2
    i = rs.PAGE.index('__RESEARCH__')
    assert rs.PAGE.rfind('data-tab="research"', 0, i) == rs.PAGE.rfind('data-tab="', 0, i)


def node(js):
    return json.loads(subprocess.run(['node', '-e', rs.HEATLINE_MATH + js], capture_output=True, text=True, check=True).stdout)


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_heat_counts_days_spent_and_never_looks_ahead():
    r = node("""
      var px = [], i; for (i = 0; i < 300; i++) px.push(100 * Math.exp(.05 * Math.sin(i / 9) + .01 * Math.sin(i * 2.3)));
      var a = hlHeat(px, 60, 4, .5), changed = px.slice(); for (i = 270; i < 300; i++) changed[i] = 500 + i;
      var b = hlHeat(changed, 60, 4, .5);
      var flat = px.slice(0, 280); for (i = 0; i < 20; i++) flat.push(100); var f = hlHeat(flat, 20, 4, .5);
      console.log(JSON.stringify({ same: a.o.slice(0, 29 * 4 + 1).every(function (x, i) { return x === b.o[i]; }), differs: a.o[230] !== b.o[230], n: a.o.length,
        flat: [f.o[0], f.o[4], f.o[f.o.length - 1]], short: hlHeat(px.slice(0, 10), 60, 4, .5), gap: hlHeat([null].concat(px.slice(0, 59)), 60, 4, .5),
        level: [0, 50, 230].every(function (i) { return hlLevel(a, a.v[i], i) === a.o[i]; }), away: hlLevel(a, a.v[230] * 3, 230), later: hlLevel(a, a.v[100], 100) === hlLevel(b, a.v[100], 100),
        prices: hlPrices([null, 0, 100, -100], 0, 3) }));""")
    assert r['same'] and r['differs'] and r['n'] == 59 * 4 + 1
    assert r['flat'] == [.25, 1.25, 19.25]   # a flat price heats up by one day a day
    assert r['level'] and r['away'] == 0 and r['later']   # inside a candle: the same count at any price, never from later days
    assert r['short'] is None and r['gap'] is None
    assert r['prices'][:2] == [None, 1] and r['prices'][3] == pytest.approx(1.01 * .99)


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_card_script_parses(scan, ohlc, tmp_path):
    js = re.findall(r'<script>(.*?)</script>', rs.heatline_html(scan, ohlc), re.S)
    assert len(js) == 1
    p = tmp_path / 'card.js'
    p.write_text(js[0])
    subprocess.run(['node', '--check', str(p)], check=True)


def test_card_is_shared_by_market_and_research():
    page = rs.PAGE
    spot, market = page.index('<i id="hl-market" hidden></i>'), page.index('__CHANNELS__')
    assert market < spot < page.index('__DROPODDS__')   # in the Market tab, under "Which way is each one heading?"
    assert 'share(t)' in page and page.count('id="hl-market"') == 1


def test_weekly_history_for_the_5_and_10_year_buttons(tmp_path):
    from datetime import date, timedelta
    d0, rows = date(2015, 11, 2), []
    while d0 <= date(2026, 12, 30):
        if d0.weekday() < 5:
            rows.append((d0.isoformat(), 5.0, 6.0 + d0.weekday(), 4.0, 5.5))
        d0 += timedelta(days=1)
    vol = {r[0]: 2_000_000 for r in rows}
    w = heatline.weeks(rows, vol, '2026-12-30')
    assert w[0][0] == '2016-01-01' and w[1] == ['2016-01-08', 5, 10, 4, 5.5, 2000]   # ten years and more, each week's highest high
    assert w[-1][0] == '2026-12-25'   # never the unfinished week
    f = str(tmp_path / 'w')
    assert heatline.save_weekly({'AAA': rows, 'BRK-B': rows[-300:], 'EMPTY': []}, {'AAA': vol}, '2026-12-30', f) == 2
    assert heatline.save_weekly({'AAA': rows[-300:]}, {}, '2026-12-30', f) == 0   # a short download never replaces a longer file
    assert json.load(open(os.path.join(f, 'AAA.json'))) == w and heatline.save_weekly({'AAA': rows}, {'AAA': vol}, '2027-01-08', f) == 1
    root = os.path.join(os.path.dirname(__file__), '..')
    assert 'docs/weekly ' in open(os.path.join(root, '.github', 'workflows', 'scanner.yml')).read() and os.path.isdir(heatline.WEEKLY)   # git add fails on a missing folder
    assert 'heatline.save_weekly(wk_, wk_vol, as_of)' in open(os.path.join(root, 'scripts', 'momentum_scan.py')).read()


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_weeks_and_days_join_without_a_gap_and_survive_a_split():
    fn = re.search(r'  function wkOf.*?\n  }\n', rs.HEATLINE_JS, re.S).group(0)
    r = node(fn + """
      var w = [['2026-01-02', 1, 1, 1, 40, 5], ['2026-01-09', 1, 1, 1, 44, 5], ['2026-01-16', 1, 1, 1, 48, 5]], d = [['2026-01-07', 1, 1, 1, 10.5, 9], ['2026-01-09', 1, 1, 1, 11, 9], ['2026-01-12', 1, 1, 1, 11.5, 9], ['2026-01-16', 1, 1, 1, 12, 9]];
      var j = spyJoin(w, d); console.log(JSON.stringify({ d: j[0].map(function (b) { return b[0]; }), c: j[0].map(function (b) { return b[4]; }), z: j[1], none: spyJoin(null, d)[1], apart: spyJoin([['2020-01-03', 1, 1, 1, 40, 5]], d)[1] }));""")
    assert r['d'] == ['2026-01-02', '2026-01-09', '2026-01-12', '2026-01-16'] and r['c'] == [10, 11, 11.5, 12]   # the 4-for-1 split is taken out
    assert r['z'] == 2 and r['none'] == 0 and r['apart'] == 0


def test_no_range_button_is_ever_dead():
    assert "b.disabled = r !==" not in rs.HEATLINE_JS and 'so this is all of it' in rs.HEATLINE_JS


def test_whole_daily_histories(tmp_path):
    f = str(tmp_path / 'daily')
    rows = [(d, 50.0, 60.0, 40.0, 55.123) for d in DAYS]
    assert heatline.save_daily({'AAA': rows, 'NEW': rows[:5]}, {'AAA': {DAYS[0]: 4567890}}, DAYS[-1], f) == 1   # too few days: no file
    j = json.load(open(os.path.join(f, 'AAA.json')))
    assert j['d'] == DAYS[0] and len(j['g']) == len(DAYS) - 1 and all(len(j[k]) == len(DAYS) for k in 'ohlcv')
    assert (j['o'][0], j['h'][0], j['l'][0], j['c'][0], j['v'][0]) == (50, 60, 40, 55.123, 4570)
    end = heatline.date.fromisoformat(DAYS[0]).toordinal() + sum(j['g'])
    assert heatline.date.fromordinal(end).isoformat() == DAYS[-1]
    assert heatline.save_daily({'AAA': rows[len(rows) // 2:]}, {}, DAYS[-1], f) == 0   # half a download never replaces the file
    later = heatline.date.fromordinal(end + 91).isoformat()
    assert heatline.daily_due(['AAA', 'ZZZ'], DAYS[-1], folder=f) == ['ZZZ'] and heatline.daily_due(['AAA', 'ZZZ'], later, folder=f) == ['ZZZ', 'AAA']
    assert heatline.daily_due(['AAA', 'ZZZ'], later, most=1, folder=f) == ['ZZZ']
    old = [(d.replace(d[:4], str(int(d[:4]) - 30)), *r) for d, *r in rows]   # a broken start in the 1990s is dropped
    broken = [(b[0], *(x / 10 for x in b[1:])) if i < 9 else b for i, b in enumerate(old)]
    assert heatline.save_daily({'BAD': broken}, {}, DAYS[-1], f) == 1 and json.load(open(os.path.join(f, 'BAD.json')))['d'] == old[9][0]
    wf = open(os.path.join(os.path.dirname(__file__), '..', '.github', 'workflows', 'scanner.yml')).read()
    assert ' docs/daily ' in wf


def test_one_ticker_entry_drives_both_cards():
    src = open(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'render_scanner.py')).read()
    assert src.count('id="ha-in"') == 1 and 'hs-in' not in src   # one box; the "any dates" card follows it
    assert 'spyFollow(t);' in src and src.count('class="hl-chg"') == 2 and 'if (k !== AT) anyGo(k);' in src and src.index('id="ha-in"') < src.index('id="hl-rows"')


def test_any_dates_card_says_daily_or_weekly():
    src = open(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'render_scanner.py')).read()
    assert src.count('id="hs-v"') == 1 and 'spyView(S);' in src and '1Y daily' not in src
    assert src.count('class="hl-vw"') == 5   # 1 month, 1 year, the big view, candles, heat


def test_price_scale_is_normal_unless_log_is_picked(scan, ohlc):
    h = rs.heatline_html(scan, ohlc)
    assert "sy = 'auto'" in h and "log: sy === 'log'" in h and h.count('data-hsy="auto"') == h.count('data-hsy="log"') == 1


def test_weekly_boxes_on_the_heat_chart_and_no_ignored_taps(scan, ohlc):
    h = rs.heatline_html(scan, ohlc)
    assert h.count('id="ha-bk"') == 1 and "AS, ar, fr, { at: ah, candle: 1, week: aw," in h
    assert "sr = b.getAttribute('data-hsr'); if (!SH) { spySeg(); return; }" in h   # a range picked while prices load is kept


def test_small_charts_are_two_per_row_and_not_stretched(scan, ohlc):
    h = rs.heatline_html(scan, ohlc)
    assert "#hl-rows { display: grid; grid-template-columns: 1fr 1fr;" in rs.HEATLINE_CSS and ".hl-r canvas { height: 96px;" in rs.HEATLINE_CSS
    assert "#hl-rows { display: block; }" in rs.HEATLINE_CSS   # one per row on a phone
    assert h.index("'<span class=\"hl-v\">'") < h.index("data-r=\"m\" aria-hidden")   # name, numbers, then the charts
