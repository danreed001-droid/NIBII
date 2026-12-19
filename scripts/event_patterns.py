"""Weekly: what usually followed each type of market event since 2000, for the events page (data/event_patterns.json).
Information only: the plan doesn't use it.

For every type: how often the S&P 500, long Treasuries, gold, oil and the dollar were higher on the day, a month and
three months later, and the average move; which sectors usually beat the S&P 500 over the next three months; and for
the four broad groups, how it split by the S&P's trend (above or below its 200-day average) at the time. A figure is
marked as having held when it sat on the same side of the all-days figure in both halves of the history (split at its
midpoint, so the check keeps working as the years add up).

It is a running calculation: each weekly rebuild uses every event so far, so new events join their type once their
three months have passed. And from AUTO_SINCE on, each new event's odds are saved the day it first appears and checked
three months later (data/event_forecasts.json), so the page can show whether the patterns keep working live.

The hand-picked list supplies the news types. The rule types (big up/down days, VIX spikes, market-phase changes,
macro signals) use every day the nightly rules would have fired since 2000, so they carry no hindsight (the macro
signals read today's copy of the Fed's data, which can carry small later revisions to inflation and jobs).

    python scripts/event_patterns.py      # fetch prices, rebuild data/event_patterns.json"""
import json
import os
import sys
from bisect import bisect_left
from datetime import datetime, timezone

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from mtl import events as ev  # noqa: E402
from mtl import event_types as et  # noqa: E402

OUT = os.path.join(ROOT, 'data', 'event_patterns.json')
START = '2000-01-03'
FORECASTS = os.path.join(ROOT, 'data', 'event_forecasts.json')
H = {'day': 0, 'month': 21, 'quarter': 63}
ASSETS = {'S&P 500': 'SPY', 'Bonds': 'VUSTX', 'Gold': 'GLD', 'Oil': 'CL=F', 'Dollar': 'DX-Y.NYB'}
SECTORS = {'Tech': 'XLK', 'Financials': 'XLF', 'Energy': 'XLE', 'Utilities': 'XLU', 'Health care': 'XLV',
           'Staples': 'XLP', 'Discretionary': 'XLY', 'Industrials': 'XLI', 'Materials': 'XLB',
           'Small caps': 'IWM', 'Nasdaq 100': 'QQQ'}
EXTRA = ('GC=F', '^VIX', 'VWEHX')   # gold futures before the gold ETF (Nov 2004); the VIX for the spike rule; junk bonds
MACRO_YF = {'banks': 'XLF', 'junk': 'VWEHX', 'dollar': 'DX-Y.NYB'}          # the macro signals' inputs
MACRO_FRED = {'oil': 'DCOILWTICO', 'curve': 'T10Y3M', 'cpi': 'CPIAUCSL', 'sahm': 'SAHMREALTIME'}
FRED_URL = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id={}'
VERSION = 2                    # 2: macro signal types; an older file is rebuilt on the next run
GOLD_ETF_FROM = '2004-11-19'
OIL_BROKEN = ('2020-04-14', '2020-05-08')   # US crude futures went negative: returns meaningless
MIN_N = 3


def fetch(start='1999-06-01'):
    """{ticker: {date: close}}, plus '_missing': the tickers that came back empty (their columns go blank; the rest
    still update, so one feed disappearing years from now doesn't stop the page)."""
    import yfinance as yf
    out, missing = {}, []
    for t in sorted(set(ASSETS.values()) | set(SECTORS.values()) | set(EXTRA)):
        try:
            df = yf.download(t, start=start, auto_adjust=True, progress=False)
            c = df['Close']
            c = c[t] if hasattr(c, 'columns') else c
            out[t] = {d.date().isoformat(): float(v) for d, v in c.dropna().items()}
        except Exception:   # noqa: BLE001 - one feed failing must not stop the others
            out[t] = {}
        if len(out[t]) < 250:
            missing.append(t)
    if len(out.get('SPY', {})) < 5000:
        raise SystemExit(f"SPY history came back short ({len(out.get('SPY', {}))} closes)")
    got, miss = fetch_fred()
    out.update(got)
    out['_missing'] = missing + miss
    return out


FRED_CACHE = os.path.join(ROOT, 'data', 'fred_cache')   # the last good copy of each series, one CSV per series
FRED_TRIES = (0, 4, 15, 30)           # seconds to wait before each try: FRED refuses some downloads now and then
FRED_FRESH_DAYS = {'daily': 10, 'monthly': 100}   # how old a saved copy's last reading may be and still stand in
FRED_YAHOO = {'T10Y3M': ('^TNX', '^IRX'), 'DCOILWTICO': ('CL=F',)}   # stand-ins when FRED and the copy both fail
FRED_USED = {}                       # {series: 'fred' | 'saved copy' | 'yahoo'}: where tonight's reading came from


def _fred_csv(sid, timeout):
    import csv
    import io
    import urllib.request
    with urllib.request.urlopen(FRED_URL.format(sid), timeout=timeout) as r:
        rows = list(csv.reader(io.StringIO(r.read().decode())))[1:]
    return {row[0]: float(row[1]) for row in rows if len(row) > 1 and row[1] not in ('', '.')}


def _cache_path(sid, folder=None):
    return os.path.join(folder or FRED_CACHE, f'{sid}.csv')


def save_fred_cache(sid, ser, folder=None):
    """Keep the last good copy of a series (one line per reading, so each night's change is a few new lines)."""
    path = _cache_path(sid, folder)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write('date,value\n' + ''.join(f'{d},{v:g}\n' for d, v in sorted(ser.items())))


def load_fred_cache(sid, folder=None):
    try:
        with open(_cache_path(sid, folder)) as f:
            rows = [ln.strip().split(',') for ln in f.readlines()[1:]]
        return {d: float(v) for d, v in rows if d and v}
    except (OSError, ValueError):
        return {}


def fresh_enough(ser, today=None):
    """True when the series' last reading is recent for how often it comes out (daily or monthly)."""
    if len(ser) < 24:
        return False
    ds = sorted(ser)[-24:]
    d0, d1 = (datetime.strptime(x, '%Y-%m-%d') for x in (ds[0], ds[-1]))
    kind = 'monthly' if (d1 - d0).days / 23 > 20 else 'daily'
    today = today or datetime.now(timezone.utc).replace(tzinfo=None)
    return (today - d1).days <= FRED_FRESH_DAYS[kind]


def yahoo_standin(sid, start='1990-01-01'):
    """The yield curve (10-year less 3-month) or crude oil from Yahoo, for when FRED and the saved copy both fail."""
    tickers = FRED_YAHOO.get(sid)
    if not tickers:
        return {}
    import yfinance as yf
    df = yf.download(list(tickers), start=start, auto_adjust=False, progress=False, threads=False)['Close']
    if hasattr(df, 'columns'):
        df = df[list(tickers)].dropna()
        ser = df[tickers[0]] - df[tickers[1]] if len(tickers) == 2 else df[tickers[0]]
    else:
        ser = df.dropna()
    return {d.strftime('%Y-%m-%d'): round(float(v), 4) for d, v in ser.items()}


def fred(sid, timeout=30, tries=FRED_TRIES, wait=None, folder=None, standin=yahoo_standin, today=None):
    """{date: value} for a FRED series (its public CSV); blanks dropped.

    FRED turns down some downloads now and then, so it tries a few times, keeps the last good copy in
    data/fred_cache/, and falls back to that copy (while its last reading is recent) and then, for the yield curve
    and oil, to Yahoo. Raises only when all of those fail."""
    import time
    wait = wait or time.sleep
    err = None
    for pause in tries:
        if pause:
            wait(pause)
        try:
            ser = _fred_csv(sid, timeout)
            if len(ser) >= 24:
                FRED_USED[sid] = 'fred'
                try:
                    save_fred_cache(sid, ser, folder)
                except OSError as e:
                    print(f"  FRED {sid}: could not save a copy: {e}", file=sys.stderr)
                return ser
            err = ValueError(f'only {len(ser)} readings')
        except Exception as e:   # noqa: BLE001 - tried again below
            err = e
        print(f"  FRED {sid} try failed: {err}", file=sys.stderr)
    saved = load_fred_cache(sid, folder)
    if fresh_enough(saved, today):
        print(f"  FRED {sid}: using the saved copy (last reading {max(saved)})", file=sys.stderr)
        FRED_USED[sid] = 'saved copy'
        return saved
    try:
        alt = standin(sid) if standin else {}
    except Exception as e:   # noqa: BLE001
        print(f"  {sid} stand-in failed: {e}", file=sys.stderr)
        alt = {}
    if len(alt) >= 24:
        print(f"  FRED {sid}: using the Yahoo stand-in", file=sys.stderr)
        FRED_USED[sid] = 'yahoo'
        return alt
    raise err or RuntimeError(f'FRED {sid} unavailable')


def fetch_fred(ids=tuple(MACRO_FRED.values()), get=fred):
    """({'FRED:id': {date: value}}, [ids that failed or came back short]): one failing leaves its signals out."""
    out, missing = {}, []
    for sid in ids:
        try:
            out[f'FRED:{sid}'] = get(sid)
        except Exception:   # noqa: BLE001 - the other series still load
            out[f'FRED:{sid}'] = {}
        if len(out[f'FRED:{sid}']) < 24:
            missing.append(sid)
    return out, missing


MACRO_MIN = dict(daily=1000, monthly=36)    # a series shorter than this (a cut-off download) is left out, not misread


def macro_inputs(px):
    """The macro signals' series (mtl/macro_events.py) from fetched prices; any that are missing or cut short come back
    empty, so a partial download can't fake a "first time in a year"."""
    enough = lambda v, k: v if len(v) >= MACRO_MIN['monthly' if k in ('cpi', 'sahm') else 'daily'] else {}
    ser = {k: enough(px.get(t, {}), k) for k, t in MACRO_YF.items()}
    ser.update({k: enough(px.get(f'FRED:{sid}', {}), k) for k, sid in MACRO_FRED.items()})
    return ser


def macro_missing(px):
    """The macro inputs that macro_inputs() leaves out."""
    ser = macro_inputs(px)
    return [t for k, t in list(MACRO_YF.items()) + list(MACRO_FRED.items()) if not ser[k]]


def align(series, cal, stale=3):
    """closes on cal: the last close on or before each session, at most `stale` sessions old."""
    out = np.full(len(cal), np.nan)
    ks = sorted(series)
    j = -1
    for i, d in enumerate(cal):
        while j + 1 < len(ks) and ks[j + 1] <= d:
            j += 1
        if j >= 0 and bisect_left(cal, ks[j]) >= i - stale:
            out[i] = series[ks[j]]
    return out


class Moves:
    def __init__(self, px):
        self.cal = sorted(px['SPY'])
        px = {t: v for t, v in px.items() if not t.startswith('_')}
        cal = self.cal
        self.K = len(cal)
        self.a = {}
        for name, t in {**ASSETS, **SECTORS}.items():
            self.a[name] = align(px.get(t, {}), cal)
        if 'GC=F' in px:   # gold: the ETF where it exists, futures before
            fut = align(px['GC=F'], cal)
            self.a['Gold'] = np.where(np.array(cal) >= GOLD_ETF_FROM, self.a['Gold'], fut)
        self.switch = np.array(cal) >= GOLD_ETF_FROM
        self.oil_bad = (np.array(cal) >= OIL_BROKEN[0]) & (np.array(cal) <= OIL_BROKEN[1])
        spy = self.a['S&P 500']
        self.above = np.full(self.K, np.nan)
        cs = np.nancumsum(spy)
        for i in range(200, self.K):
            self.above[i] = spy[i] > (cs[i] - cs[i - 200]) / 200

    def ret(self, name, k, h):
        """h=0: the event day (close before -> close); else the h sessions after the event day's close."""
        i0, i1 = (k - 1, k) if h == 0 else (k, k + h)
        if i0 < 0 or i1 >= self.K:
            return np.nan
        if name == 'Oil' and (self.oil_bad[i0] or self.oil_bad[i1]):
            return np.nan
        if name == 'Gold' and self.switch[i0] != self.switch[i1]:
            return np.nan
        a = self.a[name]
        x, y = a[i0], a[i1]
        if np.isnan(x) or np.isnan(y) or x <= 0 or y <= 0:
            return np.nan
        return y / x - 1


def declump(ks, gap=21):
    out = []
    for k in sorted(ks):
        if not out or k - out[-1] >= gap:
            out.append(k)
    return out


def summary(m, ks, name, h, base, split):
    """{n, up, avg, held} for events at sessions ks; held: on the same side of all days in both halves."""
    def part(kk):
        v = np.array([m.ret(name, k, h) for k in kk])
        return v[~np.isnan(v)]
    v = part(ks)
    if len(v) < MIN_N:
        return None
    up = float(np.mean(v > 0))
    out = dict(n=int(len(v)), up=round(up, 3), avg=round(float(np.mean(v)), 4))
    halves = [part([k for k in ks if m.cal[k] < split]), part([k for k in ks if m.cal[k] >= split])]
    b = base[name][str(h)]['up']
    out['held'] = all(len(x) >= MIN_N for x in halves) and \
        all((np.mean(x > 0) - b) * (up - b) > 0 for x in halves) and abs(up - b) >= 0.05
    return out


def compute(doc, px, now=None):
    m = Moves(px)
    cal, K = m.cal, m.K
    first = bisect_left(cal, START)
    split = cal[first + (K - first) // 2]     # the history's midpoint: the "held in both halves" check
    base = {}
    for name in ASSETS:
        base[name] = {}
        for h in H.values():
            v = np.array([m.ret(name, k, h) for k in range(max(first, 1), K)])
            v = v[~np.isnan(v)]
            base[name][str(h)] = dict(up=round(float(np.mean(v > 0)), 3), avg=round(float(np.mean(v)), 4), n=int(len(v)))

    # news types from the list; rule types from every day the nightly rules would have fired since 2000
    by_type = {}
    for e in doc['events']:
        t = e.get('type') or et.classify(e)
        if t in et.RULE_TYPES or et.group(t) in ('Hindsight', 'Other'):
            continue
        k = bisect_left(cal, e['d'])
        if 1 <= k < K:
            by_type.setdefault(t, []).append(k)
    hist = []
    spy = [px['SPY'][d] for d in cal]
    ev.auto(hist, cal, spy, px.get('^VIX', {}), [], since=START, macro=macro_inputs(px))
    for e in hist:
        t = et.classify(dict(e, what=e['what'].split(':')[0]))
        k = bisect_left(cal, e['d'])
        if t in et.RULE_TYPES and 1 <= k < K:
            by_type.setdefault(t, []).append(k)

    def block(ks):
        out = dict(n=len(ks), clusters=len(declump(ks)), first=cal[min(ks)], last=cal[max(ks)], assets={})
        for name in ASSETS:
            out['assets'][name] = {lab: summary(m, ks, name, h, base, split) for lab, h in H.items()}
        return out

    types = {}
    for t in et.TYPES:
        ks = sorted(set(by_type.get(t, [])))
        if len(ks) < MIN_N:
            continue
        b = block(ks)
        sect = []
        for s in SECTORS:
            pairs = [(m.ret(s, k, 63), m.ret('S&P 500', k, 63), k) for k in ks]
            pairs = [(x - y, k) for x, y, k in pairs if not (np.isnan(x) or np.isnan(y))]
            if len(pairs) >= 5:
                ex = np.array([p[0] for p in pairs])
                halves = [np.array([x for x, k in pairs if (cal[k] < split) == lo]) for lo in (True, False)]
                beat = float(np.mean(ex > 0))
                held = all(len(x) >= MIN_N for x in halves) and all((np.mean(x > 0) - 0.5) * (beat - 0.5) > 0 for x in halves)
                sect.append(dict(name=s, avg=round(float(ex.mean()), 4), beat=round(beat, 3), n=len(ex), held=bool(held)))
        sect.sort(key=lambda x: -x['avg'])
        b['sectors'] = sect
        b['group'] = et.group(t)
        types[t] = b

    groups = {}
    for g in et.GROUP_NAME:
        ks = sorted({k for t, kk in by_type.items() if et.group(t) == g for k in kk})
        if len(ks) < MIN_N:
            continue
        b = block(ks)
        for lab, want in (('above200', 1.0), ('below200', 0.0)):
            sub = [k for k in ks if m.above[k - 1] == want]
            b[lab] = {lab2: summary(m, sub, 'S&P 500', h, base, split) for lab2, h in (('month', 21), ('quarter', 63))}
        groups[g] = b
    return dict(about='What usually followed each type of market event since 2000 (scripts/event_patterns.py). Information only.',
                version=VERSION,
                updated=(now or datetime.now(timezone.utc)).isoformat(timespec='seconds'), start=START, split=split,
                missing=list(px.get('_missing', [])),
                baseline=base, types=types, groups=groups)


def load(path=OUT):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (FileNotFoundError, ValueError):
        return None


def stale(path=OUT, days=7):
    """A week old, or built before the current set of types (VERSION)."""
    doc = load(path)
    if not doc or doc.get('version', 1) < VERSION:
        return True
    t = datetime.fromisoformat(doc['updated'])
    return (datetime.now(timezone.utc) - t).days >= days


def save(doc, path=OUT):
    with open(path, 'w') as fh:
        json.dump(doc, fh, indent=1, ensure_ascii=False)
        fh.write('\n')


# ---- live scorecard ------------------------------------------------------------------------------------------------
def forecast_for(e, pats):
    """The odds the page shows for an event: its type's, or its group's when the type has too few complete windows."""
    t = e.get('type')
    T = pats.get('types', {}).get(t)
    g = et.group(t) if t else None
    G = pats.get('groups', {}).get(g)
    for src, basis in ((T, t), (G, g)):
        if src and src['assets']['S&P 500']['quarter']:
            q = src['assets']['S&P 500']['quarter']
            return dict(basis=basis, n=q['n'], up=q['up'], avg=q['avg'], normal=pats['baseline']['S&P 500']['63']['up'])
    return None


def load_forecasts(path=FORECASTS):
    try:
        with open(path) as fh:
            return json.load(fh)
    except (FileNotFoundError, ValueError):
        return dict(about='Each new event\'s odds as the events page showed them the day it appeared, and what the S&P 500 '
                          'did over the next 3 months (scripts/event_patterns.py). Append-only.', since=ev.AUTO_SINCE, entries=[])


def update_forecasts(doc, pats, cal, spy, today, path=FORECASTS):
    """Save the odds for each new event (from AUTO_SINCE on, once), and score the ones whose 3 months have passed."""
    log = load_forecasts(path)
    have = {(x['d'], x['what']) for x in log['entries']}
    for e in sorted(doc['events'], key=lambda e: e['d']):
        if e['d'] >= log.get('since', ev.AUTO_SINCE) and (e['d'], e['what']) not in have and et.group(e.get('type')) not in ('Hindsight', 'Other'):
            f = forecast_for(e, pats)
            if f:
                log['entries'].append(dict(d=e['d'], what=e['what'], type=e.get('type'), made=today, **f, spy_q=None))
    for x in log['entries']:
        if x.get('spy_q') is None:
            k = bisect_left(cal, x['d'])
            if 0 < k < len(cal) and k + 63 < len(cal):
                x['spy_q'] = round(spy[k + 63] / spy[k] - 1, 4)
                x['scored'] = cal[k + 63]
    with open(path, 'w') as fh:
        json.dump(log, fh, indent=1, ensure_ascii=False)
        fh.write('\n')
    return log


def record(log):
    """How the saved odds did: the more likely side vs what happened, against the any-day odds."""
    done = [x for x in (log or {}).get('entries', []) if x.get('spy_q') is not None]
    calls = [x for x in done if x['up'] != 0.5]
    hit = lambda p, x: (x['spy_q'] > 0) == (p > 0.5)
    out = dict(n=len(done), pending=len((log or {}).get('entries', [])) - len(done), calls=len(calls),
               right=sum(hit(x['up'], x) for x in calls), normal_right=sum(hit(x['normal'], x) for x in done))
    if done:
        out['brier'] = round(float(np.mean([(x['up'] - (x['spy_q'] > 0)) ** 2 for x in done])), 3)
        out['brier_normal'] = round(float(np.mean([(x['normal'] - (x['spy_q'] > 0)) ** 2 for x in done])), 3)
    return out


def main():
    doc = ev.load()
    out = compute(doc, fetch())
    save(out)
    print(f"wrote {OUT}: {len(out['types'])} types, {len(out['groups'])} groups")


if __name__ == '__main__':
    main()
