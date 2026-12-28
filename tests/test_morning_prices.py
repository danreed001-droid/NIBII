"""scripts/morning_prices.py: the price job's starts before the open."""
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'scripts'))
import live_quotes as lq  # noqa: E402
import morning_prices as mp  # noqa: E402


def at(d, h, m=0):
    return datetime(2026, 12, d, h, m, tzinfo=mp.NY)


def play(start):
    now, went = [start], []
    again = mp.run(clock=lambda: now[0], sleep=lambda s: now.__setitem__(0, now[0] + timedelta(seconds=s)),
                   go=lambda: went.append(now[0].strftime('%H:%M')))
    return went, again


def test_every_start_before_the_open():
    assert play(at(28, 4, 40)) == (['05:05', '06:05', '07:05', '08:05', '09:05', '09:25'], False)
    assert play(at(28, 8, 30)) == (['09:05', '09:25'], False)


def test_an_early_job_hands_over_to_a_new_one():
    assert play(at(28, 1, 0)) == (['05:05'], True)
    waits = []
    assert mp.run(clock=lambda: at(28, 0, 1), sleep=waits.append, go=lambda: 1 / 0) is True and waits == [1800]


def test_nothing_on_holidays_weekends_or_after_the_open():
    assert play(at(25, 3)) == play(at(27, 3)) == play(at(28, 9, 26)) == play(at(28, 17)) == ([], False)


def test_the_price_job_accepts_every_start():
    assert all(lq.in_hours(t) for t in mp.left(at(28, 3)))
    y = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), '.github/workflows/morning-prices.yml')).read()
    assert 'scanner.yml' not in y and mp.MAX_WAIT < 330 * 60
