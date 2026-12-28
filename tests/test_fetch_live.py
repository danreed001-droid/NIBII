"""scripts/fetch_live.py: the S&P 500 futures move since the stock market's last close."""
import os
import sys
from datetime import date, datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import fetch_live as fl  # noqa: E402


def bar(d, h, c, m=0):
    return (datetime(2026, 12, d, h, m, tzinfo=fl.NY).isoformat(), c, c, c, c)


def at(d, h, m):
    return datetime(2026, 12, d, h, m, tzinfo=fl.NY)


WED = [bar(23, 14, 7427.25), bar(23, 15, 7442.25), bar(23, 16, 7453.25), bar(23, 18, 7452.5), bar(23, 19, 7443.25)]


def test_evening_move_is_measured_from_that_days_close():
    x = fl.since_close(WED, at(23, 19, 46))
    assert (x['p'], x['base'], x['d']) == (7443.25, 7442.25, '2026-12-23') and x['t'] == int(at(23, 19, 46).timestamp())


def test_next_morning_and_market_hours_still_use_the_last_close():
    for h, m in ((7, 20), (11, 20)):
        x = fl.since_close(WED + [bar(24, h, 7463.5)], at(24, h, m))
        assert (x['base'], x['d']) == (7442.25, '2026-12-23')


def test_early_close_and_the_weekend():
    x = fl.since_close(WED + [bar(24, 12, 7480.0), bar(24, 13, 7482.0)], at(24, 13, 10))   # Christmas Eve: 1 pm
    assert (x['base'], x['d']) == (7480.0, '2026-12-24')
    y = fl.since_close(WED + [bar(24, 12, 7480.0), bar(27, 18, 7490.0)], at(27, 18, 30))   # Sunday evening
    assert (y['base'], y['d']) == (7480.0, '2026-12-24')
    assert [fl.close_hour(d) for d in (date(2026, 11, 27), date(2026, 11, 20), date(2026, 12, 23))] == [13, 16, 16]


def test_an_old_price_is_kept_with_its_own_time():
    x = fl.since_close(WED, at(24, 7, 20))   # Dec 24, 2026: Yahoo had nothing after midnight
    assert x['p'] == 7443.25 and x['t'] == int(at(23, 20, 0).timestamp())
    y = fl.since_close(WED + [bar(24, 12, 7480.0), bar(24, 13, 7482.0)], at(26, 12, 0))   # the weekend after an early close
    assert y['p'] == 7482.0 and y['t'] == int(at(24, 13, 15).timestamp())


def test_missing_bars_give_no_line():
    assert fl.since_close([bar(23, 14, 1.0), bar(23, 19, 2.0)], at(23, 19, 10)) is None   # no closing bar
    assert fl.since_close([], at(24, 7, 20)) is None and fl.since_close(None) is None


def test_bars_on_the_half_hour_after_an_early_close():
    hourly = WED + [bar(24, 10, 7490.0, 30), bar(24, 11, 7494.0, 30), bar(24, 12, 7496.5, 30), bar(28, 8, 7460.0)]   # as Yahoo stamped them
    x = fl.since_close(hourly, at(28, 8, 30))
    assert (x['p'], x['base'], x['d']) == (7460.0, 7496.5, '2026-12-24')


def test_thirty_minute_bars(monkeypatch):
    b = [bar(23, 15, 7441.0), bar(23, 15, 7442.25, 30), bar(23, 16, 7450.0), bar(24, 12, 7495.0), bar(24, 12, 7496.0, 30), bar(24, 13, 7496.5)]
    x = fl.since_close(b, at(26, 12, 0), mins=30)
    assert (x['p'], x['base'], x['d'], x['t']) == (7496.5, 7496.0, '2026-12-24', int(at(24, 13, 15).timestamp()))
    y = fl.since_close(b[:3], at(24, 7, 20), mins=30)
    assert (y['base'], y['t']) == (7442.25, int(at(23, 16, 30).timestamp()))
    seen = {}
    monkeypatch.setattr(fl, 'fetch_ohlc', lambda t, **k: seen.update(k, t=t) or b)
    assert fl.fetch_since_close()['base'] == 7496.0 and seen['t'] == 'ES=F' and seen['interval'] == '30m'
