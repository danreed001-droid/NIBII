"""Refresh docs/market_calendar.json, the page's "Coming up" calendar (mtl/market_calendar.py; information only).

    python scripts/market_calendar.py

Each source is read once. One that fails keeps what it gave last time, so the card never loses its dates over a bad night;
one that has failed for a week is logged to the issues list."""
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from mtl import health, market_calendar as mc  # noqa: E402

OUT = os.path.join(ROOT, 'docs', 'market_calendar.json')
SAVED = os.path.join(ROOT, 'data', 'release_dates.json')
FOMC = os.path.join(ROOT, 'data', 'fomc_dates.json')
UA = {'User-Agent': 'nibii-scanner/1.0'}
URLS = {
    'weekly': ('https://nfs.faireconomy.media/ff_calendar_thisweek.json', mc.parse_weekly),
    'census': ('https://www.census.gov/economic-indicators/calendar-listview.html', mc.parse_census),
    'bea': ('https://apps.bea.gov/API/signup/release_dates.json', mc.parse_bea),
    'treasury': ('https://home.treasury.gov/system/files/221/Tentative-Auction-Schedule.xml', mc.parse_auctions),
}
STALE = 7   # days a source may fail before it is logged


def load(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r:
        return r.read().decode('utf-8', 'replace')


def earnings():
    import yfinance as yf
    out = []
    for t, name in mc.BIG:
        try:
            cal = yf.Ticker(t).calendar
            ds = [d for d in ((cal or {}).get('Earnings Date') or []) if d]
            if ds:
                out.append(dict(key='earn', date=min(ds).isoformat()[:10], time='', title=f'{name} earnings', big=False,
                                why='Yahoo’s date; it can still change.', nums=[], est=False))
        except Exception as e:   # noqa: BLE001 - one name must not lose the others
            print(f'  {t} earnings date: {str(e)[:80]}', file=sys.stderr)
    if not out:
        raise ValueError('no earnings dates from Yahoo')
    return out


def refresh(today, old, saved, fomc, fetch=get, earn=earnings):
    """The new file's content; `old` is the last one."""
    src = dict((old or {}).get('sources') or {})
    for name, job in [*((n, lambda u=u, p=p: p(fetch(u))) for n, (u, p) in URLS.items()), ('earnings', earn)]:
        try:
            got = job()
            if name == 'earnings':   # a name Yahoo skipped tonight keeps its last date
                new = {e['title'] for e in got}
                got = got + [e for e in (src.get(name) or {}).get('got') or [] if e['title'] not in new]
            src[name] = dict(ok=today.isoformat(), got=got)
        except Exception as e:   # noqa: BLE001 - keep what this source gave last time
            print(f'  {name} calendar not read: {str(e)[:120]}', file=sys.stderr)
    weekly = (src.get('weekly') or {}).get('got')
    base = mc.own(today, saved, fomc)
    for n in ('census', 'bea', 'treasury', 'earnings'):
        base += (src.get(n) or {}).get('got') or []
    return dict(about='The scanner page\'s "Coming up" calendar (mtl/market_calendar.py), refreshed by GitHub at every scan and daily price job. Information only.',
                asOf=today.isoformat(), events=mc.merge(today, base, weekly), sources=src)


def problems(today, doc, saved):
    out = [f'The calendar’s saved {k} dates (data/release_dates.json) run out within {mc.MIN_AHEAD} days: add next year’s from bls.gov/schedule.'
           for k in mc.short_dates(today, saved)]
    for n in [*URLS, 'earnings']:
        ok = (doc['sources'].get(n) or {}).get('ok')
        if not ok or (today - date.fromisoformat(ok)).days >= STALE:
            out.append(f'The "Coming up" calendar’s {n} source has not been read for a week, so those dates may be missing (information only; the plan is unaffected).')
    return out


def main():
    today = datetime.now(mc.NY).date()
    old, saved = load(OUT, {}), load(SAVED, {})
    doc = refresh(today, old, saved, load(FOMC, {}).get('dates') or [])
    doc['at'] = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    with open(OUT, 'w') as f:
        json.dump(doc, f, separators=(',', ':'), ensure_ascii=False)
    print(f"calendar: {len(doc['events'])} events, sources read today: {[n for n, s in doc['sources'].items() if s['ok'] == today.isoformat()]}")
    if old:   # the first run has nothing to compare with
        entries, new = health.load(), False
        said = {e['text'] for e in health.recent(entries, today)}   # once every two weeks, not every night
        for t in problems(today, doc, saved):
            if t not in said:
                new = health.add(entries, today.isoformat(), 'calendar', t) or new
        if new:
            health.save(entries)


if __name__ == '__main__':
    main()
