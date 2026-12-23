"""Backup prices for the nightly scan, for the nights Yahoo Finance fails.

Yahoo (through the unofficial yfinance library) stays the main source. Two backups fill what it leaves out:

1. A saved copy of every series the last runs read (PRICE_CACHE: a gzipped JSON file kept between runs in GitHub's
   Actions cache, not in the repo). A ticker Yahoo returns nothing for is read from it.
2. Tiingo's end-of-day quotes for every US stock and fund, in one request (TIINGO_KEY, a repository secret). A series
   that stops before the last close gets that close appended. The quote's previous close is checked against the
   series' last close first: a split (or, for the dividend-adjusted series, a dividend) in between rescales the
   history, as Yahoo would. The 10-year yield (^TNX) and the VIX aren't on Tiingo; they come from FRED (DGS10,
   VIXCLS) when FRED already has the day and agrees with the series on its last day.

Every night the copy is updated with what the run read, backup rows included, so a Yahoo outage of several nights
still leaves an unbroken series; Yahoo's own rows replace them as soon as it works again.

A third check needs no switch: Yahoo's daily history can skip a whole trading day in the middle of a series (Dec 23,
2026: no row for Dec 22 for 527 of the page's 528 tickers, with the days around it present). session_gaps() finds
such days. fill() restores them from the saved copy before tonight's series replaces it, the page's own bars
from the last run (docs/ohlc.json) fill what the copy lacks, and scripts/momentum_scan.py rebuilds what is still
missing among the last few sessions from Yahoo's 1-minute bars.

Both backups are opt-in: without PRICE_CACHE and TIINGO_KEY set (tests, research scripts) fill() changes nothing.
used() says what came from where, for the page's data warnings.
"""
import gzip
import json
import math
import os
import sys
from datetime import datetime, timezone

from mtl.calendar_nyse import is_trading_day, previous_trading_day

TIINGO_URL = 'https://api.tiingo.com/iex/?token={key}'   # every ticker's latest quote in one response
FRED_URL = 'https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}'
FRED_ALT = {'^TNX': 'DGS10', '^VIX': 'VIXCLS'}            # Yahoo index -> the same series on FRED
SPLIT = math.log(1.2)       # a jump in the previous close beyond 20% is a split, not a data correction
QUIET = 10                  # fewer series filled than this aren't worth a line on the page
BROKEN = 0.5                # Yahoo is "down" when it missed the last close for half or more of a large request
STALE = 2                   # a series Yahoo has no close for on the STALE sessions before the last one, in a large
                            # request Yahoo otherwise answers, is most likely delisted (Kenvue, bought out Nov 2, 2026):
                            # Tiingo's quote still carries its last price, so it isn't filled and the scan's
                            # stopped-trading check (scripts/momentum_scan.stopped_members) catches it
LARGE = 20                  # tickers in a request for the two checks above
HOLE_LOOK = 60              # sessions back from a series' last row that are checked for a skipped trading day
MINUTE_LOOK = 5             # of those, how many Yahoo's 1-minute bars still cover

_cache = None               # {'raw'|'adj': {ticker: 'date,open,high,low,close,volume' lines}}
_quotes = None
_fred = {}
_used = {'cache': set(), 'tiingo': set(), 'fred': set(), 'gap': set(), 'stale': set(), 'hole': set(), 'hole_open': set()}
_hole_at = {'copy': {}, 'minutes': {}, None: {}}   # tonight's skipped sessions: how they were filled -> {day: tickers}
_asked = [0, 0]             # tickers asked for in large requests, of which Yahoo missed the last close


def reset():
    """Forget tonight's state (tests)."""
    global _cache, _quotes
    _cache, _quotes = None, None
    _fred.clear()
    for v in _hole_at.values():
        v.clear()
    for v in _used.values():
        v.clear()
    _asked[:] = [0, 0]


def last_closed(now=None):
    """The latest NYSE session that has closed by `now` (16:15 New York time, as for the paper record)."""
    from zoneinfo import ZoneInfo
    from mtl.paper import CLOSE_ET
    ny = (now or datetime.now(timezone.utc)).astimezone(ZoneInfo('America/New_York'))
    if is_trading_day(ny.date()) and ny.time() >= CLOSE_ET:
        return ny.date().isoformat()
    return previous_trading_day(ny.date()).isoformat()


def _num(x):
    return '' if x is None else f'{x:.10g}'


def to_text(rows, vol):
    return '\n'.join(f"{r[0]},{_num(r[1])},{_num(r[2])},{_num(r[3])},{_num(r[4])},{_num(vol.get(r[0]))}"
                     for r in rows)


def from_text(text):
    """(rows [(date, open, high, low, close)], {date: volume})"""
    rows, vol = [], {}
    for ln in (text or '').splitlines():
        d, o, h, l, c, v = ln.split(',')
        rows.append((d, float(o), float(h), float(l), float(c)))
        if v:
            vol[d] = int(float(v))
    return rows, vol


def _load():
    global _cache
    if _cache is None:
        _cache = {'raw': {}, 'adj': {}}
        path = os.environ.get('PRICE_CACHE')
        if path and os.path.exists(path):
            try:
                with gzip.open(path, 'rt') as f:
                    _cache = json.load(f)
            except Exception as e:   # noqa: BLE001 - a damaged copy is rebuilt from tonight's prices
                print(f"  price cache unreadable ({e}): starting a new one", file=sys.stderr)
    return _cache


def merge(old_text, rows, vol):
    """The saved series after tonight: tonight's rows, plus any older saved rows before them, rescaled to join
    (Yahoo's adjusted history moves with each dividend)."""
    new = to_text(rows, vol)
    if not old_text or not rows or old_text[:10] >= rows[0][0]:
        return new
    old, ovol = from_text(old_text)
    first = rows[0][0]
    at = {r[0]: r[4] for r in old}
    k = rows[0][4] / at[first] if at.get(first) else 1.0
    keep = [(r[0], r[1] * k, r[2] * k, r[3] * k, r[4] * k) for r in old if r[0] < first]
    return to_text(keep, ovol) + ('\n' + new if new else '')


def quotes():
    """{ticker: (date, open, high, low, close, volume, previous close)} for quotes stamped after a closed session."""
    global _quotes
    if _quotes is None:
        _quotes = {}
        key = os.environ.get('TIINGO_KEY')
        if key:
            import urllib.request
            from zoneinfo import ZoneInfo
            ny = ZoneInfo('America/New_York')
            try:
                req = urllib.request.Request(TIINGO_URL.format(key=key), headers={'Content-Type': 'application/json'})
                with urllib.request.urlopen(req, timeout=60) as r:
                    data = json.load(r)
                for q in data:
                    c, ts = q.get('tngoLast'), q.get('timestamp')
                    if not c or not ts or not q.get('ticker'):
                        continue
                    t_ = datetime.fromisoformat(ts).astimezone(ny)
                    if t_.hour < 16:   # still trading (or a pre-market stamp): not a close
                        continue
                    _quotes[q['ticker'].upper()] = (t_.date().isoformat(), q.get('open') or c, q.get('high') or c,
                                                    q.get('low') or c, c, q.get('volume'), q.get('prevClose'))
                print(f"  backup quotes: {len(_quotes)} tickers from Tiingo", file=sys.stderr)
            except Exception as e:   # noqa: BLE001
                print(f"  backup quotes failed: {e}", file=sys.stderr)
    return _quotes


def fred(sid):
    """{date: value} for a FRED series, {} when it can't be read."""
    if sid not in _fred:
        import csv
        import io
        import urllib.request
        out = {}
        try:
            with urllib.request.urlopen(FRED_URL.format(sid=sid), timeout=30) as r:
                text = r.read().decode('utf-8')
            for row in csv.DictReader(io.StringIO(text)):
                d, v = row.get('observation_date') or row.get('DATE'), row.get(sid)
                if v not in (None, '', '.'):
                    out[d] = float(v)
        except Exception as e:   # noqa: BLE001
            print(f"  FRED {sid} failed: {e}", file=sys.stderr)
        _fred[sid] = out
    return _fred[sid]


def append(t, rows, vol, adjusted, target, quote=None, fred_ser=None):
    """Rows (and volumes) carried up to `target` from a backup, or None when no backup has a newer close.
    `quote`: Tiingo's (date, open, high, low, close, volume, previous close); `fred_ser`: {date: value}."""
    last = rows[-1]
    if fred_ser is not None:
        v0 = fred_ser.get(last[0])
        if not v0 or abs(v0 / last[4] - 1) > 0.02:   # can't confirm FRED's series matches this one
            return None
        add = [(d, v, v, v, v) for d, v in sorted(fred_ser.items()) if last[0] < d <= target and is_trading_day(d)]
        return (rows + add, vol) if add else None
    if not quote or quote[0] != target or quote[0] <= last[0]:
        return None
    d, o, h, l, c, v, prev = quote
    if prev and last[0] == previous_trading_day(d).isoformat():
        r = last[4] / prev
        if abs(math.log(r)) > SPLIT or (adjusted and abs(r - 1) > 0.0005):
            rows = [(x[0], x[1] / r, x[2] / r, x[3] / r, x[4] / r) for x in rows]
            if abs(math.log(r)) > SPLIT:
                vol = {k: int(x * r) for k, x in vol.items()}
    vol = dict(vol)
    if v:
        vol[d] = int(v)
    return rows + [(d, float(o), float(h), float(l), float(c))], vol


def session_gaps(rows, look=HOLE_LOOK):
    """The NYSE sessions among the `look` before a series' last row that it has no row for, oldest first."""
    if len(rows) < 2:
        return []
    have = {r[0] for r in rows[-(look + 10):]}
    first, d, out = rows[0][0], rows[-1][0], []
    for _ in range(look):
        d = previous_trading_day(d).isoformat()
        if d <= first:
            break
        if d not in have:
            out.append(d)
    return out[::-1]


def insert_row(rows, bar):
    """`rows` with `bar` at its date (a row already there is kept)."""
    if any(r[0] == bar[0] for r in rows[-(HOLE_LOOK + 10):]):
        return rows
    i = len(rows)
    while i > 0 and rows[i - 1][0] > bar[0]:
        i -= 1
    return rows[:i] + [bar] + rows[i:]


def note_hole(t, day, how):
    """Record a skipped session for the page's data warnings. how: 'copy' (filled with the saved official prices),
    'minutes' (rebuilt from 1-minute bars, so approximate) or None (still missing)."""
    for k in _hole_at:
        _hole_at[k].get(day, set()).discard(t)
    _hole_at[how].setdefault(day, set()).add(t)
    _used['hole'] = {x for k in ('copy', 'minutes') for v in _hole_at[k].values() for x in v}
    _used['hole_open'] = {x for v in _hole_at[None].values() for x in v}


def _restore(t, rows, vol, old, ovol):
    """`rows` and `vol` with the sessions the series skips taken from `old` rows where it has them, rescaled to
    tonight's prices by a day both have (the adjusted history moves with each dividend)."""
    gaps = session_gaps(rows)
    if not gaps or not old:
        return rows, vol
    at_old, at_new = {r[0]: r for r in old}, {r[0]: r[4] for r in rows[-(HOLE_LOOK + 12):]}
    near = [x for x in sorted(at_old) if x in at_new and at_old[x][4] > 0]
    for d in gaps:
        r = at_old.get(d)
        if not r:
            continue
        ref = max((x for x in near if x < d), default=None) or min((x for x in near if x > d), default=None)   # before the hole, else after
        k = at_new[ref] / at_old[ref][4] if ref else 1.0
        if not 0.5 < k < 2:
            continue   # a split in between: leave the day out rather than guess
        rows = insert_row(rows, (d, r[1] * k, r[2] * k, r[3] * k, r[4] * k))
        if ovol.get(d) and d not in vol:
            vol[d] = ovol[d]
        note_hole(t, d, 'copy')
    return rows, vol


def restore_holes(t, rows, vol, saved_text):
    """The same from the saved copy's text for the series."""
    if not saved_text or not session_gaps(rows):
        return rows, vol
    tail = saved_text.rsplit('\n', HOLE_LOOK + 12)
    old, ovol = from_text('\n'.join(tail[1:] if len(tail) > HOLE_LOOK + 12 else tail))
    return _restore(t, rows, vol, old, ovol)


def page_bars(path=None):
    """{ticker: (rows, {date: volume})} from the page's chart data of the last run (docs/ohlc.json: the last 260
    sessions of every stock the page can chart, written at the end of each scan); {} if unreadable."""
    path = path or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'docs', 'ohlc.json')
    try:
        with open(path) as f:
            j = json.load(f)
        out = {}
        for t, bars in j['t'].items():
            rows, vol = [], {}
            for d, b in zip(j['dates'], bars):
                if isinstance(b, list) and len(b) >= 4 and all(isinstance(x, (int, float)) and x > 0 for x in b[:4]):
                    rows.append((d, float(b[0]), float(b[1]), float(b[2]), float(b[3])))
                    if len(b) > 4 and isinstance(b[4], (int, float)) and b[4] > 0:
                        vol[d] = int(b[4])
            out[t] = (rows, vol)
        return out
    except (OSError, ValueError, KeyError, TypeError):
        return {}


def fill_holes_from_page(out, tickers, volumes=None, path=None):
    """Fill the sessions fetch()'s `out` skips from the page's own bars of the last run, in place."""
    todo = [t for t in tickers if out.get(t) and session_gaps(out[t])]
    if not todo:
        return
    page = page_bars(path)
    for t in todo:
        if t not in page:
            continue
        vol = dict((volumes or {}).get(t) or {})
        rows, vol = _restore(t, out[t], vol, *page[t])
        if rows is not out[t]:
            out[t] = rows
            if volumes is not None and vol:
                volumes[t] = vol


def keep(out, tickers, adjusted=False, volumes=None, target=None):
    """Save rows added after fill() (rebuilt skipped days) to the copy too, so they outlast the sources they came from."""
    if not os.environ.get('PRICE_CACHE'):
        return
    target = target or last_closed()
    saved = _load()['adj' if adjusted else 'raw']
    for t in tickers:
        rows = [r for r in out.get(t) or [] if r[0] <= target]
        if rows:
            saved[t] = merge(saved.get(t), rows, (volumes or {}).get(t) or {})


def fill(out, tickers, adjusted=False, start='0000', volumes=None, target=None):
    """Fill what Yahoo left out of fetch()'s `out` (and `volumes`) in place, then save tonight's series to the copy."""
    if not (os.environ.get('PRICE_CACHE') or os.environ.get('TIINGO_KEY')):
        return
    target = target or last_closed()
    mode = 'adj' if adjusted else 'raw'
    saved = _load()[mode]
    behind = [t for t in tickers if not out.get(t) or out[t][-1][0] < target]
    if len(tickers) >= LARGE:
        _asked[0] += len(tickers)
        _asked[1] += len(behind)
    yahoo_ok = len(tickers) >= LARGE and len(behind) < BROKEN * len(tickers)
    stale_before = target
    for _ in range(STALE):
        stale_before = previous_trading_day(stale_before).isoformat()
    for t in behind:
        rows = out.get(t) or []
        vol = dict((volumes or {}).get(t) or {})
        if not rows and saved.get(t):
            rows, cvol = from_text(saved[t])
            rows = [r for r in rows if start <= r[0] <= target]
            vol = {**{d: x for d, x in cvol.items() if d >= start}, **vol}
            if rows:
                _used['cache'].add(t)
        if not rows:
            continue
        if yahoo_ok and t not in FRED_ALT and rows[-1][0] < stale_before:
            _used['stale'].add(t)   # most likely delisted: leave it stopped (see STALE)
            out[t] = rows
            continue
        if t in FRED_ALT:
            got = append(t, rows, vol, adjusted, target, fred_ser=fred(FRED_ALT[t]))
        else:
            got = append(t, rows, vol, adjusted, target, quote=quotes().get(t.upper()))
        if got:
            if t not in FRED_ALT and rows[-1][0] != previous_trading_day(target).isoformat():
                _used['gap'].add(t)   # the backup has only the latest close: the sessions in between stay missing
            rows, vol = got
            _used['fred' if t in FRED_ALT else 'tiingo'].add(t)
        if rows[-1][0] >= target:   # complete (the copy already had the day, or a backup added it)
            _used['cache'].discard(t)
        if got:
            print(f"  {t}: {rows[-1][0]} close from the backup", file=sys.stderr)
        out[t] = rows
        if volumes is not None and vol:
            volumes[t] = vol
    for t in tickers:
        if out.get(t) and saved.get(t):   # a trading day Yahoo's history skips tonight, that the copy still has
            vol = dict((volumes or {}).get(t) or {})
            rows, vol = restore_holes(t, out[t], vol, saved[t])
            if rows is not out[t]:
                out[t] = rows
                if volumes is not None:
                    volumes[t] = vol
        rows = [r for r in out.get(t) or [] if r[0] <= target]   # never save a session still trading
        if rows:
            saved[t] = merge(saved.get(t), rows, (volumes or {}).get(t) or {})


def save():
    """Write the copy (PRICE_CACHE) for the next run."""
    path = os.environ.get('PRICE_CACHE')
    if not path or _cache is None:
        return
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + '.tmp'
    with gzip.open(tmp, 'wt', compresslevel=6) as f:
        json.dump(_cache, f, separators=(',', ':'))
    os.replace(tmp, path)
    print(f"  price cache saved: {sum(len(v) for v in _cache.values())} series", file=sys.stderr)


def used():
    """{'cache'|'tiingo'|'fred'|'gap'|'stale': sorted tickers} filled from each backup tonight, and whether Yahoo looked down."""
    return {**{k: sorted(v) for k, v in _used.items()},
            'hole_days': sorted(d for d, v in _hole_at['minutes'].items() if len(v) >= QUIET),
            'hole_open_days': sorted(d for d, v in _hole_at[None].items() if len(v) >= QUIET),
            'yahoo_down': bool(_asked[0]) and _asked[1] >= BROKEN * _asked[0]}


def problems(u, target):
    """Plain-language lines for the page's data warnings."""
    out = []
    names = sorted(set(u.get('tiingo') or []) | set(u.get('fred') or []))
    if u.get('yahoo_down'):
        out.append("Yahoo Finance, the main price source, was missing tonight's close for most tickers: the plan ran "
                   "on the backup source instead (Tiingo's official closing prices). Nothing to do unless this "
                   "repeats for days; if it does, the download library likely needs an update.")
    if len(names) >= QUIET and not u.get('yahoo_down'):   # a few filled closes are routine: the run log has them
        out.append(f"{len(names)} price series came from the backup source tonight because Yahoo was missing "
                   f"{target}'s close (e.g. {', '.join(names[:5])}).")
    if u.get('gap'):
        g = u['gap']
        out.append(f"{len(g)} of them skip a session or more (e.g. {', '.join(g[:5])}): the backup has only the latest "
                   f"close, so moves measured across the missing days are slightly off until Yahoo is back.")
    if u.get('hole_days'):   # days filled with the saved official prices need no line
        h = u['hole']
        out.append(f"Yahoo's daily price history skipped {', '.join(u['hole_days'])} for {len(h)} series tonight "
                   f"(e.g. {', '.join(h[:5])}). The day was filled from our saved copies of earlier runs where they had "
                   "it and rebuilt from Yahoo's minute-by-minute prices for the rest (those closes can be a few cents "
                   "off the official ones). Nothing to do.")
    if u.get('hole_open_days'):
        h = u['hole_open']
        out.append(f"{len(h)} price series have no prices for {', '.join(u['hole_open_days'])} and no backup had them "
                   f"(e.g. {', '.join(h[:5])}): moves measured across that day are slightly off, and the holdings card "
                   "can't show the day's change.")
    if u.get('cache'):
        c = u['cache']
        out.append(f"{len(c)} series Yahoo returned nothing for were read from the saved copy of earlier runs, and no "
                   f"backup had {target}'s close (e.g. {', '.join(c[:5])}): they stop a day or more early.")
    return out
