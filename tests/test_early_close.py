"""mtl/early_close.py: 1 pm closes and holidays for the holdings card."""
import os
import sys
from datetime import date, datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import live_quotes as lq  # noqa: E402
import render_scanner as rs  # noqa: E402
from mtl.early_close import close_hour, page_calendar  # noqa: E402


def test_early_close_days():
    assert [close_hour(date(*d)) for d in ((2026, 12, 24), (2026, 11, 27), (2028, 7, 3), (2026, 12, 23), (2026, 11, 20))] == [13, 13, 13, 16, 16]


def test_page_calendar_lists_holidays_and_early_closes():
    c = page_calendar('2026-12-23')
    assert c['off'][:3] == ['2026-12-25', '2027-01-01', '2027-01-18'] and c['early'] == ['2026-12-24', '2027-11-26']   # Dec 24, 2027 is the Christmas holiday itself
    assert '2026-12-25' in rs.render(dict(asOf='2026-12-23', holdings=[], table=[], trades=[], curves={}, years={}, stats={})).split('"mktCal"', 1)[1][:200]


def test_tiingo_price_is_closed_after_one_on_an_early_close():
    q = [{'ticker': 'MRNA', 'tngoLast': 249.8, 'timestamp': '2026-12-24T13:10:00-05:00', 'prevClose': 252.12,
          'last': 249.8, 'lastSaleTimestamp': '2026-12-24T13:08:00-05:00'}]
    e = lq.tiingo_entries(q, now=datetime(2026, 12, 24, 13, 11, tzinfo=lq.NY).timestamp())['MRNA']
    assert e['closed'] is True and e['ext']['k'] == 'post'
    e = lq.tiingo_entries([dict(q[0], timestamp='2026-12-24T12:50:00-05:00', lastSaleTimestamp='2026-12-24T12:50:00-05:00')],
                          now=datetime(2026, 12, 24, 12, 51, tzinfo=lq.NY).timestamp())['MRNA']
    assert e['closed'] is False and 'ext' not in e


def test_early_close_takes_yahoos_close_not_tiingos_moving_price():
    ti = {'day': '2026-12-24', 'reg': 249.8, 't': 2, 'closed': True, 'src': 'tiingo'}
    ya = {'day': '2026-12-24', 'reg': 250.65, 't': 1, 'closed': True}
    assert lq.merge(ti, ya)['reg'] == 250.65 and lq.merge(ti, dict(ya, closed=False))['reg'] == 249.8
    assert lq.merge(dict(ti, day='2026-12-23'), dict(ya, day='2026-12-23'))['reg'] == 249.8   # a normal day: Tiingo's official close


def test_a_holiday_stamp_is_the_last_sessions_close():
    q = [{'ticker': 'SPY', 'tngoLast': 740.23, 'timestamp': '2026-12-25T16:00:00-05:00', 'prevClose': 740.23,
          'last': 740.23, 'lastSaleTimestamp': '2026-12-25T16:00:00-05:00'}]   # Christmas 2026: the card showed a "Dec 25" column
    e = lq.tiingo_entries(q, now=datetime(2026, 12, 28, 8, 30, tzinfo=lq.NY).timestamp())['SPY']
    assert (e['day'], e['reg'], e['closed']) == ('2026-12-24', 740.23, True) and 'ext' not in e
    assert e['t'] == int(datetime(2026, 12, 24, 13, 0, tzinfo=lq.NY).timestamp())
