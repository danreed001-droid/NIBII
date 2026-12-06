"""Rule 27 (mtl/weekcandle.py): the weekly-candle buy skip (a red last week and today's close under its low) and the
empty-slot haven (the strongest of TLT / GLD / DBMF / UUP that is up over 63 sessions, else cash)."""
from datetime import date, timedelta

from mtl import fractal
from mtl import weekcandle as W


def _cal(start, n):
    d, out = date.fromisoformat(start), []
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += timedelta(days=1)
    return out


def _bars(cal, rows):
    """rows: [(open, high, low, close)] per session."""
    return [(d, *r) for d, r in zip(cal, rows)]


# Mon Jan 8 2024 .. Fri Jan 19 2024: two full weeks, then Mon Jan 22 .. Fri Jan 26
CAL = _cal('2024-01-08', 15)


def test_red_week_and_close_under_its_low_is_skipped():
    wk1 = [(100, 101, 99, 100)] * 5                                        # the week before: flat
    wk2 = [(100, 101, 95, 99), (99, 99, 94, 96), (96, 97, 93, 95), (95, 96, 92, 94), (94, 95, 92, 93)]   # red, low 92
    wk3 = [(93, 93, 90, 91), (91, 92, 90, 91), (91, 93, 91, 92.5), (92.5, 94, 92, 93), (93, 94, 92, 93.5)]
    b = {'X': _bars(CAL, wk1 + wk2 + wk3)}
    wc = W.WeekCandle(b, CAL)
    r = wc.reading('X', 10)                                  # Mon Jan 22: last completed week is Jan 15-19
    assert r['week'] == '2024-01-15'
    assert r['red'] and r['low'] == 92 and r['now'] == 91 and r['skip']
    assert wc.blocked('X', 11)                               # Tue: 91 < 92
    assert not wc.blocked('X', 12)                           # Wed: 92.5 is back over the low
    assert not wc.blocked('X', 14)                           # Fri: its own week is not complete yet, still compared with Jan 15-19


def test_friday_reads_the_week_before_not_its_own():
    wk1 = [(100, 101, 99, 100)] * 5
    wk2 = [(100, 100, 90, 92)] + [(92, 93, 85, 86)] * 4                    # red, low 85, closes at 86
    b = {'X': _bars(CAL[:10], wk1 + wk2)}
    wc = W.WeekCandle(b, CAL[:10])
    # Fri Jan 19 (k=9): its own week (red, closing under the earlier lows) is not used; the week before was flat
    r = wc.reading('X', 9)
    assert r['week'] == CAL[0] and not r['red'] and not r['skip']


def test_green_week_or_close_above_the_low_is_bought():
    wk1 = [(100, 101, 99, 100)] * 5
    green = [(90, 95, 89, 91), (91, 96, 90, 92), (92, 97, 91, 93), (93, 98, 92, 94), (94, 99, 93, 95)]   # green, low 89
    b = {'G': _bars(CAL[:11], wk1 + green + [(88, 89, 87, 88)])}
    assert not W.WeekCandle(b, CAL[:11]).blocked('G', 10)   # under the low, but the week was green
    red_hold = [(100, 101, 95, 99)] * 4 + [(99, 99, 95, 97)]               # red (100 -> 97), low 95
    b = {'R': _bars(CAL[:11], wk1 + red_hold + [(97, 98, 95.5, 96)])}
    assert not W.WeekCandle(b, CAL[:11]).blocked('R', 10)   # red, but 96 is over the low of 95


def test_no_bars_or_no_close_today_is_not_skipped():
    wc = W.WeekCandle({}, CAL)
    assert wc.reading('Z', 10) is None and not wc.blocked('Z', 10)
    wk1 = [(100, 101, 99, 100)] * 5
    wk2 = [(100, 100, 90, 92)] * 5
    b = {'X': _bars(CAL[:10], wk1 + wk2)}                   # nothing on Jan 22
    assert not W.WeekCandle(b, CAL).blocked('X', 10)


def test_buy_ok_keeps_the_base_filter():
    wk1 = [(100, 101, 99, 100)] * 5
    wk2 = [(100, 100, 90, 92)] * 5
    b = {'X': _bars(CAL[:11], wk1 + wk2 + [(89, 89, 88, 88)]), 'Y': _bars(CAL[:11], [(100, 101, 99, 100)] * 11)}
    ok = W.WeekCandle(b, CAL[:11]).buy_ok(lambda t, k: t != 'Y')
    assert not ok('X', 10) and not ok('Y', 10)
    assert W.WeekCandle(b, CAL[:11]).buy_ok(None)('Y', 10)


def test_pos_pick_strongest_up_else_cash():
    cal = _cal('2024-01-01', 70)
    up = lambda r: {d: 100 * (1 + r) ** i for i, d in enumerate(cal)}
    closes = {'TLT': up(-0.001), 'GLD': up(0.001), 'DBMF': up(0.002), 'UUP': up(0.0005)}
    assert W.pos_pick(closes, cal, 69) == 'DBMF'
    assert W.pos_pick(closes, cal, 10) == 'CASH'            # not 63 sessions yet
    down = {t: up(-0.001) for t in ('TLT', 'GLD', 'DBMF', 'UUP')}
    assert W.pos_pick(down, cal, 69) == 'CASH'
    assert W.pos_pick({'GLD': up(0.001)}, cal, 69) == 'GLD'  # a missing asset is skipped


def test_slot_fill_freeze_pick_first_then_the_open_pick():
    cal = _cal('2024-01-01', 30)
    picks = [[cal[5], ['A', 'B', 'C', 'D', 'E']], [cal[10], ['A', 'B', 'C', 'D']], [cal[15], ['A', 'B', 'C']],
             [cal[20], ['A', 'B', 'C', 'D', 'E']]]
    fill = W.slot_fill(picks, {15}, cal, cal[0], lambda k: 'GLD', lambda k: 'UUP')
    assert cal[5] not in fill and cal[9] not in fill        # full list: nothing
    assert fill[cal[10]][0] == 'UUP' and fill[cal[14]][0] == 'UUP' and abs(fill[cal[10]][1] - 0.2) < 1e-9   # outside a freeze: the open pick
    assert fill[cal[15]][0] == 'GLD' and abs(fill[cal[15]][1] - 0.4) < 1e-9   # inside a freeze: the freeze's pick
    assert cal[20] not in fill
    # a freeze whose pick is cash falls back to the open pick; an open pick of cash leaves the slot in cash
    fill = W.slot_fill(picks, {15}, cal, cal[0], lambda k: 'CASH', lambda k: 'TLT')
    assert fill[cal[15]][0] == 'TLT'
    assert W.slot_fill(picks, set(), cal, cal[0], lambda k: 'GLD', lambda k: 'CASH') == {}
    # nothing before `start`
    assert cal[10] not in W.slot_fill(picks, set(), cal, cal[12], lambda k: 'GLD', lambda k: 'UUP')


def test_slot_haven_takes_the_ready_fill():
    cal = _cal('2024-01-01', 12)
    stock = [[d, 100.0] for d in cal]
    picks = [[cal[2], ['A', 'B', 'C', 'D']]]
    uup = {d: 100 * 1.01 ** i for i, d in enumerate(cal)}
    fill = W.slot_fill(picks, set(), cal, cal[0], lambda k: 'GLD', lambda k: 'UUP')
    out = fractal.slot_haven(stock, picks, set(), {'UUP': uup}, cal, cal[0], lambda k: 'GLD', cost=0.0, fill=fill)
    assert out[2][1] == 100.0 and abs(out[3][1] / out[2][1] - (1 + 0.2 * 0.01)) < 1e-9
    # without `fill` the freeze-only behaviour is unchanged: no freeze, no haven
    same = fractal.slot_haven(stock, picks, set(), {'UUP': uup}, cal, cal[0], lambda k: 'UUP', cost=0.0)
    assert [x[1] for x in same] == [x[1] for x in stock]
