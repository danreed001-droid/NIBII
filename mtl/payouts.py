"""Fund payouts missing from the price source's dividend-adjusted history (data/payouts.json).

DBMF pays most of a year's income at the end of December. On Dec 30, 2026 it paid $1.7659 and the source's adjusted
closes did not count it for days, so the page showed a 5% fall on a day the fund rose 0.4%. fix() scales the prices
before the ex-dividend day by 1 - amount / before, as the source does. It first looks at the move into the ex-dividend
day: near the move as traded, the payout is missing; near the move with the payout in, it is already counted and the
rows come back unchanged. That holds after later payouts too (they scale both days alike), so running it twice, on a
saved copy or after the source catches up never counts a payout twice. Only for dividend-adjusted series."""
import json
import os
from datetime import date

PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'payouts.json')
NEAR = 7          # calendar days: the two closes compared must be this close together


def load(path=PATH):
    """The usable entries; [] when the file is missing or damaged (the prices then stay as the source gave them)."""
    try:
        with open(path) as f:
            rows = json.load(f)['payouts']
        return [p for p in rows if p['t'] and date.fromisoformat(p['ex']) and 0 < p['amount'] < p['before'] and p['after'] > 0]
    except (OSError, ValueError, KeyError, TypeError):
        return []


def factor(p):
    return 1 - p['amount'] / p['before']


def missing(rows, p):
    """Whether the payout p still shows as a fall in rows [(date, ..., close)], oldest first."""
    i = next((k for k, r in enumerate(rows) if r[0] >= p['ex']), 0)
    if not i or not rows[i - 1][-1] or not rows[i][-1]:
        return False
    if (date.fromisoformat(rows[i][0]) - date.fromisoformat(rows[i - 1][0])).days > NEAR:
        return False
    move, traded = rows[i][-1] / rows[i - 1][-1], p['after'] / p['before']
    return abs(move - traded) < abs(move - traded / factor(p))


def fix(ticker, rows, payouts=None):
    """rows [(date, prices..., close)] with every listed payout the series misses taken out of the earlier prices."""
    for p in load() if payouts is None else payouts:
        if p['t'] == ticker and rows and missing(rows, p):
            k = factor(p)
            rows = [(r[0], *(x * k for x in r[1:])) if r[0] < p['ex'] else r for r in rows]
    return rows


def fix_all(out, payouts=None):
    """fix() on every listed ticker in {ticker: rows}, in place."""
    ps = load() if payouts is None else payouts
    for t in {p['t'] for p in ps}:
        if out.get(t):
            out[t] = fix(t, out[t], ps)
