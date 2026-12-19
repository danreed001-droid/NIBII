"""FRED downloads (scripts/event_patterns.fred): retries, the saved copy, and the Yahoo stand-in."""
from datetime import date, datetime, timedelta

import pytest

from scripts import event_patterns as ep


def daily(n=400, end=date(2026, 12, 17), v=1.0):
    return {(end - timedelta(days=i)).isoformat(): v for i in range(n)}


def flaky(fails, ser):
    calls = []

    def get(sid, timeout):
        calls.append(sid)
        if len(calls) <= fails:
            raise OSError('HTTP Error 403: Forbidden')
        return ser
    return get, calls


def test_a_refused_download_is_tried_again_and_saved(tmp_path, monkeypatch):
    get, calls = flaky(2, daily())
    monkeypatch.setattr(ep, '_fred_csv', get)
    waits = []
    out = ep.fred('T10Y3M', wait=waits.append, folder=str(tmp_path), standin=None)
    assert len(out) == 400 and len(calls) == 3 and waits == list(ep.FRED_TRIES[1:3])
    assert ep.FRED_USED['T10Y3M'] == 'fred'
    assert ep.load_fred_cache('T10Y3M', str(tmp_path)) == out          # the good copy is kept


def test_the_saved_copy_stands_in_while_it_is_recent(tmp_path, monkeypatch):
    ep.save_fred_cache('DFF', daily(v=3.5), str(tmp_path))
    monkeypatch.setattr(ep, '_fred_csv', flaky(99, {})[0])
    out = ep.fred('DFF', wait=lambda s: None, folder=str(tmp_path), standin=None, today=datetime(2026, 12, 18))
    assert len(out) == 400 and set(out.values()) == {3.5} and ep.FRED_USED['DFF'] == 'saved copy'
    with pytest.raises(OSError):                                       # a month stale is too old for a daily series
        ep.fred('DFF', wait=lambda s: None, folder=str(tmp_path), standin=None, today=datetime(2027, 1, 20))


def test_monthly_series_may_be_older(tmp_path):
    monthly = {f'{y}-{m:02d}-01': 1.0 for y in range(2020, 2027) for m in range(1, 13) if (y, m) <= (2026, 11)}
    assert ep.fresh_enough(monthly, datetime(2026, 12, 18))            # November's reading in mid-December is normal
    assert not ep.fresh_enough(monthly, datetime(2027, 4, 1))
    assert not ep.fresh_enough(daily(n=10), datetime(2026, 12, 18))   # too short to count


def test_yahoo_stands_in_for_the_curve_when_both_fail(tmp_path, monkeypatch):
    monkeypatch.setattr(ep, '_fred_csv', flaky(99, {})[0])
    out = ep.fred('T10Y3M', wait=lambda s: None, folder=str(tmp_path), standin=lambda sid: daily(v=0.4))
    assert len(out) == 400 and ep.FRED_USED['T10Y3M'] == 'yahoo'
    with pytest.raises(OSError):                                       # no stand-in for inflation: it reports the failure
        ep.fred('CPIAUCSL', wait=lambda s: None, folder=str(tmp_path), standin=lambda sid: {})


def test_a_short_download_is_not_saved_over_the_good_copy(tmp_path, monkeypatch):
    ep.save_fred_cache('UNRATE', daily(v=4.4), str(tmp_path))
    monkeypatch.setattr(ep, '_fred_csv', lambda sid, timeout: {'2026-12-01': 9.9})
    out = ep.fred('UNRATE', wait=lambda s: None, folder=str(tmp_path), standin=None, today=datetime(2026, 12, 18))
    assert set(out.values()) == {4.4} and len(ep.load_fred_cache('UNRATE', str(tmp_path))) == 400
