"""The scanner page's "Coming up" calendar: market-moving US events over the next weeks (information only, no rule reads it).

No person or AI is needed to keep it going: scripts/market_calendar.py reads these at every scan and daily price job:
  - Fair Economy's free weekly calendar export: this week's times, last figures and forecasts (it covers this week only)
  - the Census Bureau's calendar (retail sales), the BEA's release dates (GDP, PCE inflation), the Treasury's tentative
    auction schedule (10- and 30-year) and Yahoo's earnings dates (BIG)
and adds what needs no feed: Fed decisions (data/fomc_dates.json) and minutes (three weeks later), market holidays and half
days, ISM and ADP on their usual days (marked "usual day" until the weekly calendar confirms them).
The Labor Department refuses automated reading, so the jobs, CPI, PPI and JOLTS dates are saved in data/release_dates.json;
the scanner logs an issue when they run short. One-off events can be added to that file's "extra" list by hand.

Pure and network-free: text in, events out. An event: {key, date, time ('HH:MM' ET or ''), title, big, why, nums, est}."""
import json
import re
from datetime import date, datetime, timedelta
from html import unescape
from zoneinfo import ZoneInfo

from mtl import calendar_nyse
from mtl.story import _holiday_name, early_close

NY = ZoneInfo('America/New_York')
AHEAD = 100          # days ahead saved (the card shows two weeks and the biggest after that)
MIN_AHEAD = 45       # the saved jobs and CPI dates must reach this far, or an issue is logged
BIG = [('JPM', 'JPMorgan'), ('MSFT', 'Microsoft'), ('AAPL', 'Apple'), ('NVDA', 'Nvidia'), ('AMZN', 'Amazon'), ('GOOGL', 'Alphabet'), ('META', 'Meta'), ('TSLA', 'Tesla')]
RATES_UP = 'Strong or hot usually pushes rates and the dollar up, bonds (TLT) down.'
# key: (title, usual time ET, one of the biggest?, what it usually moves)
KINDS = {
    'jobs': ('Jobs report', '08:30', True, RATES_UP),
    'cpi': ('Inflation (CPI)', '08:30', True, RATES_UP),
    'fed': ('Fed rate decision', '14:00', True, 'Moves everything: stocks, bonds, gold and the dollar.'),
    'minutes': ('Fed minutes', '14:00', True, 'Hints about the next rate move: bonds and the dollar first.'),
    'pce': ('PCE inflation', '08:30', True, 'The Fed’s own inflation gauge. ' + RATES_UP),
    'ppi': ('Producer prices (PPI)', '08:30', False, RATES_UP),
    'retail': ('Retail sales', '08:30', False, RATES_UP),
    'gdp': ('GDP', '08:30', False, RATES_UP),
    'jolts': ('Job openings (JOLTS)', '10:00', False, RATES_UP),
    'ism': ('Factory survey (ISM)', '10:00', False, RATES_UP),
    'isms': ('Services survey (ISM)', '10:00', False, RATES_UP),
    'adp': ('ADP private jobs', '08:15', False, 'A rough preview of the jobs report.'),
    'claims': ('Jobless claims', '08:30', False, 'Weekly. Few claims = strong jobs.'),
    'umich': ('Consumer sentiment', '10:00', False, 'Its inflation expectations can move bonds.'),
    'a10': ('10-year Treasury auction', '13:00', False, 'Weak demand pushes TLT down.'),
    'a30': ('30-year Treasury auction', '13:00', False, 'Weak demand pushes TLT down.'),
}
# the weekly calendar's names -> (key, short label for the number; '' for the event's main one)
WEEKLY = {
    'Non-Farm Employment Change': ('jobs', 'jobs'), 'Unemployment Rate': ('jobs', 'unemployment'),
    'CPI m/m': ('cpi', 'month'), 'CPI y/y': ('cpi', 'year'), 'Core CPI m/m': ('cpi', 'core month'),
    'Core PCE Price Index m/m': ('pce', 'core month'), 'PPI m/m': ('ppi', ''), 'Retail Sales m/m': ('retail', ''),
    'Advance GDP q/q': ('gdp', ''), 'Prelim GDP q/q': ('gdp', ''), 'Final GDP q/q': ('gdp', ''), 'JOLTS Job Openings': ('jolts', ''),
    'ISM Manufacturing PMI': ('ism', ''), 'ISM Services PMI': ('isms', ''), 'ADP Non-Farm Employment Change': ('adp', ''),
    'Unemployment Claims': ('claims', ''), 'Prelim UoM Consumer Sentiment': ('umich', ''),
    'FOMC Meeting Minutes': ('minutes', ''), 'Federal Funds Rate': ('fed', ''),
}


def event(key, day, time=None, nums=None, est=False, title=None):
    t, tm, big, why = KINDS[key]
    return dict(key=key, date=day, time=tm if time is None else time, title=title or t, big=big, why=why, nums=nums or [], est=est)


def parse_weekly(text):
    """(events, first day, last day) of the weekly export: US items in WEEKLY, the numbers of one release put together."""
    rows = json.loads(text)
    out, days = {}, []
    for r in rows:
        at = datetime.fromisoformat(r['date']).astimezone(NY)
        days.append(at.date())
        k = WEEKLY.get(r.get('title')) if r.get('country') == 'USD' else None
        if not k:
            continue
        e = out.setdefault((k[0], at.date().isoformat()), event(k[0], at.date().isoformat(), at.strftime('%H:%M')))
        last, fc = str(r.get('previous') or '')[:12], str(r.get('forecast') or '')[:12]
        if last or fc:
            e['nums'].append([k[1], last, fc])
    if not days:
        raise ValueError('the weekly calendar is empty')
    sunday = min(days) - timedelta(days=(min(days).weekday() + 1) % 7)
    return list(out.values()), sunday.isoformat(), (sunday + timedelta(days=6)).isoformat()


def parse_census(text):
    """Retail sales dates from the Census Bureau's calendar page."""
    out = []
    for row in re.findall(r'<tr.*?</tr>', text, re.S):
        if 'Advance Monthly Sales for Retail' in unescape(row):
            m = re.search(r'sorttable_customkey="(\d{4})(\d\d)(\d\d)(\d\d)(\d\d)"', row)
            if m:
                y, mo, d, h, mi = m.groups()
                out.append(event('retail', f'{y}-{mo}-{d}', f'{h}:{mi}'))
    if not out:
        raise ValueError('no retail sales dates on the Census calendar')
    return out


def parse_bea(text):
    d, out = json.loads(text), []
    for name, key in (('Gross Domestic Product', 'gdp'), ('Personal Income and Outlays', 'pce')):
        for s in sorted(set((d.get(name) or {}).get('release_dates') or [])):
            at = datetime.fromisoformat(s).astimezone(NY)
            out.append(event(key, at.date().isoformat(), at.strftime('%H:%M')))
    if not out:
        raise ValueError('no GDP or PCE dates in the BEA file')
    return out


def parse_auctions(text):
    """10- and 30-year auctions (not the inflation-linked ones) from the Treasury's tentative schedule (XML)."""
    out = []
    for b in re.findall(r'<AuctionCalendarDate>(.*?)</AuctionCalendarDate>', text, re.S):
        f = dict(re.findall(r'<(\w+)>\s*([^<]*?)\s*</\1>', b))
        key = {'10-Year': 'a10', '30-Year': 'a30'}.get(f.get('SecurityTermWeekYear'))
        if key and f.get('TIPS') == 'N' and re.fullmatch(r'\d{4}-\d\d-\d\d', f.get('AuctionDate', '')):
            out.append(event(key, f['AuctionDate']))
    if not out:
        raise ValueError('no 10- or 30-year auctions in the Treasury schedule')
    return out


def nth_session(y, m, n):
    d = date(y, m, 1)
    while True:
        if calendar_nyse.is_trading_day(d):
            n -= 1
            if not n:
                return d
        d += timedelta(days=1)


def own(today, saved, fomc):
    """The events that need no feed, from `today` (date) to AHEAD days on."""
    end, out = today + timedelta(days=AHEAD), []
    for key in ('jobs', 'cpi', 'ppi', 'jolts'):
        out += [event(key, d) for d in saved.get(key) or []]
    out += [event('adp', (date.fromisoformat(d) - timedelta(days=2)).isoformat(), est=True) for d in saved.get('jobs') or []]
    for d in fomc:
        out.append(event('fed', d))
        out.append(event('minutes', (date.fromisoformat(d) + timedelta(days=21)).isoformat()))
    y, m = today.year, today.month
    for _ in range(5):   # ISM: the 1st (factories) and 3rd (services) working day; in January a day later
        late = m == 1
        out.append(event('ism', nth_session(y, m, 1 + late).isoformat(), est=True))
        out.append(event('isms', nth_session(y, m, 3 + late).isoformat(), est=True))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    d = today
    while d <= end:
        s = d.isoformat()
        if d.weekday() < 5 and s in calendar_nyse.holidays(d.year):
            out.append(dict(key='closed', date=s, time='', title=f'Market closed ({_holiday_name(s)})', big=False, why='', nums=[], est=False))
        elif early_close(s):
            out.append(dict(key='half', date=s, time='13:00', title='Half day: the market closes at 1 pm', big=False, why='', nums=[], est=False))
        d += timedelta(days=1)
    for x in saved.get('extra') or []:
        if re.fullmatch(r'\d{4}-\d\d-\d\d', str(x.get('date'))) and x.get('title'):
            out.append(dict(key='extra', date=x['date'], time=str(x.get('time') or ''), title=str(x['title'])[:120], big=bool(x.get('big')),
                            why=str(x.get('why') or '')[:200], nums=[], est=False))
    return out


def merge(today, base, weekly=None):
    """All events from `today` on, sorted. In the week the weekly export covers, its date, time and numbers replace a saved one
    of the same kind; a saved one it doesn't list stays."""
    evs, wk = {}, weekly or ([], '', '')
    seen = {e['key'] for e in wk[0]}
    for e in base:
        if not (e['key'] in seen and wk[1] <= e['date'] <= wk[2] and e['key'] != 'extra'):
            evs.setdefault((e['key'], e['date'], e['title']), e)
    # a usual-day guess in the days next to the covered week is the same release as the week's own
    for e in wk[0]:
        for k in [k for k, o in evs.items() if k[0] == e['key'] and o['est']
                  and abs((date.fromisoformat(o['date']) - date.fromisoformat(e['date'])).days) <= 7]:
            del evs[k]
        evs[(e['key'], e['date'], e['title'])] = e
    lo, hi = today.isoformat(), (today + timedelta(days=AHEAD)).isoformat()
    return sorted((e for e in evs.values() if lo <= e['date'] <= hi), key=lambda e: (e['date'], e['time'] or '00:00', not e['big'], e['title']))


def short_dates(today, saved):
    """Which saved lists end within MIN_AHEAD days ('' when none): the one thing here that needs a person once a year."""
    lim = (today + timedelta(days=MIN_AHEAD)).isoformat()
    return [k for k in ('jobs', 'cpi') if not [d for d in saved.get(k) or [] if d >= lim]]
