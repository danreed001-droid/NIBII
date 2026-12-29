"""The Today tab's "Coming up" calendar (mtl/market_calendar.py, scripts/market_calendar.py) and its card."""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import date

import pytest

ROOT = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import render_scanner as rs  # noqa: E402
from mtl import market_calendar as mc  # noqa: E402

_s = importlib.util.spec_from_file_location('market_calendar_job', os.path.join(ROOT, 'scripts', 'market_calendar.py'))
job = importlib.util.module_from_spec(_s)
_s.loader.exec_module(job)


def row(title, at, last='', fc='', country='USD'):
    return dict(title=title, country=country, date=at, impact='High', forecast=fc, previous=last)


WEEK = json.dumps([row('Bank Holiday', '2027-01-03T18:00:00-05:00', country='JPY'), row('ISM Manufacturing PMI', '2027-01-04T10:00:00-05:00', '55.4', '55.0'),
                   row('Non-Farm Employment Change', '2027-01-08T08:30:00-05:00', '-6K', '70K'), row('Unemployment Rate', '2027-01-08T08:30:00-05:00', '4.0%', '4.1%'),
                   row('CPI m/m', '2027-01-06T05:00:00-05:00', '1%', '1%', 'EUR')])
CENSUS = '<tr height="20"><td><a href="/retail">Advance Monthly Sales for Retail and Food Services</a></td><td sorttable_customkey="202701150830">January 15, 2027</td></tr>'
BEA = json.dumps({'Personal Income and Outlays': {'release_dates': ['2027-01-28T13:30:00+00:00']}})
TSY = ''.join(f'<AuctionCalendarDate><SecurityTermWeekYear>{t}</SecurityTermWeekYear><TIPS>{q}</TIPS><AuctionDate>{d}</AuctionDate></AuctionCalendarDate>'
              for t, q, d in (('10-Year', 'N', '2027-01-12'), ('10-Year', 'Y', '2027-01-21'), ('3-Year', 'N', '2027-01-11'), ('30-Year', 'N', '2027-01-13')))
SAVED = dict(jobs=['2027-01-08', '2027-02-05', '2027-03-05'], cpi=['2027-01-13', '2027-02-11', '2027-03-10'], extra=[dict(date='2027-01-05', title='A talk')])
FOMC = ['2026-12-09', '2027-01-27']
PAGES = {'faireconomy': WEEK, 'census': CENSUS, 'bea.gov': BEA, 'treasury': TSY}


def fetch(url, bad=()):
    k = next(k for k in PAGES if k in url)
    if k in bad:
        raise OSError('down')
    return PAGES[k]


def names(doc):
    return [(e['date'], e['key']) for e in doc['events']]


def test_every_source_lands_on_its_day_with_this_weeks_numbers():
    d = job.refresh(date(2027, 1, 4), {}, SAVED, FOMC, fetch, lambda: [])
    got = names(d)
    for x in (('2027-01-08', 'jobs'), ('2027-01-13', 'cpi'), ('2027-01-12', 'a10'), ('2027-01-13', 'a30'), ('2027-01-15', 'retail'), ('2027-01-28', 'pce'),
              ('2027-01-27', 'fed'), ('2027-02-17', 'minutes'), ('2027-01-18', 'closed'), ('2027-01-05', 'extra')):
        assert got.count(x) == 1, x
    assert got == sorted(got, key=lambda x: x[0]) and '2027-01-21' not in [a for a, _ in got]   # no inflation-linked auctions
    j = next(e for e in d['events'] if e['key'] == 'jobs')
    assert j['nums'] == [['jobs', '-6K', '70K'], ['unemployment', '4.0%', '4.1%']] and j['time'] == '08:30' and j['big']


def test_the_weekly_calendar_corrects_a_usual_day_guess():
    before = [e for e in mc.merge(date(2027, 1, 1), mc.own(date(2027, 1, 1), SAVED, FOMC)) if e['key'] == 'ism'][0]
    assert before['date'] == '2027-01-05' and before['est']
    d = job.refresh(date(2027, 1, 4), {}, SAVED, FOMC, fetch, lambda: [])
    jan = [e for e in d['events'] if e['key'] == 'ism' and e['date'] < '2027-01-20']
    assert [(e['date'], e['est']) for e in jan] == [('2027-01-04', False)]


def test_a_source_that_fails_keeps_its_last_dates_and_is_reported_after_a_week():
    a = job.refresh(date(2027, 1, 4), {}, SAVED, FOMC, fetch, lambda: [dict(mc.event('gdp', '2027-01-14'), key='earn', title='X earnings')])
    down = lambda u: fetch(u, bad=PAGES)   # noqa: E731

    def no_yahoo():
        raise ValueError('none')
    b = job.refresh(date(2027, 1, 6), a, SAVED, FOMC, down, no_yahoo)
    assert [x for x in names(a) if x[0] >= '2027-01-06'] == [x for x in names(b) if x[0] <= names(a)[-1][0]]
    assert job.problems(date(2027, 1, 6), b, SAVED) == [] and len(job.problems(date(2027, 1, 12), b, SAVED)) == 5


def test_it_says_when_the_saved_dates_run_short():
    assert mc.short_dates(date(2027, 1, 4), SAVED) == [] and mc.short_dates(date(2027, 2, 15), SAVED) == ['jobs', 'cpi']
    saved = json.load(open(os.path.join(ROOT, 'data', 'release_dates.json')))
    assert all(len(saved[k]) == 12 for k in ('jobs', 'cpi', 'ppi', 'jolts'))


def test_the_jobs_run_on_github_without_anyone():
    y = open(os.path.join(ROOT, '.github', 'workflows', 'scanner.yml')).read()
    assert y.index('run: python scripts/market_calendar.py') < y.index('run: python scripts/render_scanner.py') and 'git add docs/market_calendar.json' in y
    assert 'run: python scripts/market_calendar.py' in open(os.path.join(ROOT, '.github', 'workflows', 'daily-fetch.yml')).read()


def test_card_is_on_the_today_tab_and_left_out_without_its_file(tmp_path):
    i = rs.PAGE.index('__MKTCAL__')
    assert rs.PAGE.rfind('data-tab="today"', 0, i) == rs.PAGE.rfind('data-tab="', 0, i)
    assert rs.market_calendar_html(str(tmp_path / 'none.json')) == ''
    (tmp_path / 'bad.json').write_text('{}')
    assert rs.market_calendar_html(str(tmp_path / 'bad.json')) == ''


@pytest.mark.skipif(not shutil.which('node'), reason='needs node')
def test_card_drops_past_days_and_greys_what_passed_today(tmp_path):
    ev = [mc.event('minutes', '2027-01-07'), mc.event('jobs', '2027-01-08', nums=[['jobs', '-6K', '70K']]), mc.event('jolts', '2027-01-08'),
          mc.event('cpi', '2027-01-13'), mc.event('fed', '2027-01-27')]
    ev[1]['title'] = 'Jobs <report>'
    js = ('const box={},data={textContent:' + json.dumps(json.dumps(dict(asOf='2027-01-08', events=ev))) + '};'
          'const R=Date,T=R.parse("2027-01-08T14:00:00Z");Date=class extends R{constructor(...a){a.length?super(...a):super(T)}};Date.UTC=R.UTC;Date.now=()=>T;'
          'global.document={getElementById:i=>i=="mcal-list"?box:data};global.location={protocol:"file:"};global.setInterval=()=>0;' + rs.MKTCAL_JS + ';console.log(box.innerHTML)')
    p = tmp_path / 'c.js'
    p.write_text(js)
    h = subprocess.run(['node', str(p)], capture_output=True, text=True, check=True).stdout
    assert 'Fed minutes' not in h and 'Jobs &lt;report&gt;' in h and '-6K → <b>70K</b>' in h
    assert len(re.findall('mcal-past', h)) == 1 and '9:00' not in h and 'Fri, Jan 8<small>today' in h and 'in 5 days' in h
    assert h.index('The big ones after that') < h.index('Fed rate decision')
