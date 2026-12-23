import gzip
import json

import pytest

from mtl import backup_prices as bp


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    monkeypatch.delenv('PRICE_CACHE', raising=False)
    monkeypatch.delenv('TIINGO_KEY', raising=False)
    bp.reset()
    yield
    bp.reset()


def rows(*closes, start=26):
    return [(f'2026-10-{start + i:02d}', c, c + 1, c - 1, c) for i, c in enumerate(closes)]


def test_text_round_trip():
    r = rows(10.5, 11.25)
    t = bp.to_text(r, {'2026-10-26': 1200})
    assert bp.from_text(t) == (r, {'2026-10-26': 1200})


def test_merge_keeps_older_saved_rows_rescaled_to_join():
    old = bp.to_text(rows(10, 20, 30, start=21), {})        # 21, 22, 23
    new = rows(15, 16, start=22)                              # Yahoo's history now starts on the 22nd, rebased
    got, _ = bp.from_text(bp.merge(old, new, {}))
    assert [r[0] for r in got] == ['2026-10-21', '2026-10-22', '2026-10-23']
    assert got[0][4] == pytest.approx(7.5) and got[1][4] == 15


def test_quote_appends_the_missing_close():
    r, v = bp.append('AAA', rows(10, 11), {}, False, '2026-10-28',
                     quote=('2026-10-28', 11, 13, 10.5, 12.5, 900, 11))
    assert r[-1] == ('2026-10-28', 11.0, 13.0, 10.5, 12.5) and v == {'2026-10-28': 900}
    assert r[:2] == rows(10, 11)


def test_split_between_rescales_the_history():
    r, v = bp.append('AAA', rows(100, 110), {'2026-10-27': 50}, False, '2026-10-28',
                     quote=('2026-10-28', 56, 57, 54, 56, 200, 55))   # 2-for-1: yesterday's close is now 55
    assert [x[4] for x in r] == [50, 55, 56] and v['2026-10-27'] == 100


def test_dividend_rescales_only_the_adjusted_series():
    q = ('2026-10-28', 10, 10, 10, 10, None, 9.9)
    assert bp.append('AAA', rows(9, 10), {}, True, '2026-10-28', quote=q)[0][0][4] == pytest.approx(9 * 0.99)
    assert bp.append('AAA', rows(9, 10), {}, False, '2026-10-28', quote=q)[0][0][4] == 9


def test_no_append_from_an_old_or_early_quote():
    assert bp.append('AAA', rows(10, 11), {}, False, '2026-10-28', quote=('2026-10-27', 1, 1, 1, 1, 1, 1)) is None
    assert bp.append('AAA', rows(10, 11, 12), {}, False, '2026-10-27', quote=('2026-10-28', 1, 1, 1, 1, 1, 1)) is None
    assert bp.append('AAA', rows(10, 11), {}, False, '2026-10-28', quote=None) is None


def test_fred_fills_only_when_it_agrees_on_the_last_day():
    ser = {'2026-10-27': 4.0, '2026-10-28': 4.1}
    r, _ = bp.append('^TNX', rows(3.9, 4.0), {}, False, '2026-10-28', fred_ser=ser)
    assert r[-1] == ('2026-10-28', 4.1, 4.1, 4.1, 4.1)
    assert bp.append('^TNX', rows(39, 40), {}, False, '2026-10-28', fred_ser=ser) is None   # other scale


def test_fill_does_nothing_unless_switched_on():
    out = {'AAA': rows(10)}
    bp.fill(out, ['AAA', 'BBB'], target='2026-10-28')
    assert out == {'AAA': rows(10)} and bp._cache is None


def test_fill_from_saved_copy_and_quotes_then_saves(tmp_path, monkeypatch):
    path = tmp_path / 'p.json.gz'
    with gzip.open(path, 'wt') as f:
        json.dump({'raw': {'BBB': bp.to_text(rows(20, 21), {'2026-10-27': 5})}, 'adj': {}}, f)
    monkeypatch.setenv('PRICE_CACHE', str(path))
    monkeypatch.setenv('TIINGO_KEY', 'x')
    monkeypatch.setattr(bp, '_quotes', {'AAA': ('2026-10-28', 12, 12, 12, 12, 7, 11),
                                        'BBB': ('2026-10-28', 22, 22, 22, 22, 8, 21)})
    out, vol = {'AAA': rows(10, 11)}, {}
    bp.fill(out, ['AAA', 'BBB', 'CCC'], volumes=vol, target='2026-10-28')
    assert out['AAA'][-1][4] == 12 and out['BBB'][-1][4] == 22 and 'CCC' not in out
    assert vol['BBB'] == {'2026-10-27': 5, '2026-10-28': 8}
    u = bp.used()
    assert u['tiingo'] == ['AAA', 'BBB'] and u['cache'] == [] and not u['yahoo_down']
    bp.save()
    with gzip.open(path, 'rt') as f:
        saved = json.load(f)['raw']
    assert bp.from_text(saved['BBB'])[0][-1][0] == '2026-10-28' and 'CCC' not in saved


def test_saved_copy_without_a_quote_is_reported_as_early():
    bp._cache = {'raw': {'BBB': bp.to_text(rows(20, 21), {})}, 'adj': {}}
    bp._quotes = {}
    import os
    os.environ['PRICE_CACHE'] = '/nonexistent/p.json.gz'
    try:
        out = {}
        bp.fill(out, ['BBB'], target='2026-10-28')
    finally:
        del os.environ['PRICE_CACHE']
    assert out['BBB'] == rows(20, 21)
    lines = bp.problems(bp.used(), '2026-10-28')
    assert len(lines) == 1 and 'saved copy' in lines[0] and 'BBB' in lines[0]


def test_yahoo_down_when_most_of_a_large_request_was_missing(monkeypatch):
    monkeypatch.setenv('TIINGO_KEY', 'x')
    tick = [f'T{i}' for i in range(30)]
    bp._quotes = {t: ('2026-10-28', 2, 2, 2, 2, 1, 1) for t in tick}
    out = {t: rows(1, 1) for t in tick[:10]}                   # 10 a day short, 20 up to date
    out.update({t: rows(1, 1, 1) for t in tick[10:]})
    bp.fill(out, tick, target='2026-10-28')
    assert bp.used()['tiingo'] == sorted(tick[:10]) and not bp.used()['yahoo_down']
    out = {t: rows(1, 1) for t in tick}                        # now 40 of 60 asked were short
    bp.fill(out, tick, target='2026-10-28')
    u = bp.used()
    assert u['yahoo_down'] and all(out[t][-1][0] == '2026-10-28' for t in tick)
    lines = bp.problems(u, '2026-10-28')
    assert len(lines) == 1 and 'backup source' in lines[0]


def test_a_skipped_session_is_reported(monkeypatch):
    monkeypatch.setenv('TIINGO_KEY', 'x')
    bp._quotes = {'AAA': ('2026-10-28', 2, 2, 2, 2, 1, 1)}
    out = {'AAA': rows(1)}                                      # stops on the 26th: the 27th is missing
    bp.fill(out, ['AAA'], target='2026-10-28')
    assert [r[0] for r in out['AAA']] == ['2026-10-26', '2026-10-28']
    assert bp.used()['gap'] == ['AAA']
    assert any('skip a session' in x for x in bp.problems(bp.used(), '2026-10-28'))


def test_a_few_filled_closes_stay_off_the_page():
    assert bp.problems({'tiingo': ['IWM'], 'cache': [], 'fred': [], 'gap': []}, '2026-10-28') == []
    many = [f'T{i}' for i in range(12)]
    assert len(bp.problems({'tiingo': many, 'cache': [], 'fred': [], 'gap': []}, '2026-10-28')) == 1


def test_a_series_stopped_for_days_is_left_stopped(monkeypatch):
    # Kenvue (Nov 2026): bought out, Yahoo stops on its last day, but Tiingo's quote still carries that price
    monkeypatch.setenv('TIINGO_KEY', 'x')
    tick = [f'T{i}' for i in range(30)]
    bp._quotes = {t: ('2026-10-28', 2, 2, 2, 2, 1, 1) for t in tick}
    out = {t: rows(1, 1, 1) for t in tick}                     # up to date (26-28)
    out['T0'] = [('2026-10-22', 1, 1, 1, 1)]                    # stopped on the 22nd: 23, 26, 27 missing
    out['T1'] = rows(1)                                         # one session missing (the 27th): filled as before
    bp.fill(out, tick, target='2026-10-28')
    u = bp.used()
    assert out['T0'][-1][0] == '2026-10-22' and u['stale'] == ['T0']
    assert out['T1'][-1][0] == '2026-10-28' and u['gap'] == ['T1'] and not u['yahoo_down']


def test_stopped_series_still_filled_when_yahoo_is_down_or_the_request_is_small(monkeypatch):
    monkeypatch.setenv('TIINGO_KEY', 'x')
    bp._quotes = {'SPY': ('2026-10-28', 2, 2, 2, 2, 1, 1)}
    out = {'SPY': [('2026-10-22', 1, 1, 1, 1)]}                 # a small request (the index, the havens)
    bp.fill(out, ['SPY'], target='2026-10-28')
    assert out['SPY'][-1][0] == '2026-10-28' and bp.used()['stale'] == []
    tick = [f'T{i}' for i in range(30)]
    bp._quotes = {t: ('2026-10-28', 2, 2, 2, 2, 1, 1) for t in tick}
    out = {t: [('2026-10-22', 1, 1, 1, 1)] for t in tick}       # Yahoo down for days: fill them all
    bp.fill(out, tick, target='2026-10-28')
    assert all(out[t][-1][0] == '2026-10-28' for t in tick) and bp.used()['stale'] == []


# --- a trading day Yahoo's daily history skips in the middle of a series (Dec 23, 2026: no Dec 22 row) ---

def holed(*closes, skip='2026-12-22'):
    days = ['2026-12-17', '2026-12-18', '2026-12-21', '2026-12-22', '2026-12-23']
    return [(d, c, c + 1, c - 1, c) for d, c in zip(days, closes) if d != skip]


def test_session_gaps_finds_skipped_trading_days_only():
    assert bp.session_gaps(holed(1, 2, 3, 4, 5)) == ['2026-12-22']
    assert bp.session_gaps(holed(1, 2, 3, 4, 5, skip=None)) == []          # the weekend of Dec 19-20 is no gap
    assert bp.session_gaps([('2026-12-24', 1, 1, 1, 1), ('2026-12-28', 1, 1, 1, 1)]) == []   # nor Christmas
    assert bp.session_gaps(holed(1, 2, 3, 4, 5)[-1:]) == [] and bp.session_gaps([]) == []
    long = [('2026-12-10', 1, 1, 1, 1)] + holed(1, 2, 3, 4, 5)              # Dec 11-16 missing too
    assert bp.session_gaps(long, look=1) == ['2026-12-22'] and len(bp.session_gaps(long)) == 5
    assert bp.insert_row(holed(1, 2, 3, 4, 5), ('2026-12-22', 9, 9, 9, 9))[3][0] == '2026-12-22'
    assert bp.insert_row(holed(1, 2, 3, 4, 5, skip=None), ('2026-12-22', 9, 9, 9, 9))[3][4] == 4   # never over a row that is there


def test_saved_copy_restores_a_skipped_day_and_keeps_it(tmp_path, monkeypatch):
    path = tmp_path / 'px.json.gz'
    monkeypatch.setenv('PRICE_CACHE', str(path))
    full = holed(10, 20, 30, 40, 50, skip=None)[:4]                          # last night's run: through Dec 22
    with gzip.open(path, 'wt') as f:
        json.dump({'raw': {'AAA': bp.to_text(full, {'2026-12-22': 777})}, 'adj': {'AAA': bp.to_text(full, {})}}, f)
    out, vols = {'AAA': holed(10, 20, 30, 40, 50)}, {'AAA': {'2026-12-23': 5}}
    bp.fill(out, ['AAA'], False, volumes=vols, target='2026-12-23')
    assert [r[0] for r in out['AAA']][-3:] == ['2026-12-21', '2026-12-22', '2026-12-23'] and out['AAA'][-2][4] == 40
    assert vols['AAA'] == {'2026-12-23': 5, '2026-12-22': 777} and bp.used()['hole'] == ['AAA']
    adj = {'AAA': [(d, o * 0.8, h * 0.8, l * 0.8, c * 0.8) for d, o, h, l, c in holed(10, 20, 30, 40, 50)]}   # tonight's adjusted history sits lower
    bp.fill(adj, ['AAA'], True, target='2026-12-23')
    assert adj['AAA'][-2][0] == '2026-12-22' and adj['AAA'][-2][1:] == pytest.approx((32.0, 32.8, 31.2, 32.0))
    bp.save()
    bp.reset()
    again = {'AAA': holed(10, 20, 30, 40, 50) + [('2026-12-24', 60, 61, 59, 60)]}   # the next night Yahoo still skips it
    bp.fill(again, ['AAA'], False, target='2026-12-24')
    assert [r[4] for r in again['AAA']][-3:] == [40, 50, 60]
    assert bp.problems(bp.used(), '2026-12-24') == []                        # filled with the official prices: no line


def test_page_bars_fill_what_the_copy_lacks(tmp_path):
    page = tmp_path / 'ohlc.json'
    page.write_text(json.dumps({'dates': ['2026-12-21', '2026-12-22'], 'n': {},
                                't': {'AAA': [[30, 31, 29, 30, 100], [40, 41, 39, 40, 200]], 'BBB': [[1, 1, 1, 1, 1], None],
                                      'CCC': [[3, 4, 2, 3, 9], [8, 9, 7, 8, 9]]}}))
    out = {'AAA': [(d, o * 0.9, h * 0.9, l * 0.9, c * 0.9) for d, o, h, l, c in holed(10, 20, 30, 40, 50)],   # dividend-adjusted
           'BBB': holed(1, 1, 1, 1, 1), 'CCC': holed(1, 2, 30, 4, 5), 'DDD': holed(1, 2, 3, 4, 5)}
    vols = {}
    bp.fill_holes_from_page(out, list(out), vols, str(page))
    assert out['AAA'][3][0] == '2026-12-22' and out['AAA'][3][1:] == pytest.approx((36.0, 36.9, 35.1, 36.0)) and vols == {'AAA': {'2026-12-22': 200}}
    assert all(len(out[t]) == 4 for t in ('BBB', 'CCC', 'DDD'))              # no bar, a split in between, not on the page
    assert bp.used()['hole'] == ['AAA']
    bp.fill_holes_from_page(out, ['AAA'], None, str(tmp_path / 'none.json'))   # nothing to do, no file: no error
    assert bp.page_bars(str(tmp_path / 'none.json')) == {}


def test_skipped_days_reach_the_page_only_when_many_were_rebuilt_or_stay_missing():
    for i in range(12):
        bp.note_hole(f'C{i:02d}', '2026-12-22', 'copy')
    assert bp.problems(bp.used(), '2026-12-23') == []
    for i in range(3):
        bp.note_hole(f'M{i}', '2026-12-22', 'minutes')
        bp.note_hole(f'X{i}', '2026-12-22', None)
    assert bp.problems(bp.used(), '2026-12-23') == []                        # a handful is routine
    for i in range(10):
        bp.note_hole(f'M{i}', '2026-12-22', 'minutes')
    p = bp.problems(bp.used(), '2026-12-23')
    assert len(p) == 1 and 'skipped 2026-12-22 for 22 series' in p[0] and 'Nothing to do' in p[0]
    for i in range(10):
        bp.note_hole(f'X{i}', '2026-12-22', None)
    p = bp.problems(bp.used(), '2026-12-23')
    assert len(p) == 2 and '10 price series have no prices for 2026-12-22' in p[1]
    bp.note_hole('X0', '2026-12-22', 'minutes')                              # filled later in the run: no longer missing
    assert 'X0' not in bp.used()['hole_open'] and 'X0' in bp.used()['hole']
