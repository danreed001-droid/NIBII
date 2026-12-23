"""The weekly-cross watch (mtl/crossline.py): the tested rules on real bars, the nightly paper record and its page card."""
import json
import os
import sys
from datetime import date, datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
from mtl import calendar_nyse as cn, crossline as CL  # noqa: E402

with open(os.path.join(ROOT, 'tests', 'fixtures', 'crossline_bars.json')) as _fh:
    BARS = {t: [tuple(b) for b in bs] for t, bs in json.load(_fh)['bars'].items()}


def test_week_bounds_and_zigzag():
    bars = [('2024-01-04', 1, 1, 1, 1), ('2024-01-05', 1, 1, 1, 1), ('2024-01-08', 1, 1, 1, 1), ('2024-01-12', 1, 1, 1, 1),
            ('2024-01-16', 1, 1, 1, 1)]
    assert CL.week_bounds(bars) == [(0, 2), (2, 4), (4, 5)]
    assert CL.week_bounds([]) == []
    h = [10, 11, 12, 11, 10, 10.5, 11.5, 12.5, 11.6]
    l = [9.5, 10.5, 11.5, 10.4, 9.8, 10, 11, 12, 11.4]
    piv, mode, cur = CL.zigzag(h, l, 0.10)
    assert piv == [('L', 0), ('H', 2), ('L', 4)] and mode == 'up' and cur == 7
    b, a = CL._fit([0, 1, 2], [1.0, 3.0, 5.0])
    assert abs(b - 2) < 1e-12 and abs(a - 1) < 1e-12


def test_the_tested_setups_come_out_as_in_the_test():
    """Dec 23, 2026: the port reproduces the lab test (t376) on the same bars: HON Aug 2024 sold at the channel top, XOM
    Feb 2013 stopped out, WMT Aug 2025 skipped for too little room."""
    hon = CL.history(BARS['HON'])
    assert [(r['day'], r['status']) for r in hon] == [('2024-08-16', 'open')]
    r = hon[0]
    assert r['buy']['d'] == '2024-08-23' and abs(r['buy']['px'] - 200.15) < 0.01 and round(r['buy']['ratio'], 2) == 2.91
    assert r['trade']['why'] == 'top' and r['trade']['d'] == '2024-11-12' and round(r['trade']['ret'] * 100, 2) == 17.86
    assert r['option']['why'] == 'top' and round(r['option']['ret'] * 100) == 328
    xom = CL.history(BARS['XOM'], since='2011-01-01')[0]
    assert (xom['day'], xom['status'], xom['trade']['why'], xom['trade']['d']) == ('2013-02-15', 'open', 'stop', '2013-02-25')
    assert round(xom['trade']['ret'] * 100, 2) == -1.86 and round(xom['option']['ret'] * 100) == -34
    wmt = CL.history(BARS['WMT'])[0]
    assert (wmt['day'], wmt['status'], round(wmt['buy']['ratio'], 2)) == ('2025-08-29', 'skipped', 0.89) and 'trade' not in wmt


def test_a_setup_uses_nothing_after_its_cross_week():
    bars = BARS['HON']
    cut = [b for b in bars if b[0] <= '2024-08-16']
    full, part = CL._weeks(bars), CL._weeks(cut)
    j = len(part[4]) - 1
    a, b = CL.setup_at(bars, j, full), CL.setup_at(cut, j, part)
    assert a and b and a['day'] == b['day'] == '2024-08-16'
    assert abs(a['d']['a0'] - b['d']['a0']) < 1e-12 and abs(a['w']['b'] - b['w']['b']) < 1e-12 and a['lo'] == b['lo']
    assert CL.setup_at(cut, j - 1, part) is None and CL.setup_at(cut, 5, part) is None


def _nightly(t, start, first, last, tweak=None, scale_after=None):
    """The paper record after running update() every session from `first` to `last` on the fixture's bars for `t`."""
    doc = dict(CL.new_doc(), start=start)
    days = [b[0] for b in BARS[t] if first <= b[0] <= last]
    seen = []
    for d in days:
        bars = [b for b in BARS[t] if b[0] <= d]
        if tweak:
            bars = tweak(bars)
        if scale_after and d > scale_after[0]:   # a dividend later lowers every earlier adjusted price together
            bars = [(b[0],) + tuple(x * scale_after[1] for x in b[1:]) for b in bars]
        CL.update(doc, {t: bars}, {t: 'Name of ' + t}, d, cn.week_ended(d))
        row = doc['setups'][0] if doc['setups'] else None
        seen.append((d, row['status'] if row else None))
    return doc, seen


def test_nightly_record_waits_buys_and_closes():
    doc, seen = _nightly('HON', '2024-08-01', '2024-08-12', '2024-11-15')
    st = dict(seen)
    assert st['2024-08-15'] is None                      # the cross week is not over yet
    assert st['2024-08-16'] == 'waiting' and st['2024-08-22'] == 'waiting'
    assert st['2024-08-23'] == 'open' and st['2024-11-11'] == 'open' and st['2024-11-12'] == 'closed' == st['2024-11-15']
    r = doc['setups'][0]
    assert len(doc['setups']) == 1 and r['found'] == '2024-08-16' and r['name'] == 'Name of HON'
    assert r['buy']['d'] == '2024-08-23' and abs(r['buy']['px'] - 200.15) < 0.01 and round(r['buy']['ratio'], 2) == 2.91 and r['buy']['nextOpen']
    assert r['exit'] == dict(d='2024-11-12', px=r['exit']['px'], why='top') and round(r['ret'] * 100, 2) == 17.86
    assert round(r['opt']['ret'] * 100) == 328 and r['opt']['why'] == 'top' and r['chart'] is None and 'last' not in r
    S = doc['summary']
    assert (S['found'], S['closed'], S['won'], S['open'], S['waiting'], S['optWon']) == (1, 1, 1, 0, 0, 1) and round(S['avg'] * 100, 2) == 17.86


def test_waiting_row_says_what_would_make_it_a_buy():
    doc, _ = _nightly('HON', '2024-08-01', '2024-08-12', '2024-08-20')
    r = doc['setups'][0]
    assert r['status'] == 'waiting' and r['lo'] < r['hi'] < r['maxBuy'] < r['top'] and r['last']['d'] == '2024-08-20'
    assert abs(r['maxBuy'] - (r['top'] + r['lo']) / 2) < 0.01          # halfway between the stop and the channel top
    C = r['chart']
    assert C['d1'] == '2024-08-20' and len(C['w']) == 60 and len(C['pts']) == 4 and C['cross'][0] < C['cross'][1] <= C['w'][-1][1]
    assert C['line'][1] < C['line'][3] and C['top'][3] > C['line'][3] and C['lo'] == r['lo']


def test_a_later_dividend_adjustment_does_not_move_the_result():
    plain, _ = _nightly('HON', '2024-08-01', '2024-08-12', '2024-11-15')
    adj, _ = _nightly('HON', '2024-08-01', '2024-08-12', '2024-11-15', scale_after=('2024-09-13', 0.99))
    a, b = plain['setups'][0], adj['setups'][0]
    assert b['status'] == 'closed' and b['exit']['d'] == a['exit']['d'] and abs(b['ret'] - a['ret']) < 1e-6
    assert abs(b['exit']['px'] - a['exit']['px']) < 0.01 and abs(b['opt']['ret'] - a['opt']['ret']) < 1e-3   # in the buy day's own prices


def test_failed_and_skipped_setups_are_logged_and_left_alone():
    def no_green(bars):   # the buy week closes under the cross high
        return [(b[0], b[1], b[2], b[3], min(b[4], 195.0)) if b[0] == '2024-08-23' else b for b in bars]
    doc, seen = _nightly('HON', '2024-08-01', '2024-08-12', '2024-09-06', tweak=no_green)
    assert dict(seen)['2024-08-22'] == 'waiting' and doc['setups'][0]['status'] == 'failed'
    assert 'did not close green' in doc['setups'][0]['why'] and doc['setups'][0]['chart'] is None and 'buy' not in doc['setups'][0]

    def low_breaks(bars):   # the cross low breaks on the Tuesday of the buy week: no need to wait for Friday
        return [(b[0], b[1], b[2], b[3] * 0.9, b[4]) if b[0] == '2024-08-20' else b for b in bars]
    doc, seen = _nightly('HON', '2024-08-01', '2024-08-12', '2024-08-23', tweak=low_breaks)
    assert dict(seen)['2024-08-19'] == 'waiting' and dict(seen)['2024-08-20'] == 'failed' and 'low broke' in doc['setups'][0]['why']

    doc, seen = _nightly('WMT', '2025-08-01', '2025-08-25', '2025-09-19')
    r = doc['setups'][0]
    assert dict(seen)['2025-08-29'] == 'waiting' and r['status'] == 'skipped' and round(r['buy']['ratio'], 2) == 0.89 and 'opt' not in r
    assert doc['summary']['skipped'] == 1 and doc['summary']['closed'] == 0


def test_only_setups_from_the_start_day_on_and_a_missed_night_is_caught_up():
    doc, _ = _nightly('HON', '2024-08-19', '2024-08-12', '2024-11-15')     # the cross week ended before the record began
    assert doc['setups'] == [] and doc['asOf'] == '2024-11-15'
    doc = dict(CL.new_doc(), start='2024-08-01')                           # first run three weeks after the cross
    CL.update(doc, {'HON': [b for b in BARS['HON'] if b[0] <= '2024-09-06']}, {}, '2024-09-06', True)
    r = doc['setups'][0]
    assert r['status'] == 'open' and r['buy']['d'] == '2024-08-23' and r['last']['n'] == 9 and r['last']['ret'] is not None
    assert r['opt'].get('last') is not None and r['chart'] and r['name'] == 'HON'
    stale = dict(CL.new_doc(), start='2024-08-01')                         # no close for tonight: the stock is left out
    CL.update(stale, {'HON': [b for b in BARS['HON'] if b[0] <= '2024-08-15']}, {}, '2024-08-16', True)
    assert stale['setups'] == []


def test_stopped_trade_and_option_expiry():
    doc, seen = _nightly('XOM', '2013-02-01', '2013-02-11', '2013-03-01')
    r = doc['setups'][0]
    assert r['status'] == 'closed' and r['exit']['why'] == 'stop' and r['exit']['d'] == '2013-02-25' and r['days'] == 1
    assert round(r['ret'] * 100, 2) == -1.86 and round(r['opt']['ret'] * 100) == -34 and doc['summary']['won'] == 0
    bars = [('2024-01-%02d' % (i + 1), 100.0, 100.5, 99.5, 100.0) for i in range(28)] + [(f'd{i:03d}', 100.0, 100.5, 99.5, 100.0) for i in range(80)]
    op = CL.follow_option(bars, 27, 100.0, 90.0, 150.0, 0.0, 0.2)
    assert op['why'] == 'expiry' and op['ret'] == -1.0                  # flat for three months: the premium is gone
    tr = CL.follow(bars + [(f'e{i:03d}', 100.0, 100.5, 99.5, 101.0) for i in range(260)], 27, 100.0, 90.0, 150.0, 0.0)
    assert tr['why'] == 'time' and tr['i'] == 27 + CL.CAP - 1 and abs(tr['ret'] - (101 * (1 - CL.SLIP) / (100 * (1 + CL.SLIP)) - 1)) < 1e-12
    assert CL.realized_vol(bars, 27) == CL.OPT_VOL_FLOOR


def test_script_writes_the_record_and_skips_a_thin_night(tmp_path, monkeypatch):
    import cross_watch as CW
    from mtl import health
    monkeypatch.setattr(CW, 'load_sp500', lambda: {'HON': ('Honeywell', 'Industrials')})
    monkeypatch.setattr(CL, 'START', '2024-08-01')
    out = tmp_path / 'cross_watch.json'
    now = datetime(2024, 8, 16, 22, 30, tzinfo=timezone.utc)
    got = {}

    def fetch(tickers, start=None, adjusted=False):
        got.update(tickers=tickers, start=start, adjusted=adjusted)
        return {'HON': [b for b in BARS['HON'] if b[0] <= '2024-08-16']}
    doc = CW.main(now=now, fetch=fetch, path=str(out))
    assert got['tickers'] == ['HON'] and got['adjusted'] is True and got['start'] < '2022-01-01'
    saved = json.loads(out.read_text())
    assert saved['asOf'] == '2024-08-16' and saved['scanned'] == 1 and saved['setups'][0]['status'] == 'waiting' == doc['setups'][0]['status']
    logged = []
    monkeypatch.setattr(health, 'load', lambda: [])
    monkeypatch.setattr(health, 'save', lambda entries: logged.extend(entries))
    try:
        CW.main(now=datetime(2024, 8, 19, 22, 30, tzinfo=timezone.utc), fetch=fetch, path=str(out))   # Monday's close is missing
        raise AssertionError('a night without prices must stop')
    except SystemExit as e:
        assert 'only 0 of 1' in str(e)
    assert logged and logged[0]['src'] == 'crosswatch' and 'plan is unaffected' in logged[0]['text']
    assert json.loads(out.read_text())['asOf'] == '2024-08-16'             # the record is left as it was


def test_page_card(tmp_path):
    import render_scanner as R
    assert R.crosswatch_html(str(tmp_path / 'none.json')) == ''
    p = tmp_path / 'cw.json'
    empty = dict(CL.new_doc(), asOf='2026-12-23', scanned=503, summary=CL.summary(CL.new_doc()))
    p.write_text(json.dumps(empty))
    h = R.crosswatch_html(str(p))
    assert 'id="crosswatch"' in h and 'data-tab="research"' in h and 'Nothing to watch tonight' in h and '503' in h
    assert 'nothing logged yet' in h and 'Watch only' in h and '<svg' not in h and 'momentum' not in h.lower()
    doc, _ = _nightly('HON', '2024-08-01', '2024-08-12', '2024-08-20')
    doc['scanned'] = 1
    p.write_text(json.dumps(doc))
    h = R.crosswatch_html(str(p))
    assert 'data-tab="today"' in h and 'waiting for the buy week' in h and 'It becomes a buy only if' in h and h.count('<svg') == 1
    assert 'Name of HON' in h and f"${doc['setups'][0]['hi']:,.2f}" in h and 'Paper record: 1 setup since' in h
    doc, _ = _nightly('HON', '2024-08-01', '2024-08-12', '2024-08-27')
    p.write_text(json.dumps(doc))
    h = R.crosswatch_html(str(p))
    assert 'data-tab="today"' in h and 'new paper buy' in h and 'Modelled 3-month option' in h and 'not a real quote' in h and 'the next open was' in h
    doc, _ = _nightly('HON', '2024-08-01', '2024-08-12', '2024-10-15')
    p.write_text(json.dumps(doc))
    h = R.crosswatch_html(str(p))
    assert 'data-tab="research"' in h and 'paper trade open' in h and '1 paper trade open' in h and h.count('<svg') == 1
    doc, _ = _nightly('HON', '2024-08-01', '2024-08-12', '2024-11-15')
    p.write_text(json.dumps(doc))
    h = R.crosswatch_html(str(p))
    assert 'sold at the channel top' in h and '+17.9%' in h and '+328%' in h and '1 closed: 1 made money' in h and '<svg' not in h
    doc, _ = _nightly('WMT', '2025-08-01', '2025-08-25', '2025-09-19')
    p.write_text(json.dumps(doc))
    assert 'too little room to the channel top' in R.crosswatch_html(str(p))
    p.write_text('{broken')
    assert R.crosswatch_html(str(p)) == ''


def test_page_has_the_card_and_the_workflow_runs_and_commits_it():
    import render_scanner as R
    assert R.PAGE.count('__CROSSWATCH__') == 1
    with open(os.path.join(ROOT, '.github', 'workflows', 'scanner.yml')) as fh:
        wf = fh.read()
    assert 'python scripts/cross_watch.py' in wf and 'data/cross_watch.json' in wf.split('git add ')[1].split('\n')[0]
    assert wf.index('python scripts/cross_watch.py') < wf.index('python scripts/render_scanner.py')
    assert date.fromisoformat(CL.START) <= date(2026, 12, 23)
