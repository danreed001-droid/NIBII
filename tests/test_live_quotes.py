import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import live_quotes as lq  # noqa: E402

# Fri Dec 11, 2026 (EST): regular 14:30-21:00 UTC, after hours to 01:00 UTC
RS, RE = 1796999400, 1797022800


def chart(price, rtime, bars):
    return {'chart': {'result': [{'meta': {'regularMarketPrice': price, 'regularMarketTime': rtime,
                                           'currentTradingPeriod': {'regular': {'start': RS, 'end': RE}}},
                                  'timestamp': [t for t, _ in bars], 'indicators': {'quote': [{'close': [c for _, c in bars]}]}}]}}


def test_after_hours_trade_is_measured_after_the_close():
    e = lq.entry(chart(81.78, RE, [(RE - 60, 81.77), (RE + 3600, 81.9), (RE + 3660, None)]), now=RE + 4000)
    assert e == {'day': '2026-12-11', 'reg': 81.78, 't': RE, 'closed': True,
                 'ext': {'k': 'post', 'd': '2026-12-11', 'p': 81.9, 't': RE + 3600}}


def test_market_hours_price_is_live_and_has_no_extended_move():
    e = lq.entry(chart(82.1, RS + 3600, [(RS - 600, 81.6), (RS + 3600, 82.1)]), now=RS + 3650)
    assert e['closed'] is False and 'ext' not in e


def test_pre_market_trade():
    e = lq.entry(chart(81.78, RE - 86400, [(RS - 3600, 81.6)]), now=RS - 3000)
    assert e['day'] == '2026-12-10' and e['closed'] is True and e['ext']['k'] == 'pre' and e['ext']['d'] == '2026-12-11'


def test_last_nights_after_hours_trade_stays_after_hours_the_next_morning():
    """Dec 24, 2026, 7:20 am: Yahoo's period was already Thursday's while its last trades were Wednesday evening's. They
    were labelled pre-market for Wednesday, which the card can't place, so the extended-hours column vanished."""
    close = RE - 86400   # Thu Dec 10, 4 pm; the period (RS, RE) is Friday's
    e = lq.entry(chart(81.78, close, [(close - 60, 81.77), (close + 14340, 81.9)]), now=RS - 7800)
    assert e['day'] == '2026-12-10' and e['ext'] == {'k': 'post', 'd': '2026-12-10', 'p': 81.9, 't': close + 14340}
    assert 'ext' not in lq.entry(chart(81.78, close, [(close - 60, 81.77)]), now=RS - 7800)   # no trade after the close


def test_tiingos_pre_market_trade_beats_yahoos_from_the_evening_before():
    ya = {'day': '2026-12-23', 'reg': 1.0, 't': 1, 'closed': True, 'ext': {'k': 'post', 'd': '2026-12-23', 'p': 1.1, 't': 2}}
    ti = {'day': '2026-12-23', 'reg': 1.0, 't': 1, 'closed': True, 'ext': {'k': 'pre', 'd': '2026-12-24', 'p': 1.2, 't': 3}}
    assert lq.merge(ti, ya)['ext']['k'] == 'pre'


def test_futures_come_from_the_saved_hourly_price():
    fut = {'p': 7443.25, 'base': 7442.25, 'd': '2026-12-23', 't': 1798073190}
    assert lq.futures({'prices': {'equities': {'price': 1, 'sinceClose': fut}}}) == fut
    assert lq.futures({'prices': {'equities': {'price': 1, 'sinceClose': None}}}) is None and lq.futures({}) is None


def test_refresh_reads_the_futures_and_falls_back_to_the_saved_price(monkeypatch):
    """Dec 24, 2026: Update now left the futures at the hourly fetch's price; it now reads them itself."""
    import fetch_live
    now = datetime.now(lq.NY)
    fut = {'p': 7490.0, 'base': 7442.25, 'd': '2026-12-23', 't': 2}
    monkeypatch.setattr(fetch_live, 'fetch_ohlc', lambda *a, **k: [(now.isoformat(), 1, 1, 1, 1.0)])
    monkeypatch.setattr(fetch_live, 'since_close', lambda bars, **k: fut)
    assert lq.fetch_futures() == fut
    monkeypatch.setattr(fetch_live, 'since_close', lambda bars, **k: None)
    assert lq.fetch_futures() is None
    monkeypatch.setattr(fetch_live, 'fetch_ohlc', lambda *a, **k: 1 / 0)
    assert lq.fetch_futures() is None
    assert lq.newest(None, dict(fut, t=1), fut) == fut and lq.newest(None, fut, None) == fut and lq.newest(None) is None


def test_bad_chart_is_skipped():
    assert lq.entry({'chart': {'result': None}}) is None


def test_tickers_are_your_holdings_the_plans_and_the_havens():
    calls = {'moves': {'2026-12-07': {'to': 'DBMF'}, '2026-12-14': {'to': 'mix', 'mix': {'MRNA': 0.5, 'brk.b': 0.5}},
                       '2026-12-15': {'m': 'del'}}}
    scan = {'plan': {'auto': {'boostx': {'holdings': ['MU', 'MRNA']}, 'rotation': {'whip': {'held': 'TLT', 'half': None}}}}}
    assert lq.held_tickers(calls, scan) == ['SPY', 'QQQ', 'TLT', 'GLD', 'DBMF', 'MRNA', 'BRK.B', 'MU']


def test_tiingo_quote_in_market_hours_and_after_the_close():
    q = [{'ticker': 'tlt', 'tngoLast': 82.1, 'timestamp': '2026-12-14T11:04:00-05:00', 'prevClose': 81.78,
          'last': 82.1, 'lastSaleTimestamp': '2026-12-14T11:03:58-05:00'},
         {'ticker': 'MU', 'tngoLast': 770.0, 'timestamp': '2026-12-14T16:30:00-05:00', 'prevClose': 756.75,
          'last': 771.5, 'lastSaleTimestamp': '2026-12-14T16:29:00-05:00'}]
    now = datetime(2026, 12, 14, 16, 31, tzinfo=lq.NY).timestamp()
    got = lq.tiingo_entries(q, now=now)
    assert got['TLT']['day'] == '2026-12-14' and got['TLT']['reg'] == 82.1 and 'ext' not in got['TLT']
    assert got['TLT']['closed'] is True   # read after 4 pm: that price is no longer moving
    assert got['MU']['closed'] is True and got['MU']['ext'] == {'k': 'post', 'd': '2026-12-14', 'p': 771.5, 't': got['MU']['ext']['t']}


def test_tiingo_quote_before_the_open_is_the_previous_close():
    q = [{'ticker': 'TLT', 'tngoLast': 81.6, 'timestamp': '2026-12-14T08:15:00-05:00', 'prevClose': 81.78,
          'last': 81.6, 'lastSaleTimestamp': '2026-12-14T08:14:00-05:00'}]
    e = lq.tiingo_entries(q, now=datetime(2026, 12, 14, 8, 16, tzinfo=lq.NY).timestamp())['TLT']
    assert e['day'] == '2026-12-11' and e['reg'] == 81.78 and e['closed'] is True and e['ext']['k'] == 'pre'


def test_merge_takes_tiingos_day_price_and_yahoos_extended_hours():
    ti = {'day': '2026-12-14', 'reg': 82.2, 't': 1, 'closed': True, 'src': 'tiingo', 'ext': {'k': 'post', 'd': '2026-12-14', 'p': 82.25, 't': 1}}
    ya = {'day': '2026-12-14', 'reg': 82.19, 't': 1, 'closed': True, 'ext': {'k': 'post', 'd': '2026-12-14', 'p': 82.3, 't': 2}}
    assert lq.merge(ti, ya)['reg'] == 82.2 and lq.merge(ti, ya)['ext']['p'] == 82.3
    assert lq.merge(None, ya)['reg'] == 82.19 and lq.merge(ti, None)['ext']['p'] == 82.25 and lq.merge(None, None) is None


def test_scheduled_runs_hourly_in_the_day_and_every_4_hours_overnight():
    ny = lq.NY
    at = lambda d, h, mi=7: datetime(2026, 12, d, h, mi, tzinfo=ny)
    assert all(lq.in_hours(t) for t in (at(14, 5), at(14, 12), at(14, 20), at(13, 21, 37), at(14, 1, 37), at(14, 21, 37), at(18, 1, 37)))
    assert not any(lq.in_hours(t) for t in (at(14, 4), at(14, 20, 37), at(14, 21, 7), at(14, 1, 7), at(14, 23), at(15, 3), at(13, 20, 37), at(13, 12),
                                            at(18, 21, 37), at(24, 21, 37), at(25, 12)))   # Fri 9:37 pm, Christmas Eve night, Christmas


def test_no_fresh_price_keeps_the_old_time(monkeypatch):
    prev = {'at': 1000, 'q': {'SPY': {'day': '2026-12-11', 'reg': 700.0, 't': 1, 'closed': True}}}
    monkeypatch.setattr(lq, 'fetch_tiingo', lambda ts: {})
    def boom(t):
        raise OSError('down')
    monkeypatch.setattr(lq, 'fetch', boom)
    doc = lq.snapshot(['SPY'], prev)
    assert doc['fresh'] == 0 and doc['at'] == 1000 and doc['q']['SPY']['reg'] == 700.0


def test_yahoo_falls_back_to_its_second_server(monkeypatch):
    seen = []
    class R:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"ok": 1}'
    def urlopen(req, timeout=0):
        seen.append(req.full_url.split('/')[2])
        if 'query1' in req.full_url:
            raise OSError('refused')
        return R()
    monkeypatch.setattr(lq.urllib.request, 'urlopen', urlopen)
    assert lq.fetch('SPY') == {'ok': 1} and seen == ['query1.finance.yahoo.com', 'query2.finance.yahoo.com']


def test_watchdog_calls_live_prices_late_only_in_trading_hours():
    from datetime import datetime
    mon_10am = datetime(2026, 12, 14, 10, 0, tzinfo=lq.NY)
    assert lq.late({'at': mon_10am.timestamp() - 3 * 3600}, mon_10am)
    assert not lq.late({'at': mon_10am.timestamp() - 3600}, mon_10am)
    assert not lq.late({'at': 0}, datetime(2026, 12, 13, 12, 0, tzinfo=lq.NY))   # Sunday
    assert not lq.late({'at': 0}, datetime(2026, 12, 14, 6, 0, tzinfo=lq.NY))    # before 7 am
    assert lq.late(None, mon_10am)


def test_nasdaq_overnight_trade_leads_into_the_next_session():
    from datetime import datetime
    info = {'data': {'marketStatus': 'Global Trading Session', 'primaryData': {'lastSalePrice': '$237.53', 'lastTradeTimestamp': 'Dec 13, 2026 9:59 PM ET',
                                                                               'bidPrice': '$237.30', 'askPrice': '$237.90'}}}
    sun_10pm = datetime(2026, 12, 13, 22, 0, tzinfo=lq.NY).timestamp()
    x = lq.nasdaq_night(info, sun_10pm)
    assert x == {'k': 'night', 'd': '2026-12-14', 'p': 237.53, 't': int(datetime(2026, 12, 13, 21, 59, tzinfo=lq.NY).timestamp())}
    early = {'data': {'primaryData': {'lastSalePrice': '$1,001.00', 'lastTradeTimestamp': 'Dec 15, 2026 3:10 AM ET', 'bidPrice': '$1,000.00', 'askPrice': '$1,000.50'}}}
    x2 = lq.nasdaq_night(early, datetime(2026, 12, 15, 3, 20, tzinfo=lq.NY).timestamp())
    assert x2['d'] == '2026-12-15' and x2['p'] == 1000.25   # a trade outside the quotes: the midpoint
    thin = {'data': {'primaryData': {'lastSalePrice': '$32.38', 'lastTradeTimestamp': 'Dec 13, 2026 9:23 PM ET', 'bidPrice': 'N/A', 'askPrice': 'N/A'}}}
    assert lq.nasdaq_night(thin, sun_10pm) is None   # no quotes on both sides: not trusted
    day = {'data': {'primaryData': {'lastSalePrice': '$10', 'lastTradeTimestamp': 'Dec 11, 2026 4:00 PM ET'}}}
    assert lq.nasdaq_night(day, sun_10pm) is None   # a day-session price is not an overnight one
    assert lq.nasdaq_night({'data': None}) is None


def test_overnight_wins_only_when_it_is_the_latest_trade():
    ya = {'day': '2026-12-11', 'reg': 81.78, 't': 1, 'closed': True, 'ext': {'k': 'post', 'd': '2026-12-11', 'p': 81.84, 't': 100}}
    night = {'k': 'night', 'd': '2026-12-14', 'p': 81.71, 't': 200}
    assert lq.merge(None, ya, night)['ext'] == night
    assert lq.merge(None, ya, dict(night, t=50))['ext']['k'] == 'post'
    assert lq.merge(None, ya)['ext']['k'] == 'post'
