"""Refresh data/country_moves.json: what about 45 countries' stock markets did over 6 months and 1 year, in dollars
(mtl/countries.py), for the Research tab's country chart. Information only; run nightly by the scanner workflow, where a
failure keeps the last file and never blocks the page."""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from mtl import countries  # noqa: E402

OUT = os.path.join(ROOT, 'data', 'country_moves.json')


def main(out=OUT, fetch=countries.fetch_all):
    doc = countries.build(fetch())
    if len(doc['rows']) < countries.FEWEST or not any(r['t'] == 'SPY' for r in doc['rows']):
        sys.exit(f"country moves: only {len(doc['rows'])} countries tonight; keeping the last file")
    with open(out, 'w') as fh:
        json.dump(doc, fh, separators=(',', ':'))
        fh.write('\n')
    print(f"country moves: {len(doc['rows'])} countries to {doc['asOf']}")


if __name__ == '__main__':
    main()
