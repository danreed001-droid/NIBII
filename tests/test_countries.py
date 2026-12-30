"""The Research tab's country chart: mtl/countries.py, scripts/country_moves.py and its card (information only)."""
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date, timedelta

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, 'scripts')]
import country_moves  # noqa: E402
import render_scanner as rs  # noqa: E402
from mtl import countries as cn  # noqa: E402


def _days(f, n=500, end=date(2026, 12, 29)):
    d = [end - timedelta(days=k) for k in range(n)][::-1]
    d = [x for x in d if x.weekday() < 5]
    return [(x.isoformat(), f(i)) for i, x in enumerate(d)]


def _all(skip=()):
    return {t: _days(lambda i, k=k: 100 + i * (k - 10) / 60) for k, (t, *_) in enumerate(cn.COUNTRIES) if t not in skip}


def test_list_is_clean():
    t = [c[0] for c in cn.COUNTRIES]
    assert len(t) == len(set(t)) == len({c[1] for c in cn.COUNTRIES}) and len(t) >= 45
    assert all(c[3] > 0 for c in cn.COUNTRIES) and {c[2] for c in cn.COUNTRIES} == {'Americas', 'Europe', 'Asia Pacific', 'Middle East and Africa'}


def test_moves_use_calendar_months_and_never_guess():
    s = [('2025-12-29', 80.0), ('2026-06-26', 50.0), ('2026-06-30', 90.0), ('2026-12-29', 100.0)]
    assert cn.move(s, '2026-12-29', 12) == .25 and cn.move(s, '2026-12-29', 6) == 1.0   # Jun 29 had no close: the one before
    assert cn.move(s[1:], '2026-12-29', 12) is None                                       # not enough history
    assert cn.move([('2025-10-01', 1.0), ('2026-12-29', 2.0)], '2026-12-29', 12) is None  # a hole there
    assert cn._back('2026-08-31', 6) == '2026-02-28' and cn._back('2026-03-15', 6) == '2025-09-15'


def test_build_keeps_one_date():
    s = _all()
    s['EWJ'] = s['EWJ'][:-3]                       # behind: left out
    s['EWZ'] = s['EWZ'] + [('2026-12-30', 1.0)]    # ahead: measured to the shared day
    s['EWG'] = []
    s['EWU'][-1] = (s['EWU'][-1][0], float('nan'))
    d = cn.build(s)
    t = {r['t']: r for r in d['rows']}
    assert d['asOf'] == '2026-12-29' and not {'EWJ', 'EWG', 'EWU'} & set(t) and t['EWZ']['m12'] > -.9
    assert cn.build({}) == {'asOf': None, 'rows': []}


def test_fetch_tries_twice_and_goes_on():
    seen = []

    def h(t):
        seen.append(t)
        if t == 'EWJ' and seen.count(t) == 1 or t == 'EWG':
            raise RuntimeError('429')
        return [('2026-12-29', 1.0)]
    s = cn.fetch_all(h)
    assert 'EWJ' in s and 'EWG' not in s and len(s) == len(cn.COUNTRIES) - 1


def test_a_bad_night_keeps_the_last_file(tmp_path):
    p = tmp_path / 'c.json'
    country_moves.main(str(p), _all)
    good = p.read_text()
    assert len(json.loads(good)['rows']) == len(cn.COUNTRIES)
    for bad in (lambda: {}, lambda: _all(skip=('SPY',)), lambda: dict(list(_all().items())[:10])):
        with pytest.raises(SystemExit):
            country_moves.main(str(p), bad)
        assert p.read_text() == good


def test_card(tmp_path):
    p = tmp_path / 'c.json'
    p.write_text(json.dumps(cn.build(_all())))
    h = rs.countries_html(str(p))
    assert 'id="countries"' in h and 'Prices to Dec 29, 2026' in h and '45 stock markets' in h
    if shutil.which('node'):
        js = tmp_path / 'c.js'
        js.write_text(re.findall(r'<script>(.*?)</script>', h, re.S)[0])
        subprocess.run(['node', '--check', str(js)], check=True)
    for bad in ('{oops', '{}', '{"asOf":null,"rows":[]}'):
        p.write_text(bad)
        assert rs.countries_html(str(p)) == ''
    assert rs.countries_html(str(tmp_path / 'none.json')) == ''


def test_nightly_scan_saves_it():
    wf = open(os.path.join(ROOT, '.github', 'workflows', 'scanner.yml')).read()
    assert 'python scripts/country_moves.py' in wf and 'data/country_moves.json' in wf.split('git add ')[1].split('\n')[0]
    assert wf.index('scripts/country_moves.py') < wf.index('run: python scripts/render_scanner.py')
    assert os.path.exists(os.path.join(ROOT, 'data', 'country_moves.json'))   # git add stops the whole save on a missing file
