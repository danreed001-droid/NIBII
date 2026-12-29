"""mtl/myrecord.py - Your record (You actual): the saved start, then each logged move; and the moves' intake."""
import importlib.util
import os

import pandas as pd

from mtl import myrecord as record

CAL = [d.date().isoformat() for d in pd.bdate_range('2026-10-12', periods=8)]
PX = {'AAA': {d: 10.0 * (1.1 ** i) for i, d in enumerate(CAL)}}
GLD = {'GLD': {d: 100.0 * (1.05 ** i) for i, d in enumerate(CAL)}}
BASE = [[d, 1.0 + 0.01 * i] for i, d in enumerate(CAL[:4])]          # the saved start, through CAL[3]'s close


def _intake():
    spec = importlib.util.spec_from_file_location('intake', os.path.join(os.path.dirname(__file__), '..', 'scripts', 'intake_calls.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_follows_the_saved_start_until_the_first_move_then_what_was_moved_into():
    mv = {CAL[3]: ('cash', 'took profits'), CAL[5]: ('GLD', ''), '2026-10-24': ('TLT', '')}   # a Saturday after CAL's end
    mc, b, c = dict(record.mine_curve(BASE, GLD, CAL, mv)), dict(BASE), 1 - record.SWITCH_COST
    assert all(abs(mc[d] - b[d]) < 1e-12 for d in CAL[:3])                     # the saved start before the first move
    assert abs(mc[CAL[3]] - b[CAL[3]] * c) < 1e-12                              # out at the move's own close
    assert abs(mc[CAL[4]] - mc[CAL[3]]) < 1e-12 and abs(mc[CAL[5]] - mc[CAL[3]] * c) < 1e-12   # flat in cash, then into gold
    g = lambda a, b_: GLD['GLD'][b_] / GLD['GLD'][a]
    assert abs(mc[CAL[6]] / mc[CAL[5]] - g(CAL[5], CAL[6])) < 1e-12              # gold after CAL[5]'s close
    assert abs(mc[CAL[7]] / mc[CAL[6]] - g(CAL[6], CAL[7]) * c) < 1e-12          # the Saturday move counts at the last close
    assert len(mc) == len(CAL)


def test_a_mix_is_bought_at_the_move_close_and_drifts():
    mv = {CAL[3]: ({'GLD': 0.5, 'AAA': 0.5}, 'half and half')}
    mc, c = dict(record.mine_curve(BASE, GLD, CAL, mv, prices=PX)), 1 - record.SWITCH_COST
    v3 = dict(BASE)[CAL[3]] * c
    assert abs(mc[CAL[3]] - v3) < 1e-12                                         # switch cost at the move's close
    want = v3 * (0.5 * GLD['GLD'][CAL[6]] / GLD['GLD'][CAL[3]] + 0.5 * PX['AAA'][CAL[6]] / PX['AAA'][CAL[3]])
    assert abs(mc[CAL[6]] - want) < 1e-9                                        # buy-and-hold from that close


def test_record_block_carries_the_line_moves_what_you_hold_and_qqq():
    doc = {'record_start': {'curve': BASE}, 'moves': {CAL[3]: {'to': 'cash', 'note': 'nervous', 'at': 'x'}, CAL[4]: {'m': 'del', 'at': 'y'}}}
    q = {d: 100.0 + i for i, d in enumerate(CAL)}
    b = record.record_block(doc, GLD, CAL, [[d, 1.0] for d in CAL], {d: 1.0 for d in CAL}, 6, qqq_px=q, start=CAL[0])
    assert b['moves'] == [[CAL[3], 'cash', 'nervous']] and b['mineHolds'] == 'CASH'
    mine = dict(b['mine'])
    assert mine[CAL[6]] == mine[CAL[4]] and len(b['mine']) == 7
    assert b['qqq'][0] == [CAL[0], 1.0] and b['qqq'][-1] == [CAL[6], round(106.0 / 100.0, 4)]
    assert 'mine' not in record.record_block({}, GLD, CAL, [[d, 1.0] for d in CAL], {d: 1.0 for d in CAL}, 6, start=CAL[0])


def test_moves_of_reads_mixes_and_tickers_of_includes_them():
    doc = {'moves': {'2026-11-23': {'to': 'mix', 'mix': {'TLT': 1, 'MRNA': 1}, 'note': '', 'at': 'x'},
                     '2026-11-24': {'to': 'mix', 'mix': {}, 'note': '', 'at': 'x'},
                     '2026-11-25': {'to': 'stocks', 'note': '', 'at': 'x'}}}                 # no longer a move target
    assert record.moves_of(doc) == {'2026-11-23': ({'TLT': 0.5, 'MRNA': 0.5}, '')}
    assert record.tickers_of(doc) == {'TLT', 'MRNA'}
    assert record.mix_label({'TLT': 0.5, 'MRNA': 0.5}) in ('50% TLT + 50% MRNA', '50% MRNA + 50% TLT')


def test_the_saved_start_in_my_calls_runs_to_the_first_move():
    import json
    doc = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'docs', 'my_calls.json')))
    st = record.start_curve(doc)
    assert 'you2' not in doc and st[0] == ['2026-10-14', 1.0] and st[-1][0] == min(record.moves_of(doc)) == '2026-11-13'


def test_intake_reads_moves_and_merges_them(tmp_path, monkeypatch):
    m = _intake()
    body = ('```json\n{"moves": {"2026-11-13": {"to": "cash", "note": "sold Friday", "at": "2026-11-17T01:00:00Z"}, '
            '"2026-11-14": {"to": "yolo"}, "2026-11-16": {"to": "plan"}, "bad": {"to": "cash"}}}\n```')
    assert m.parse_moves(body) == {'2026-11-13': {'to': 'cash', 'note': 'sold Friday', 'at': '2026-11-17T01:00:00Z'}}
    path = tmp_path / 'my_calls.json'
    path.write_text('{"app": "nibii-calls", "v": 1, "calls": {}, "record_start": {"curve": [["2026-10-14", 1.0]]}}')
    monkeypatch.setattr(m, 'PATH', str(path))
    monkeypatch.setenv('ISSUE_BODY', body)
    m.main()
    import json as _j
    doc = _j.loads(path.read_text())
    assert doc['moves'] == {'2026-11-13': {'to': 'cash', 'note': 'sold Friday', 'at': '2026-11-17T01:00:00Z'}} and doc['record_start']


def test_a_morning_sale_into_cash_counts_its_sale_prices_not_the_close():
    base = [['2026-12-24', 1.0]]
    cal = ['2026-12-28', '2026-12-29', '2026-12-30']
    px = {'AAA': {'2026-12-28': 100.0, '2026-12-29': 80.0, '2026-12-30': 70.0}, 'BBB': {'2026-12-28': 50.0, '2026-12-29': 50.0, '2026-12-30': 50.0}}
    e = {'to': 'cash', 'note': '', 'sold': {'AAA': 104.0, 'BBB': 49.0}, 'soldRef': {'AAA': 100.0, 'BBB': 50.0}}
    doc = {'moves': {'2026-12-28': {'to': 'mix', 'mix': {'AAA': 0.5, 'BBB': 0.5}}, '2026-12-29': e}}
    run = lambda p, sales: dict(record.mine_curve(base, {}, cal, record.moves_of(doc), cost=0, prices=p, sales=sales))
    c = run(px, record.sales_of(doc))
    assert abs(c['2026-12-29'] - 1.01) < 1e-9 and c['2026-12-30'] == c['2026-12-29']
    # closes adjusted later for a dividend: the same gain
    adj = {t: {d: v * 0.99 for d, v in q.items()} for t, q in px.items()}
    assert abs(run(adj, record.sales_of(doc))['2026-12-29'] - 1.01) < 1e-9
    # no sale prices yet: the day's close, as before
    del e['sold']
    assert record.sales_of(doc) == {} and abs(run(px, record.sales_of(doc))['2026-12-29'] - 0.9) < 1e-9
