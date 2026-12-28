#!/usr/bin/env python3
"""Live prices for the dashboard's "Your holdings now" card, with no key in the browser.

Owner's ask, Dec 13, 2026: show how what you actually hold is doing today (live), the session before, and the
pre-market and after-hours moves, without anyone having to sign up for a price service. A web page can't read
Yahoo Finance itself (Yahoo, Nasdaq and Tiingo refuse requests from other sites), so this runs on GitHub's
machines, when the dashboard asks (on opening, and every 5 minutes while it stays open, if the prices are stale) and
hourly from 5 am to 8 pm New York time on trading days and every 4 hours overnight (.github/workflows/live-quotes.yml), it reads the prices of what
you hold (the latest move in docs/my_calls.json),
what the default plan holds, SPY and the three havens, and force-pushes one file, live.json, as the only commit
on the `live` branch (no history piles up). The page reads it from raw.githubusercontent.com.

Sources (owner's ask: Tiingo first): the day's price comes from Tiingo's IEX quotes (the TIINGO_KEY secret, one request
for all tickers; after the close Tiingo's price is the official close), with Yahoo's chart as the backup. The pre-market
and after-hours price comes from Yahoo's 1-minute chart (every exchange, 4:00 am - 8:00 pm), with Tiingo's IEX last
sale as the backup (IEX trades only 8:00 - 9:30 am and 4:00 - 5:00 pm).

Display only: nothing in the plan reads it. Usage:
    python scripts/live_quotes.py            # one snapshot to ./live.json
    python scripts/live_quotes.py --push     # the workflow: one snapshot pushed to the `live` branch
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from mtl.calendar_nyse import is_trading_day, next_trading_day, previous_trading_day  # noqa: E402
from mtl.early_close import close_hour  # noqa: E402

NY = ZoneInfo('America/New_York')
TIINGO = 'https://api.tiingo.com/iex/?tickers={t}&token={key}'
CHART = 'https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=1d&interval=1m&includePrePost=true'
CHART2 = CHART.replace('query1.', 'query2.')   # Yahoo's second server, if the first refuses
NASDAQ = 'https://api.nasdaq.com/api/quote/{t}/info?assetclass={c}'   # its overnight session (8 pm - 4 am), which Yahoo and Tiingo lack
ETFS = {'SPY', 'QQQ', 'TLT', 'GLD', 'DBMF', 'BIL', 'IEF', 'SHY', 'SPMO', 'IBB'}
ALWAYS = ('SPY', 'QQQ', 'TLT', 'GLD', 'DBMF')
TICKER = re.compile(r'^[A-Z][A-Z0-9.\-]{0,9}$')


def ny_date(ts):
    return datetime.fromtimestamp(ts, NY).date().isoformat()


def entry(chart, now=None):
    """One ticker's live.json entry from Yahoo's chart response (or None):
    day: the regular session the price belongs to; reg: its latest regular price (the close once it ended);
    closed: True once that session has ended; ext: the latest pre-market or after-hours trade {k: 'pre'|'post', d, p, t}."""
    try:
        r = chart['chart']['result'][0]
        m = r['meta']
        reg, rt = m.get('regularMarketPrice'), m.get('regularMarketTime')
        if not (isinstance(reg, (int, float)) and reg > 0 and rt):
            return None
        per = m.get('currentTradingPeriod') or {}
        rs, re_ = (per.get('regular') or {}).get('start'), (per.get('regular') or {}).get('end')
        now = now or time.time()
        out = {'day': ny_date(rt), 'reg': round(float(reg), 4), 't': int(rt),
               'closed': not (rs and re_ and rs <= rt < re_ and now < re_)}
        ts, cl = r.get('timestamp') or [], ((r.get('indicators') or {}).get('quote') or [{}])[0].get('close') or []
        last = next(((t, c) for t, c in zip(reversed(ts), reversed(cl)) if isinstance(c, (int, float)) and c > 0), None)
        if last and rs and re_:
            t, c = last
            if ny_date(t) < ny_date(rs):   # overnight Yahoo's period is already the next session's while its trades are still the last one's
                k = 'post' if ny_date(t) == ny_date(rt) and t > rt else None
            else:
                k = 'pre' if t < rs else 'post' if t >= re_ else None
            if k:
                out['ext'] = {'k': k, 'd': ny_date(t), 'p': round(float(c), 4), 't': int(t)}
        return out
    except (KeyError, IndexError, TypeError, ValueError):
        return None


def tiingo_entries(data, now=None):
    """{ticker: entry} from Tiingo's IEX quotes, in entry()'s shape: day and reg from tngoLast (the official close once the
    session ended; before 9:30 am the previous close), and an extended-hours IEX trade as ext."""
    out, now = {}, now or time.time()
    for q in data or []:
        try:
            t, c, ts = str(q['ticker']).upper(), q.get('tngoLast'), q.get('timestamp')
            if not ts:
                continue
            at = datetime.fromisoformat(ts.replace('Z', '+00:00')).astimezone(NY)
            mins, d = at.hour * 60 + at.minute, at.date()
            shut = close_hour(d) * 60   # 4 pm, or 1 pm on an early-close day
            close_at = datetime(d.year, d.month, d.day, shut // 60, 0, tzinfo=NY).timestamp()
            if not is_trading_day(d):   # Tiingo stamps holidays too (Christmas 2026): the price is the last session's close
                c, last_day = q.get('tngoLast'), previous_trading_day(d)
                day, closed = last_day.isoformat(), True
                at = datetime(last_day.year, last_day.month, last_day.day, close_hour(last_day), tzinfo=NY)
            elif mins < 570:   # before the open: the last regular price is the previous close
                c, day, closed = q.get('prevClose'), previous_trading_day(d).isoformat(), True
            else:
                day, closed = d.isoformat(), mins >= shut or now >= close_at
            if not (isinstance(c, (int, float)) and c > 0):
                continue
            e = {'day': day, 'reg': round(float(c), 4), 't': int(at.timestamp()), 'closed': closed, 'src': 'tiingo'}
            ls, lp = q.get('lastSaleTimestamp'), q.get('last')
            if ls and isinstance(lp, (int, float)) and lp > 0:
                la = datetime.fromisoformat(ls.replace('Z', '+00:00')).astimezone(NY)
                lm = la.hour * 60 + la.minute
                if (lm < 570 or lm >= shut) and la.date() == d and is_trading_day(d):
                    e['ext'] = {'k': 'pre' if lm < 570 else 'post', 'd': la.date().isoformat(), 'p': round(float(lp), 4), 't': int(la.timestamp())}
            out[t] = e
        except (KeyError, TypeError, ValueError):
            continue
    return out


def fetch_tiingo(tickers):
    key = os.environ.get('TIINGO_KEY')
    if not key:
        return {}
    try:
        req = urllib.request.Request(TIINGO.format(t=','.join(t.replace('.', '-') for t in tickers), key=key),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=30) as f:
            return {t.replace('-', '.'): e for t, e in tiingo_entries(json.load(f)).items()}
    except Exception as ex:  # noqa: BLE001 - Yahoo stands in
        print(f'Tiingo: {type(ex).__name__}', file=sys.stderr)   # never the URL: it carries the key
        return {}


def merge(ti, ya, night=None):
    """Tiingo's day price, else Yahoo's; Yahoo's extended-hours price (every exchange), else Tiingo's IEX one (also when
    Yahoo's is still from an earlier session); and
    Nasdaq's overnight trade when it is the latest."""
    if not ti and not ya:
        return None
    e = dict(ti or ya)
    if ti and ya and ya['closed'] and ya['day'] == ti['day'] and close_hour(date.fromisoformat(ti['day'])) == 13:
        e = dict(ya)   # an early close: Tiingo's price for the day keeps moving with the after-hours trades until 4 pm
    e.pop('ext', None)
    x, xt = (ya or {}).get('ext'), (ti or {}).get('ext')
    if not x or (xt and xt['d'] > x['d']):   # Yahoo has none, or still shows an earlier session's
        x = xt
    if night and (not x or night['t'] > x['t']):
        x = night
    if x:
        e['ext'] = x
    return e


def night_window(now=None):
    """8 pm - 4:30 am New York time: when an overnight price can be the latest."""
    n = datetime.fromtimestamp(now or time.time(), NY)
    m = n.hour * 60 + n.minute
    return m >= 20 * 60 or m < 4 * 60 + 30


def nasdaq_night(info, now=None):
    """The overnight trade (8 pm - 4 am) from Nasdaq's quote: {k: 'night', d: the session it leads into, p, t}, or None."""
    try:
        pd = info['data']['primaryData']
        p = float(str(pd['lastSalePrice']).replace('$', '').replace(',', ''))
        when = datetime.strptime(str(pd['lastTradeTimestamp']).replace(' ET', '').strip(), '%b %d, %Y %I:%M %p').replace(tzinfo=NY)
    except (KeyError, TypeError, ValueError):
        return None
    m = when.hour * 60 + when.minute
    if not p > 0 or 4 * 60 <= m < 20 * 60 or (now or time.time()) - when.timestamp() > 9 * 3600:
        return None
    def num(k):
        try:
            return float(str(pd.get(k)).replace('$', '').replace(',', ''))
        except (TypeError, ValueError):
            return None
    bid, ask = num('bidPrice'), num('askPrice')   # overnight trading is thin: trust a price only with live quotes on both sides
    if not (bid and ask and 0 < bid <= ask and ask / bid < 1.02):
        return None
    if not bid <= p <= ask:
        p = (bid + ask) / 2   # a stray trade outside the quotes: the midpoint
    d = when.date() if m < 4 * 60 and is_trading_day(when.date()) else next_trading_day(when.date())
    return {'k': 'night', 'd': d.isoformat(), 'p': round(p, 4), 't': int(when.timestamp())}


def fetch_night(t):
    """Nasdaq's quote for one ticker (stocks or ETF), or None."""
    classes = ('etf', 'stocks') if t in ETFS else ('stocks', 'etf')
    for c in classes:
        try:
            req = urllib.request.Request(NASDAQ.format(t=t, c=c), headers={'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'})
            with urllib.request.urlopen(req, timeout=10) as f:
                j = json.load(f)
            if j.get('data'):
                return j
        except Exception as ex:  # noqa: BLE001 - no overnight price is fine
            print(f'{t}: Nasdaq {type(ex).__name__}', file=sys.stderr)
            return None
    return None


def fetch(t):
    err = None
    for url in (CHART, CHART2):
        try:
            req = urllib.request.Request(url.format(t=t.replace('.', '-')), headers={'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=15) as f:
                return json.load(f)
        except Exception as ex:  # noqa: BLE001 - try the other server
            err = ex
    raise err


def held_tickers(calls, scan):
    """What you hold (the latest move in my_calls.json) plus what the default plan holds, plus SPY and QQQ to compare and the havens."""
    out = list(ALWAYS)
    mv = (calls or {}).get('moves') or {}
    ks = sorted(k for k, v in mv.items() if isinstance(v, dict) and v.get('to') and v.get('m') != 'del')
    if ks:
        m = mv[ks[-1]]
        out += list((m.get('mix') or {}).keys()) if m.get('to') == 'mix' else [m['to']]
    auto = ((scan or {}).get('plan') or {}).get('auto') or {}
    out += (auto.get('boostx') or {}).get('holdings') or []
    w = ((auto.get('rotation') or {}).get('whip') or {})
    out += [w.get('held'), w.get('half')]
    seen = []
    for t in out:
        t = str(t or '').upper()
        if TICKER.match(t) and t not in seen:
            seen.append(t)
    return seen[:20]


def read_main(path):
    """A file from the checkout of main (each run checks main out fresh, so a newly logged move is picked up)."""
    p = os.path.join(ROOT, path)
    return open(p).read() if os.path.exists(p) else ''


def futures(doc):
    """The S&P 500 futures move since the last close, as the Daily Market Data Fetch last saved it (documents/live.json,
    about hourly; scripts/fetch_live.py since_close): {p, base, d, t}, or None."""
    try:
        e = doc['prices']['equities']['sinceClose']
        out = {'p': float(e['p']), 'base': float(e['base']), 'd': str(e['d']), 't': int(e['t'])}
        return out if out['p'] > 0 and out['base'] > 0 else None
    except (KeyError, TypeError, ValueError):
        return None


def fetch_futures():
    """The same, read now with the hourly fetch's own code (yfinance), so Update now brings the futures too; None on any
    failure (the stock prices never wait on it)."""
    try:
        import fetch_live
        return futures({'prices': {'equities': {'sinceClose': fetch_live.fetch_since_close()}}})
    except Exception as ex:  # noqa: BLE001 - the last saved price stands in
        print(f'futures: {type(ex).__name__}: {ex}', file=sys.stderr)
        return None


def newest(*futs):
    """The futures entry with the latest price time, of those there are."""
    futs = [f for f in futs if f]
    return max(futs, key=lambda f: f['t']) if futs else None


def previous():
    """The live.json the `live` branch holds now, if any (a ticker Yahoo misses this time keeps its last entry)."""
    try:
        subprocess.run(['git', 'fetch', '-q', '--depth=1', 'origin', 'live'], cwd=ROOT, capture_output=True, check=True)
        return json.loads(subprocess.run(['git', 'show', 'FETCH_HEAD:live.json'], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    except (OSError, ValueError, subprocess.CalledProcessError):
        return None


def inputs():
    try:
        calls = json.loads(read_main('docs/my_calls.json') or '{}')
    except ValueError:
        calls = {}
    m = re.search(r'<script type="application/json" id="scan-data">(.*?)</script>', read_main('docs/scanner.html'), re.S)
    try:
        scan = json.loads(m.group(1)) if m else {}
    except ValueError:
        scan = {}
    return calls, scan


def snapshot(tickers, prev=None):
    """Fresh prices over the last file's. `at` moves only when at least one price came in fresh, so the card never
    shows old prices under a new time; `fresh` counts them."""
    q = dict((prev or {}).get('q') or {})
    fresh, night_on = 0, night_window()
    ti = fetch_tiingo(tickers)
    for t in tickers:
        try:
            ya = entry(fetch(t))
        except Exception as ex:  # noqa: BLE001 - one ticker failing keeps its last entry
            print(f'{t}: Yahoo {type(ex).__name__}: {ex}', file=sys.stderr)
            ya = None
        night = nasdaq_night(fetch_night(t)) if night_on else None
        e = merge(ti.get(t), ya, night)
        if e:
            q[t] = e
            fresh += 1
    at = int(time.time()) if fresh else int((prev or {}).get('at') or 0)
    return {'at': at, 'fresh': fresh, 'q': {t: q[t] for t in tickers if t in q}}


def push(doc):
    """live.json as the only commit on the `live` branch."""
    def git(*a, inp=None):
        return subprocess.run(['git', *a], cwd=ROOT, input=inp, capture_output=True, text=True, check=True).stdout.strip()
    blob = git('hash-object', '-w', '--stdin', inp=json.dumps(doc, separators=(',', ':')))
    tree = git('mktree', inp=f'100644 blob {blob}\tlive.json\n')
    commit = git('commit-tree', tree, '-m', 'Live prices ' + datetime.now(NY).strftime('%Y-%m-%d %H:%M ET'))
    git('push', '-q', '-f', 'origin', f'{commit}:refs/heads/live')


def in_hours(now=None):
    """The scheduled run's window (New York time): hourly from 5 am to 8 pm on a trading day (pre-market, the day, after
    hours), and every 4 hours overnight (Nasdaq's 8 pm - 4 am session): once at 9 pm on an evening before a trading day
    and once at 1 am on one (owner's ask, Dec 14, 2026; opening the page fetches fresh prices any time)."""
    n = now or datetime.now(NY)
    m = n.hour * 60 + n.minute
    day = is_trading_day(n.date())
    return ((day and 4 * 60 + 55 <= m <= 20 * 60 + 15) or (day and 90 <= m < 120)   # the :37 runs overnight (not the 9:07 pm one)
            or (21 * 60 + 30 <= m < 22 * 60 and is_trading_day(n.date() + timedelta(days=1))))


def late(doc, now=None, hours=2):
    """For the watchdog: on a trading day from 7 am to 11 pm New York time, live.json should be under `hours` old
    (the hourly run starts at 5 am)."""
    n = now or datetime.now(NY)
    if not (is_trading_day(n.date()) and 7 * 60 <= n.hour * 60 + n.minute <= 23 * 60):
        return False
    return n.timestamp() - int((doc or {}).get('at') or 0) > hours * 3600


def main():
    if '--check' in sys.argv:   # exit 1 when the live prices are late (the watchdog then starts the job)
        doc = previous()
        if late(doc):
            print(f"live prices are late: last update {datetime.fromtimestamp(int((doc or {}).get('at') or 0), NY):%Y-%m-%d %H:%M} ET", file=sys.stderr)
            sys.exit(1)
        print('live prices are fresh (or it is outside 7 am - 11 pm on a trading day)', file=sys.stderr)
        return
    if '--push' in sys.argv:
        if os.environ.get('EVENT') in ('schedule', 'workflow_run') and not in_hours():
            print('scheduled run outside its hours (5 am - 8 pm on a trading day, 9 pm and 1 am overnight): nothing to do', file=sys.stderr)
            return
        prev = previous()
        doc = snapshot(held_tickers(*inputs()), prev)
        if not doc['fresh']:
            print('no source answered (Tiingo and Yahoo): the last prices stay as they are', file=sys.stderr)
            return
        try:
            saved = futures(json.loads(read_main('documents/live.json') or '{}'))
        except ValueError:
            saved = None
        fut = newest(fetch_futures(), saved, futures({'prices': {'equities': {'sinceClose': (prev or {}).get('fut')}}}))   # none new: the last one stays, with its own time
        if fut:
            doc['fut'] = fut
        push(doc)
        print(f"pushed {len(doc['q'])} tickers", file=sys.stderr)
        return
    doc = snapshot(held_tickers(*inputs()))
    with open('live.json', 'w') as f:
        json.dump(doc, f, indent=1)
    print(json.dumps(doc, indent=1))


if __name__ == '__main__':
    main()
