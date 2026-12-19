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
    out = ep.fred('DFF', wait=lambda s: None, folder=str(tmp_path), standin=None, today=datetime(2026, 12, 18), backups={})
    assert len(out) == 400 and set(out.values()) == {3.5} and ep.FRED_USED['DFF'] == 'saved copy'
    with pytest.raises(OSError):                                       # a month stale is too old for a daily series
        ep.fred('DFF', wait=lambda s: None, folder=str(tmp_path), standin=None, today=datetime(2027, 1, 20), backups={})


def test_monthly_series_may_be_older(tmp_path):
    monthly = {f'{y}-{m:02d}-01': 1.0 for y in range(2020, 2027) for m in range(1, 13) if (y, m) <= (2026, 11)}
    assert ep.fresh_enough(monthly, datetime(2026, 12, 18))            # November's reading in mid-December is normal
    assert not ep.fresh_enough(monthly, datetime(2027, 4, 1))
    assert not ep.fresh_enough(daily(n=10), datetime(2026, 12, 18))   # too short to count


def test_yahoo_stands_in_for_the_curve_when_both_fail(tmp_path, monkeypatch):
    monkeypatch.setattr(ep, '_fred_csv', flaky(99, {})[0])
    out = ep.fred('T10Y3M', wait=lambda s: None, folder=str(tmp_path), standin=lambda sid: daily(v=0.4), backups={})
    assert len(out) == 400 and ep.FRED_USED['T10Y3M'] == 'yahoo'
    with pytest.raises(OSError):                                       # no stand-in for inflation: it reports the failure
        ep.fred('CPIAUCSL', wait=lambda s: None, folder=str(tmp_path), standin=lambda sid: {}, backups={})


def test_a_short_download_is_not_saved_over_the_good_copy(tmp_path, monkeypatch):
    ep.save_fred_cache('UNRATE', daily(v=4.4), str(tmp_path))
    monkeypatch.setattr(ep, '_fred_csv', lambda sid, timeout: {'2026-12-01': 9.9})
    out = ep.fred('UNRATE', wait=lambda s: None, folder=str(tmp_path), standin=None, today=datetime(2026, 12, 18), backups={})
    assert set(out.values()) == {4.4} and len(ep.load_fred_cache('UNRATE', str(tmp_path))) == 400


# --- the agencies FRED copies from, as backups ---------------------------------------------------------------

TSY = ('Date,"1 Mo","1.5 Month","2 Mo","3 Mo","4 Mo","6 Mo","1 Yr","2 Yr","3 Yr","5 Yr","7 Yr","10 Yr","20 Yr","30 Yr"\n'
       '12/18/2026,4.31,4.35,4.44,4.42,4.52,4.61,4.74,4.81,4.82,4.82,4.88,4.98,5.41,5.37\n'
       '12/17/2026,4.31,4.34,4.44,4.40,4.52,4.60,4.73,4.81,4.81,4.82,4.89,4.99,5.41,5.38\n'
       '12/16/2026,4.30,4.34,4.44,4.40,4.52,4.60,4.73,4.81,4.81,4.82,4.89,4.91,5.41,5.38\n')

EIA = ("<tr> <td class='B6'>&nbsp;&nbsp;2026 Dec- 7 to Dec-11</td> <td class='B3'>83.58</td> <td class='B3'>84.21</td> "
       "<td class='B3'>83.93</td> <td class='B3'>83.75</td> <td class='B3'>79.00</td> </tr> <tr> "
       "<td class='B6'>&nbsp;&nbsp;2026 Dec-14 to Dec-18</td> <td class='B3'>79.19</td> <td class='B3'>77.73</td> "
       "<td class='B3'></td> <td class='B3'></td> <td class='B3'></td> </tr>")


def test_treasury_curve_is_ten_year_less_three_month():
    out = ep.backup_treasury_curve('2026-12-16', get=lambda url, data=None: TSY if '/2026/' in url else '')
    assert out == {'2026-12-17': 0.59, '2026-12-18': 0.56}                # FRED's T10Y3M on those days


def test_eia_weekly_rows_become_daily_oil_prices():
    out = ep.backup_eia_wti('2026-12-10', get=lambda url, data=None: EIA)
    assert out == {'2026-12-11': 79.0, '2026-12-14': 79.19, '2026-12-15': 77.73}


def test_fed_funds_is_carried_over_weekends_like_fred():
    import json
    rows = [{'effectiveDate': d, 'percentRate': v} for d, v in (('2026-12-11', 4.14), ('2026-12-14', 4.12))]
    out = ep.backup_effr('2026-12-10', {'2026-12-10': 4.15}, get=lambda url, data=None: json.dumps({'refRates': rows}))
    assert out == {'2026-12-11': 4.14, '2026-12-12': 4.14, '2026-12-13': 4.14, '2026-12-14': 4.12}


def test_bls_both_series_in_one_request_and_a_refusal_is_not_retried(monkeypatch):
    import json
    calls = []
    res = {'status': 'REQUEST_SUCCEEDED', 'Results': {'series': [
        {'seriesID': 'CUSR0000SA0', 'data': [{'year': '2026', 'period': 'M11', 'value': '337.196'},
                                             {'year': '2026', 'period': 'M10', 'value': '337.476'}]},
        {'seriesID': 'LNS14000000', 'data': [{'year': '2026', 'period': 'M11', 'value': '4.0'}]}]}}
    monkeypatch.setattr(ep, '_BLS', {})
    get = lambda url, data=None: calls.append(url) or json.dumps(res)
    assert ep.backup_bls('CPIAUCSL')('2026-10-01', get=get) == {'2026-11-01': 337.196}
    assert ep.backup_bls('UNRATE')('2026-10-01', get=get) == {'2026-11-01': 4.0}
    assert len(calls) == 1
    monkeypatch.setattr(ep, '_BLS', {})
    refused = lambda url, data=None: calls.append(url) or json.dumps({'status': 'REQUEST_NOT_PROCESSED', 'message': ['daily threshold']})
    for sid in ('CPIAUCSL', 'UNRATE'):
        with pytest.raises(RuntimeError):
            ep.backup_bls(sid)('2026-10-01', get=refused)
    assert len(calls) == 2


def test_sahm_gauge_rebuilt_from_the_jobless_rate():
    u = {f'{y}-{m:02d}-01': 4.0 for y in (2024, 2025) for m in range(1, 13)}
    u.update({'2026-01-01': 4.3, '2026-02-01': 4.6, '2026-03-01': 4.9})
    out = ep.backup_sahm('2025-12-01', unrate=u)
    assert out == {'2026-01-01': 0.1, '2026-02-01': 0.3, '2026-03-01': 0.6}   # 3-month average less the year's low


def test_a_refused_download_uses_the_saved_copy_topped_up_from_the_agency(tmp_path, monkeypatch):
    old = daily(n=400, end=date(2026, 12, 10), v=0.5)
    ep.save_fred_cache('T10Y3M', old, str(tmp_path))
    monkeypatch.setattr(ep, '_fred_csv', flaky(99, {})[0])
    newer = {'2026-12-11': 0.6, '2026-12-14': 0.7, '2026-12-09': 9.9}      # an older date never overwrites the copy
    out = ep.fred('T10Y3M', wait=lambda s: None, folder=str(tmp_path), standin=None, today=datetime(2026, 12, 15),
                  backups={'T10Y3M': lambda since, saved: newer})
    assert out['2026-12-14'] == 0.7 and out['2026-12-09'] == 0.5 and len(out) == 402
    assert ep.FRED_USED['T10Y3M'] == 'backup'
    assert ep.load_fred_cache('T10Y3M', str(tmp_path)) == old                # the copy keeps FRED's figures only
    broken = {'T10Y3M': lambda since, saved: (_ for _ in ()).throw(OSError('down'))}
    out = ep.fred('T10Y3M', wait=lambda s: None, folder=str(tmp_path), standin=None, today=datetime(2026, 12, 15),
                  backups=broken)
    assert out == old and ep.FRED_USED['T10Y3M'] == 'saved copy'
