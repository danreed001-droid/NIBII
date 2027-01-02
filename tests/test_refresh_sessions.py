"""The backtest refresh never saves an unfinished session's prices as closes (research/backtest/sessions.py)."""
import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from research.backtest import build_plan_history, build_track, sessions

NY = ZoneInfo('America/New_York')


@pytest.mark.parametrize('now,last', [
    ((2026, 11, 20, 12, 30), '2026-11-19'),    # a Friday at mid-day: Thursday
    ((2026, 11, 20, 16, 5), '2026-11-19'),     # just after the bell, closes not out yet
    ((2026, 11, 20, 16, 45), '2026-11-20'),
    ((2026, 11, 21, 12, 0), '2026-11-20'),     # Saturday
    ((2027, 1, 1, 20, 0), '2026-12-31'),       # a holiday
    ((2027, 1, 5, 8, 47), '2027-01-04')])      # the scheduled run
def test_last_finished_session(now, last):
    assert sessions.last_complete(datetime(*now, tzinfo=NY)) == last


def test_every_price_table_is_cut():
    D = dict(bars={'A': [('2026-11-19', 1), ('2026-11-20', 2)], 'B': []}, bench={'SPY': [['2026-11-20', 3]]}, iv={'A': 1})
    out = sessions.keep_dataset(D, '2026-11-19')
    assert out['bars'] == {'A': [('2026-11-19', 1)], 'B': []} and out['bench'] == {'SPY': []} and out['iv'] == {'A': 1}
    assert len(D['bars']['A']) == 2                                          # the input is left alone
    assert sessions.keep({'2026-11-19': 1, '2026-11-20': 2}, '2026-11-19') == {'2026-11-19': 1}


def test_the_builders_leave_it_out_too(tmp_path, monkeypatch):
    monkeypatch.setenv('LAST_SESSION', '2026-11-19')
    line = [['2026-11-18', 100.0], ['2026-11-19', 98.0], ['2026-11-20', 96.0]]
    src, dst = tmp_path / 'c.json', tmp_path / 't.json'
    src.write_text(json.dumps(dict(series={n: dict(pre=line) for n in build_track.KEYS.values()})))
    build_track.main(src, dst)
    T = json.loads(dst.read_text())
    assert T['end'] == '2026-11-19' and all(v[-1][0] == '2026-11-19' for v in T['series'].values())
    src.write_text(json.dumps(dict(sched=[['2026-11-18', {'CASH0': 1.0}], ['2026-11-20', {'TLTX': 1.0}]],
                                   prices={'SPY': dict(line), 'GLDX': dict(line), 'TLTX': dict(line)})))
    build_plan_history.main(src, dst)
    H = json.loads(dst.read_text())
    assert H['end'] == '2026-11-19' and H['prices']['dates'][-1] == '2026-11-19' and len(H['held']) == 1
