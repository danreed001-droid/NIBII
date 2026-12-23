import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
from momentum_scan import minute_bar  # noqa: E402

NY = ZoneInfo('America/New_York')


def at(h, m, day=21):
    return datetime(2026, 10, day, h, m, tzinfo=NY)


def test_builds_the_day_from_regular_session_minutes():
    rows = [(at(9, 29), 1, 99, 0.5, 1),            # before the open: ignored
            (at(9, 30), 10, 11, 9, 10.5),
            (at(12, 0), 10.5, 13, 10, 12),
            (at(15, 59), 12, 12.5, 11.5, 12.25),
            (at(16, 0), 12.25, 50, 1, 40),          # after the close: ignored
            (at(15, 0, day=20), 5, 60, 0.1, 5)]     # the day before: ignored
    assert minute_bar('2026-10-21', rows) == ('2026-10-21', 10.0, 13.0, 9.0, 12.25)


def test_none_without_minutes_that_day():
    assert minute_bar('2026-10-21', [(at(15, 0, day=20), 5, 6, 4, 5)]) is None
    assert minute_bar('2026-10-21', [(at(10, 0), 5, 6, 4, float('nan'))]) is None

import pytest  # noqa: E402


# --- a trading day the daily history skips altogether (Dec 23, 2026: no Dec 22 row for almost every stock) ---

def _minutes(day, o, h, l, c):
    return [(at(9, 30, day=day), o, h, l, o), (at(12, 0, day=day), o, h, l, c), (at(15, 59, day=day), c, h, l, c)]


def test_hole_bars_rebuilds_a_skipped_day_scaled_to_the_series():
    from momentum_scan import hole_bars
    rows = [('2026-10-19', 9.0, 9.9, 8.1, 9.0), ('2026-10-20', 4.5, 5.4, 3.6, 4.5), ('2026-10-22', 7, 8, 6, 7)]
    mins = _minutes(20, 5, 6, 4, 5) + _minutes(21, 10, 13, 9, 12) + _minutes(22, 7, 8, 6, 7)
    got = hole_bars(rows, ['2026-10-21'], mins)
    assert len(got) == 1 and got[0][0] == '2026-10-21' and got[0][1:] == pytest.approx((9.0, 11.7, 8.1, 10.8))   # the series sits 10% under the traded prices
    assert hole_bars(rows, ['2026-10-16'], mins) == []                       # no minute bars that far back
    assert hole_bars(rows[:1] + rows[2:], ['2026-10-21'], _minutes(21, 10, 13, 9, 12) + _minutes(22, 7, 8, 6, 7)) == [('2026-10-21', 10.0, 13.0, 9.0, 12.0)]   # scaled by the day after


def test_fill_holes_uses_the_page_then_minute_bars_and_reports_the_rest(tmp_path, monkeypatch):
    import json
    import pandas as pd
    import momentum_scan as M
    from mtl import backup_prices as bp
    monkeypatch.delenv('PRICE_CACHE', raising=False)
    bp.reset()
    days = ['2026-10-19', '2026-10-20', '2026-10-21', '2026-10-22']
    series = lambda: [(d, 10.0, 11.0, 9.0, 10.0) for d in days if d != '2026-10-21']   # noqa: E731
    out = {'AAA': series(), 'BBB': series(), 'CCC': series(), 'DDD': [(d, 10.0, 11.0, 9.0, 10.0) for d in days]}
    page = tmp_path / 'ohlc.json'
    page.write_text(json.dumps({'dates': days[:3], 'n': {}, 't': {'AAA': [[10, 11, 9, 10, 5], [10, 11, 9, 10, 6], [20, 22, 18, 21, 7]]}}))
    asked = []

    def download(ts):
        asked.append(list(ts))
        idx = pd.DatetimeIndex([at(9, 30, day=20), at(15, 59, day=20), at(9, 30, day=21), at(15, 59, day=21)])
        cols = pd.MultiIndex.from_product([['BBB', 'CCC'], ['Open', 'High', 'Low', 'Close']])
        df = pd.DataFrame(float('nan'), index=idx, columns=cols)
        for c, v in zip(('Open', 'High', 'Low', 'Close'), ([10, 10, 30, 31], [11, 11, 33, 33], [9, 9, 29, 29], [10, 10, 31, 32])):
            df[('BBB', c)] = v
        return df
    vols = {}
    M.fill_holes(out, list(out), False, vols, download=download, page=str(page))
    assert out['AAA'][2] == ('2026-10-21', 20.0, 22.0, 18.0, 21.0) and vols == {'AAA': {'2026-10-21': 7}}   # the page's official bar
    assert asked == [['BBB', 'CCC']]                                         # only what is still missing is asked for
    assert out['BBB'][2] == ('2026-10-21', 30.0, 33.0, 29.0, 32.0)           # rebuilt from the minutes, no volume
    assert len(out['CCC']) == 3 and len(out['DDD']) == 4
    u = bp.used()
    assert u['hole'] == ['AAA', 'BBB'] and u['hole_open'] == ['CCC']
    M.fill_holes(out, ['DDD'], download=lambda ts: 1 / 0, page=str(page))    # no holes: nothing is downloaded
    bad = {'EEE': series()}
    M.fill_holes(bad, ['EEE'], download=lambda ts: 1 / 0, page=str(page))    # a failed download leaves the series as it was
    assert len(bad['EEE']) == 3 and 'EEE' in bp.used()['hole_open']
    bp.reset()
