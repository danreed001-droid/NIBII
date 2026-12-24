"""When US stocks close: 4 pm New York time, or 1 pm on the early-close days (Christmas Eve, July 3 and the day after
Thanksgiving). For the holdings card and its live prices only (display); the plan reads daily closes."""
from datetime import date, timedelta

from mtl.calendar_nyse import is_trading_day


def close_hour(d):
    """The hour (New York time) US stocks close on trading day d: 16, or 13 on an early-close day."""
    friday_after = d.month == 11 and d.weekday() == 4 and 23 <= d.day <= 29
    return 13 if (d.month, d.day) in ((12, 24), (7, 3)) or friday_after else 16


def page_calendar(start, days=400):
    """{'off': weekdays without trading, 'early': 1 pm closes} from `start` (ISO date), for the page's clock."""
    ds = [date.fromisoformat(start) + timedelta(days=i) for i in range(days)]
    return {'off': [d.isoformat() for d in ds if d.weekday() < 5 and not is_trading_day(d)],
            'early': [d.isoformat() for d in ds if is_trading_day(d) and close_hour(d) == 13]}
