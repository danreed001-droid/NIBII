"""Compare a rebuilt data/track_record.json with the published one; exit 1 when the default plan moved too much.

usage: python research/backtest/compare_track.py <published.json> <rebuilt.json>

A refresh adds a few months and redownloads every price, so a few tenths of a point of drift is normal. A move of more
than MAX_ANNUAL in the default plan's return a year, or MAX_DD in its worst drop, means the data or the engine changed:
look before publishing."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sessions  # noqa: E402

MAX_ANNUAL, MAX_DD = 0.03, 0.05
MAX_DAY = 0.002     # a day's SPY / QQQ move may differ this much from the page's own closes
DAYS = 10           # of the last sessions both have
CLOSES = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), 'docs', 'ohlc.json')


def off_days(track, ohlc):
    """[(ticker, date, the track record's move, the page's move)] of the last DAYS sessions whose moves disagree: a close
    that isn't one (a bar saved while the market was open)."""
    out = []
    for t in ('SPY', 'QQQ'):
        mine = dict((track.get('series') or {}).get(t) or [])
        real = {d: b[3] for d, b in zip(ohlc.get('dates') or [], (ohlc.get('t') or {}).get(t) or []) if b and b[3]}
        both = sorted(set(mine) & set(real))[-DAYS - 1:]
        for a, b in zip(both, both[1:]):
            m, r = mine[b] / mine[a] - 1, real[b] / real[a] - 1
            if abs(m - r) > MAX_DAY:
                out.append((t, b, m, r))
    return out


def main(old_path, new_path):
    old, new = json.load(open(old_path)), json.load(open(new_path))
    print(f"backtest through {old['end']} -> {new['end']}")
    for k, n in new['stats'].items():
        o = old['stats'].get(k, {})
        print(f"{k:9} {o.get('annual', 0) * 100:5.1f}% -> {n['annual'] * 100:5.1f}% a year, "
              f"worst drop {o.get('maxDD', 0) * 100:4.0f}% -> {n['maxDD'] * 100:4.0f}%")
    o, n = old['stats']['rotation'], new['stats']['rotation']
    bad = []
    if new['end'] < old['end']:
        bad.append('it ends earlier than the published one')
    if new['end'] > sessions.last_complete():
        bad.append(f"it runs to {new['end']}, past the last finished session {sessions.last_complete()}")
    try:
        with open(CLOSES) as fh:
            off = off_days(new, json.load(fh))
    except (OSError, ValueError):   # no closes to check against: the other checks stand
        off = []
    bad += [f"{t} moved {m * 100:+.1f}% on {d} here, {r * 100:+.1f}% in the page's closes" for t, d, m, r in off]
    if abs(n['annual'] - o['annual']) > MAX_ANNUAL:
        bad.append(f"the default's return a year moved {(n['annual'] - o['annual']) * 100:+.1f} points")
    if abs(n['maxDD'] - o['maxDD']) > MAX_DD:
        bad.append(f"the default's worst drop moved {(n['maxDD'] - o['maxDD']) * 100:+.1f} points")
    if bad:
        print('Not publishing: ' + '; '.join(bad) + '.')
        sys.exit(1)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
