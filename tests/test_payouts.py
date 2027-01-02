"""A fund payout the price source left out is counted once, and only once (mtl/payouts.py)."""
import json
import sys
import types

import pytest

from mtl import payouts

RAW = [('2026-12-28', 31.91, 32.02, 31.91, 32.0), ('2026-12-29', 32.01, 32.17, 31.99, 32.15),
       ('2026-12-30', 30.5, 30.5, 30.38, 30.5), ('2026-12-31', 30.59, 30.77, 30.56, 30.73)]


def closes(rows):
    return [round(r[-1], 2) for r in rows]


def test_the_listed_payout_is_taken_out_of_the_earlier_prices():
    out = payouts.fix('DBMF', RAW)
    assert closes(out) == [30.24, 30.38, 30.5, 30.73]      # the adjusted closes stockanalysis.com shows
    assert [round(x, 2) for x in out[1][1:4]] == [30.25, 30.4, 30.23] and out[2:] == RAW[2:]
    assert closes(payouts.fix('DBMF', [(r[0], r[4]) for r in RAW])) == [30.24, 30.38, 30.5, 30.73]   # date and close only


def test_it_is_never_counted_twice():
    once = payouts.fix('DBMF', RAW)
    assert payouts.fix('DBMF', once) == once
    later = [(r[0], *(x * 0.9962 for x in r[1:])) for r in once]      # the source caught up, and a March payout followed
    assert payouts.fix('DBMF', later) == later
    still = [(r[0], *(x * 0.9962 for x in r[1:])) for r in RAW]       # the March payout only: December is still missing
    assert round(payouts.fix('DBMF', still)[1][4] / 0.9962, 2) == 30.38


def test_other_series_are_left_alone():
    assert payouts.fix('SPY', RAW) == RAW and payouts.fix('DBMF', []) == []
    assert payouts.fix('DBMF', RAW[:2]) == RAW[:2] and payouts.fix('DBMF', RAW[2:]) == RAW[2:]       # one side only
    gap = [('2026-11-02', 31.0)] + [(r[0], r[4]) for r in RAW[2:]]
    assert payouts.fix('DBMF', gap) == gap                                                          # too far apart to tell
    out = {'SPY': RAW, 'DBMF': RAW}
    payouts.fix_all(out)
    assert out['SPY'] is RAW and closes(out['DBMF'])[1] == 30.38


@pytest.mark.parametrize('text', [None, 'broken', '{}', '{"payouts": [{"t": "DBMF"}]}', '[]'])
def test_a_missing_or_damaged_list_changes_nothing(tmp_path, text):
    f = tmp_path / 'p.json'
    if text is not None:
        f.write_text(text)
    assert payouts.load(f) == [] and payouts.fix('DBMF', RAW, payouts.load(f)) == RAW


def test_the_list_is_sound():
    for p in json.load(open(payouts.PATH))['payouts']:
        assert p in payouts.load()
        true, seen = p['after'] / p['before'] / payouts.factor(p), p['after'] / p['before']
        assert abs(true - 1) < 0.03 < abs(seen - true)          # the two cases are far enough apart to tell


@pytest.mark.parametrize('adjusted,want', [(True, 30.38), (False, 32.15)])
def test_the_scan_download_counts_it_in_adjusted_prices_only(monkeypatch, adjusted, want):
    pd = pytest.importorskip('pandas')
    sys.path.insert(0, 'scripts')
    import momentum_scan as ms
    df = pd.DataFrame([[*r[1:], 1000] for r in RAW], index=pd.to_datetime([r[0] for r in RAW]),
                      columns=pd.MultiIndex.from_product([['DBMF'], ['Open', 'High', 'Low', 'Close', 'Volume']]))
    monkeypatch.setitem(sys.modules, 'yfinance', types.SimpleNamespace(download=lambda *a, **k: df))
    monkeypatch.setattr(ms, 'fill_holes', lambda *a, **k: None)
    for k in ('PRICE_CACHE', 'TIINGO_KEY'):
        monkeypatch.delenv(k, raising=False)
    assert round(ms.fetch(['DBMF'], adjusted=adjusted)['DBMF'][1][4], 2) == want


def test_the_money_flow_download_counts_it(monkeypatch):
    pd = pytest.importorskip('pandas')
    sys.path.insert(0, 'scripts')
    import flow_box
    df = pd.DataFrame({'Close': [r[4] for r in RAW]}, index=pd.to_datetime([r[0] for r in RAW]))
    monkeypatch.setitem(sys.modules, 'yfinance', types.SimpleNamespace(Ticker=lambda t: types.SimpleNamespace(history=lambda **k: df)))
    assert closes(flow_box.closes('DBMF', '2026-01-01'))[1] == 30.38
