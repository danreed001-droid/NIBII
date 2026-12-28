#!/usr/bin/env python3
"""Start the holdings card's price job each hour before the open.

GitHub's timer skips most of the price job's hourly slots before about 9 am New York time (on Dec 28, 2026 all of them,
so the card had no pre-market prices), while something it starts in the small hours does run. So
.github/workflows/morning-prices.yml starts early, waits here, and starts live-quotes.yml at each time below. A job may
run 6 hours, so past MAX_WAIT it exits with "again" and the workflow starts a new one. Starts the price job only, never
the scanner; display only.
"""
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mtl.calendar_nyse import is_trading_day  # noqa: E402

NY = ZoneInfo('America/New_York')
TIMES = ((5, 5), (6, 5), (7, 5), (8, 5), (9, 5), (9, 25))
MAX_WAIT = 5 * 3600   # seconds one job stays up


def left(now):
    """This morning's start times still ahead (none on a day without trading)."""
    if not is_trading_day(now.date()):
        return []
    return [t for t in (now.replace(hour=h, minute=m, second=0, microsecond=0) for h, m in TIMES) if t > now]


def start():
    r = subprocess.run(['gh', 'workflow', 'run', 'live-quotes.yml', '--ref', 'main'], capture_output=True, text=True)
    print('started the price job' if r.returncode == 0 else f'could not start the price job: {r.stderr.strip()}', flush=True)
    return r.returncode == 0


def run(clock=lambda: datetime.now(NY), sleep=time.sleep, go=start):
    """Wait and start the job at each time left. True when times are left but this job has been up long enough."""
    end, went = clock() + timedelta(seconds=MAX_WAIT), False
    for t in left(clock()):
        if t > end:
            if not went:
                sleep(1800)   # just after midnight: never hand over again and again
            return True
        sleep(max(0, (t - clock()).total_seconds()))
        go()
        went = True
    return False


if __name__ == '__main__':
    again = run()
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
            f.write(f"again={'true' if again else 'false'}\n")
    print('more to do: starting a new job' if again else 'done for this morning')
