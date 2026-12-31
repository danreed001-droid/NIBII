"""docs/scanner.html - the Top 5 Strongest dashboard - embeds its data as JSON."""
import importlib.util
import json
import os
import re

spec = importlib.util.spec_from_file_location(
    'render_scanner', os.path.join(os.path.dirname(__file__), '..', 'scripts', 'render_scanner.py'))
render_scanner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render_scanner)

SCAN = dict(generatedAt='2026-10-03T03:22:15+00:00', asOf='2026-10-02',
            holdings=[dict(t='EVIL', n='</script><script>alert(1)</script>', sec='X', rank=1)],
            table=[], trades=[], curves={}, years={}, stats={})


def test_data_is_embedded_and_cannot_close_the_script_block():
    page = render_scanner.render(SCAN)
    start = page.index('id="scan-data">') + len('id="scan-data">')
    blob = page[start:page.index('</script>', start)]
    assert json.loads(blob)['holdings'][0]['n'] == SCAN['holdings'][0]['n']
    assert '__DATA__' not in page


def test_page_links_to_the_ledger_and_the_backtests():
    page = render_scanner.render(SCAN)
    assert 'href="index.html"' in page and 'href="backtest.html"' in page


def test_page_has_the_plan_section_and_tolerates_old_data_without_it():
    page = render_scanner.render(SCAN)
    assert 'id="alloc"' in page and 'id="mix-seg"' in page and 'id="assets"' in page
    assert "if (!P || !SL)" in page          # scans without plan data still render


def test_holding_cards_open_a_swing_chart_panel():
    page = render_scanner.render(SCAN)
    assert 'id="swpanel"' in page and 'function drawSwing' in page
    assert "h.chart ?" in page            # cards without chart data stay plain


def test_page_has_the_human_calls_model():
    page = render_scanner.render(SCAN)
    for needle in ('id="choices"', 'id="call-save"', 'id="rec"', "nibii-calls-v1", 'id="call-import"'):
        assert needle in page
    assert "if (!P || !SL)" in page and "!HU || !HU.days.length" in page   # old data without the series still renders


def test_calls_sync_to_the_repo_and_ranges_filter_the_record():
    page = render_scanner.render(SCAN)
    assert "docs/my_calls.json" in page and "api.github.com/repos/" in page and "my_calls.json?t=" in page
    assert 'id="r-from"' in page and 'id="rr-from"' in page
    assert "m: 'del'" in page          # removals sync as tombstones, not silent deletes


def test_calls_can_swap_or_drop_stocks():
    page = render_scanner.render(SCAN)
    assert 'id="picks"' in page and 'Drop → cash' in page and 'function sigOf' in page and 'function slotsFor' in page


def test_on_deck_cards_open_their_own_swing_chart():
    page = render_scanner.render(SCAN)
    assert 'id="swpanel2"' in page and "openSwing(c.getAttribute('data-t'), 'swpanel2')" in page


def test_calls_are_submitted_as_a_github_issue():
    page = render_scanner.render(SCAN)
    assert 'id="call-submit"' in page and '/issues/new?title=' in page and 'Calls intake workflow' in page


def test_page_offers_the_bear_guard_mix():
    page = render_scanner.render(SCAN)
    assert "m === 'guard' ? 'Guard'" in page and 'bear guard' in page and 'A.guard.weights' in page


def test_cross_asset_growth_grid_from_the_main_page():
    page = render_scanner.render(SCAN)
    assert '__GROWTH__' not in page
    if os.path.exists(render_scanner.GROWTH_PATH):
        assert 'id="growthRank"' in page and 'Cross-asset growth ranking' in page
    assert '__GROWTH__' not in render_scanner.render(SCAN, growth='')


def test_weekly_grid_has_the_overlay_chart():
    page = render_scanner.render(SCAN, growth='')
    assert 'id="heat-ov"' in page and 'window.mtlOverlay' in page and "mtlOverlay(box, { title: 'Top '" in page
    assert '__OVLIB__' not in page


def test_page_has_the_3d_price_volume_chart():
    page = render_scanner.render(SCAN, growth='')
    assert 'id="pv"' in page and 'plotly.js-dist-min@2.35.2' in page and 'D.pv3d' in page


def test_3d_chart_draws_without_the_browsers_3d_graphics():
    page = render_scanner.render(SCAN, growth='')
    assert 'if (!hasGL()) { goFlat(); return; }' in page and "addEventListener('webglcontextlost'" in page


def test_rotation_explains_the_whipsaw_switch():
    page = render_scanner.render(SCAN)
    assert 'function whipNote(RT)' in page and 'Whipsaw switch' in page
    assert 'whipsaw switch' in page and 'whipTag(RT)' in page and 'Until Oct 16, 2026 only half the account moved' in page


def test_page_flags_the_choppy_market_watch():
    page = render_scanner.render(SCAN)
    assert 'function chopNote(C)' in page and 'trendNote(RT.trendWatch) + chopNote(RT.chop)' in page
    assert 'Choppy-market watch' in page and 'choppy-market watch ON: the plan moved' in page
    assert 'choppy market: the plan is whipsawing (info only)' in page


def test_page_flags_the_credit_watch():
    page = render_scanner.render(SCAN)
    assert 'function creditNote(C)' in page and 'chopNote(RT.chop) + creditNote(RT.credit)' in page
    assert 'Credit watch' in page and 'a heads-up, not a trade' in page
    assert 'credit watch: banks and junk bonds cracking (info only)' in page


def test_warning_shows_breadth_and_scores_calls_against_the_plan():
    page = render_scanner.render(SCAN)
    assert 'function breadthNote(RT)' in page and 'breadthNote(RT) + warnCallNote(RT)' in page
    assert 'always staying in the plan' in page


def test_page_has_the_five_year_winners_research_section():
    page = render_scanner.render(SCAN)
    assert 'id="winners"' in page and '__RESEARCH__' not in page
    assert page.index('id="winners"') < page.index('<footer>')


def test_wall_street_tests_explain_each_number():
    ws = dict(asOf='2026-10-13', period='Jan 2000 – Oct 2026', plan='the plan', previous='the old plan', source='audit',
              scorecard=[dict(k='sharpe', plan='0.98', prev='0.96', spy='0.41'), dict(k='nope', plan='1')],
              monteCarlo=dict(paths=20000, horizons=['5 years', '10 years'], rows=[dict(k='beatSpy', v=['96%', '99%']),
                                                                                   dict(k='beatPrev', v=['69%', '77%'])]),
              other=[dict(k='pbo', v='17%', n=580)])
    out = render_scanner.wallst_html(ws)
    assert 'Wall Street tests' in out and 'Sharpe ratio' in out and 'Above 1 is excellent' in out and 'nope' not in out
    assert 'Chance of beating SPY' in out and '96%' in out and 'Chance of beating the previous plan' in out and '20,000' in out
    assert 'a 17% chance that the best-looking version is a fluke' in out
    assert render_scanner.wallst_html(dict(scorecard=[])) == ''
    page = render_scanner.render(SCAN)
    assert '__WALLST__' not in page and 'id="wallst"' in page     # the committed data file is on the page


def test_track_record_comes_from_the_backtest_and_carries_on_with_the_scan(tmp_path):
    track = dict(source='point-in-time backtest', start='2000-01-03', end='2000-01-05',
                 series={'rotation': [['2000-01-03', 100.0], ['2000-01-04', 90.0], ['2000-01-05', 99.0]],
                         'strategy': [['2000-01-03', 100.0], ['2000-01-05', 80.0]]},
                 stats={'rotation': dict(annual=0.3, maxDD=-0.1), 'strategy': dict(annual=0.1, maxDD=-0.2)})
    path = tmp_path / 'track.json'
    path.write_text(json.dumps(track))
    scan = dict(SCAN, curves={'strategy': [['2000-01-05', 50.0], ['2000-01-06', 55.0]],
                              'rotation': [['2000-01-05', 200.0], ['2001-01-02', 220.0]],
                              'cushion': [['2000-01-05', 1.0]], 'calls': [['2000-01-05', 1.0]]},
                years={'cushion': {'2000': 0.5}}, stats={'strategy': dict(annual=0.9, maxDD=-0.05)})
    out = render_scanner.with_track_record(scan, path=str(path))
    # the backtest line, then the scan's own moves after the backtest ends (+10% from Jan 5)
    assert out['curves']['rotation'] == [['2000-01-03', 100.0], ['2000-01-04', 90.0], ['2000-01-05', 99.0], ['2001-01-02', 108.9]]
    assert out['years']['rotation'] == {'2000': -0.01, '2001': 0.1}
    assert out['curves']['strategy'][-1] == ['2000-01-06', 88.0]
    assert 'cushion' not in out['curves'] and 'calls' not in out['curves'] and 'cushion' not in out['years']
    assert out['stats']['strategy']['annual'] == 0.1 and out['track']['stats']['rotation']['maxDD'] == -0.1
    assert render_scanner.with_track_record(scan, path=str(tmp_path / 'missing.json')) is scan


def test_bottom_of_the_page_has_the_track_record_refresh_button():
    page = render_scanner.render(SCAN)
    i = page.index('id="trk-refresh"')
    assert page.index('id="trk-card"') < i < page.index('<footer>')
    assert 'actions/workflows/track-refresh.yml' in page[i:page.index('</a>', i)]
    assert os.path.exists(os.path.join(os.path.dirname(__file__), '..', '.github', 'workflows', 'track-refresh.yml'))


def test_page_installs_as_an_app_and_asks_search_engines_to_skip_it():
    page = render_scanner.render(SCAN)
    head = page[:page.index('<style>')]
    assert 'rel="manifest" href="manifest.webmanifest"' in head and "serviceWorker.register('sw.js')" in head
    assert '<meta name="robots" content="noindex">' in head
    docs = os.path.join(os.path.dirname(__file__), '..', 'docs')
    man = json.load(open(os.path.join(docs, 'manifest.webmanifest')))
    assert man['start_url'] == 'scanner.html' and man['display'] == 'standalone'
    sizes = {i['sizes'] for i in man['icons']}
    assert {'192x192', '512x512'} <= sizes
    for i in man['icons']:
        assert os.path.exists(os.path.join(docs, i['src']))
    assert os.path.exists(os.path.join(docs, 'sw.js'))


def test_rebalance_banner_explains_the_call():
    page = render_scanner.render(SCAN)
    assert 'function callWhy(pm)' in page and 'callWhy(pm)' in page and 'callWhy(pm2)' in page
    assert '.banner .why' in page
    for s in ('narrow-market cash week', 'No stock swaps', 'Closest to the edge', 'blow-off exit: its last month',
              'surge exit: it closed', 'news boost: it gapped up', 'best-ranked stock not held', 'not gold or bonds, because over 3 months', 'otherwise DBMF'):
        assert s in page


def test_banner_says_the_whipsaw_switch_holds_the_account():
    page = render_scanner.render(SCAN)
    assert 'the whole account is in ' in page and "(wHeld ? ' (the whipsaw switch)' : '') + '.</b> '" in page
    assert 'If Friday’s check were today: back to stocks' in page and 'stays on while ' in page
    assert "'sell ' + wNm(wHeld) + ', buy ' + wNm(WW.half)" in page


def test_midweek_preview_uses_the_boost_lists_own_preview():
    # midweek the boosted plans preview Friday from boostx.preview against boostx.holdings, not the base plan's D.changes
    page = render_scanner.render(SCAN)
    assert "var LP = L && !D.signalDay && Array.isArray(L.preview) ? L.preview : null;" in page
    assert "LP ? L.holdings.filter(function (t) { return LP.indexOf(t) < 0; }) : D.changes.sell" in page
    assert "BXm && Array.isArray(BXm.preview) && Array.isArray(BXm.holdings)" in page


def test_no_swaps_names_news_boost_holdings():
    # a news-boost pick kept below the top 10 is not described as "still ranks in the top 10"
    page = render_scanner.render(SCAN)
    assert "stay as news-boost picks: they" in page and "a news-boost pick is kept for 4 weeks after its gap, whatever its rank" in page
    assert "'the list keeps all five: '" in page


def test_your_holdings_card_sits_on_top_with_live_and_prior_day():
    page = render_scanner.render(SCAN)
    assert page.index('<div class="mine" id="mine" hidden></div>') < page.index('<div class="banner" id="banner"></div>')
    assert "fetch('my_calls.json?t=' + Date.now()" in page and "'https://raw.githubusercontent.com/danreed001-droid/NIBII/live/live.json'" in page
    assert "'Pre-market' : 'After hours'" in page and 'alpaca' not in page.lower()   # no price-service key in the browser
    assert "actions/workflows/live-quotes.yml/dispatches" in page and "TK = 'nibii-gh-token'" in page   # runs only when the page asks
    assert "var CMP = ['SPY', 'QQQ']" in page   # SPY and QQQ rows to compare
    assert "boxes.push(['Since you bought', tot('buy')])" in page and "cols.push(['buy', 'Since buy'])" in page   # from the move's buy prices
    assert "xk.k === 'night' ? 'Overnight'" in page and "'night' 20:00-4:00" in page   # Nasdaq's overnight session
    assert 'id="mine-up">Update now' in page and 'Your token works:' in page   # a button to test the token
    assert "send it with Submit' : 'could not reach GitHub, saved in this browser'); submitBar();" in page   # a read-only token falls back to Submit


def test_last3_closes_reads_the_last_three_sessions(tmp_path):
    p = tmp_path / 'ohlc.json'
    p.write_text('{"dates":["2026-12-09","2026-12-10","2026-12-11"],"t":{"TLT":[[1,1,1,80.0,1],[1,1,1,81.0,1],[1,1,1,82.0,1]],"X":[[1,1,1,null,1],[1,1,1,2,1],[1,1,1,3,1]]}}')
    got = render_scanner.last3_closes(str(p))
    assert got == {'d': ['2026-12-09', '2026-12-10', '2026-12-11'], 'c': {'TLT': [80.0, 81.0, 82.0]}}
    assert render_scanner.last3_closes(str(tmp_path / 'missing.json')) is None


def test_last3_closes_skips_a_day_only_a_few_tickers_have(tmp_path):
    """Dec 24, 2026: a report update while the market was open brought today's unfinished bar for DBMF alone, and every
    stock on the holdings card lost its closes (dashes)."""
    b = lambda c: [c, c, c, c, 1]   # noqa: E731
    p = tmp_path / 'ohlc.json'
    p.write_text(json.dumps({'dates': ['2026-12-21', '2026-12-22', '2026-12-23', '2026-12-24'],
                             't': {'DBMF': [b(32), b(31.98), b(32), b(31.92)], 'MRNA': [b(245), b(249), b(252), None], 'SPY': [b(737), b(729), b(734), None]}}))
    got = render_scanner.last3_closes(str(p))
    assert got['d'] == ['2026-12-21', '2026-12-22', '2026-12-23'] and got['c']['MRNA'] == [245, 249, 252] and got['c']['DBMF'] == [32, 31.98, 32]


def test_the_chart_file_leaves_out_an_unfinished_day():
    src = open(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'momentum_scan.py')).read()
    assert "pc_x = {t_: [b_ for b_ in bs_ if b_[0] <= as_of] for t_, bs_ in pc_x.items()}" in src


def test_rotation_explains_the_rebound_rule():
    page = render_scanner.render(SCAN)
    assert 'function reboundNote(RT)' in page and 'reboundNote(RT) + pricebreakNote(RT)' in page and '7. Rebound rule' in page
    assert 'In stocks because of the rebound rule' in page and "rebound: 'rebound rule: back in stocks'" in page


def test_rotation_explains_the_price_break_rule():
    page = render_scanner.render(SCAN)
    assert 'function pricebreakNote(RT)' in page and '8. Price-break rule' in page
    assert "pricebreak: 'price-break rule: SPY broke its 100-day average'" in page and "'pricebreak-end': 'price-break stay over'" in page


def test_your_record_shows_recent_weeks_and_counts_cash_as_earning_nothing():
    page = render_scanner.render(SCAN)
    assert 'var REC_WEEKS = 8;' in page and "'rr-more'" in page
    assert 'cash earns nothing (no T-bills)' in page and 'cash earns the T-bill rate' not in page


def test_wall_street_tests_show_back_to_the_peak_and_the_deflated_sharpe():
    rc = dict(cut=0.15, end='2026-10-06', count=2, years=26.7, median=5.8, medianDown=3.7, medianUp=2.5, newHighs=802, gapMedianDays=2,
              gap90Days=19, now=dict(below=-0.0133, since='2026-09-25'),
              longest=dict(plan=dict(months=24, peak='2001-05-21', back='2003-05-14'), spy=dict(months=79, peak='2000-03-24', back='2006-10-26')),
              drops=[dict(peak='2001-05-21', low='2002-06-13', back='2003-05-14', depth=-0.3358, down=12.7, up=11.0, total=23.8),
                     dict(peak='2025-03-24', low='2025-04-08', back='2025-05-09', depth=-0.2307, down=0.5, up=1.0, total=1.5)])
    ws = dict(period='Jan 2000 – Oct 2026', asOf='2026-10-16', scorecard=[dict(k='under', plan='24 months', prev='24 months', spy='79 months')],
              recovery=rc, monteCarlo=dict(paths=20000, horizons=['5 years', '10 years', '20 years'], rows=[dict(k='under', v=['11 months', '15 months', '21 months'])]),
              other=[dict(k='dsr', v='99.94%', n=1081, luck='0.64', sharpe='1.27')])
    h = render_scanner.wallst_html(ws)
    assert 'Back to the peak' in h and 'May 2001' in h and 'May 2003' in h and '−34%' in h and 'SPY waited <b>79 months</b>' in h
    assert '1.3% below its high of Sep 2026' in h
    assert 'Typical longest wait for a new high' in h and 'Deflated Sharpe ratio (1,081 versions)' in h
    assert render_scanner.recovery_html({}) == ''


def test_add_news_button_opens_the_events_form():
    from mtl.events import ADD_URL
    page = render_scanner.render(SCAN)
    assert f'<a class="bt add" href="{ADD_URL}" target="_blank"' in page and '__ADD_URL__' not in page


def test_events_search_embeds_the_events_safely(tmp_path):
    p = tmp_path / 'ev.json'
    p.write_text(json.dumps(dict(events=[
        dict(d='2026-10-16', what='</script><script>alert(1)</script> __DATA__', src='added by you', day=-0.01, month=None,
             link='javascript:alert(1)'),
        dict(d='2008-09-15', what='Lehman bankruptcy', src='curated', day=-0.048, month=-0.203, link='https://x.test/a')])))
    sec = render_scanner.events_html(str(p))
    assert '<script>alert' not in sec and '__DATA__' not in sec and 'id="ev-q"' in sec
    assert 'SHOW = 5;' in sec and "w.className = 'clamp'" in sec   # a fixed ceiling: 5 hits, two lines each
    blob = sec[sec.index('id="ev-data">') + len('id="ev-data">'):sec.index('</script>')]
    rows = json.loads(blob)
    assert rows[0][1].startswith('</script>') and rows[0][2] == 'added by you' and rows[0][6] == ''
    assert rows[1][5] == 'september sep 15 2008 lehman bankruptcy' and rows[1][6] == 'https://x.test/a'
    page = render_scanner.render(SCAN)
    assert page.index('id="events-find"') < page.index('Your plan') and '__EVENTS__' not in page


def test_wide_net_watch_lists_the_strongest_assets_and_breakouts():
    W = dict(asOf='2026-10-19', spyScore=0.05, n=40,
             rows=[dict(t='SLV', name='silver', score=0.42, beats=True, r1m=0.08, offHigh=0.0, nearHigh=True, breakout='2026-10-17'),
                   dict(t='EWZ', name='Brazil', score=0.21, beats=True, r1m=-0.02, offHigh=-0.06, nearHigh=False, breakout=None)],
             breakouts=[dict(t='SLV', name='silver', score=0.42, breakout='2026-10-17'),
                        dict(t='URA', name='uranium', score=0.03, breakout='2026-10-16')])
    html = render_scanner.widenet_html(dict(plan=dict(auto=dict(wideNet=W))))
    assert 'id="widenet"' in html and 'Wide net' in html and 'the strongest of 40 assets the plan never holds' in html
    assert 'Breakout after a base' in html and '<b>SLV</b>' in html and '+42%' in html
    assert 'Also breaking out after a base:</b> URA (uranium, +3%)' in html
    assert render_scanner.widenet_html(dict(plan=dict(auto=dict(wideNet=None)))) == ''


def test_rotation_explains_the_two_scale_buy_rules():
    page = render_scanner.render(SCAN)
    assert 'function fractalNote(RT)' in page and 'function familiesNote(RT, A)' in page and 'reboundNote(RT) + pricebreakNote(RT) + reentryNote(RT) + feddayNote(RT) + stretchwarnNote(RT) + jobwarnNote(RT)' in page and 'fadeNote(A) + fractalNote(RT) + hotcommNote(RT)' in page and '18. Heavy-volume selling' in page and '17. Unemployment step-aside' in page and '14. Stretched-and-warned exit' in page and 'function feddayNote(RT)' in page and '9. Two-scale buy rules' in page
    assert '<b>Buy freeze</b> for the next' in page and '<b>Green light</b> for the next' in page


def test_rotation_explains_the_break_reentry_rule():
    page = render_scanner.render(SCAN)
    assert 'function reentryNote(RT)' in page and '10. Break re-entry rule' in page
    assert 'In stocks because of the break re-entry rule' in page and "reentry: 'break re-entry rule: back in stocks'" in page


def _plan_hist(tmp_path, dates, spy, gold, bonds, end):
    p = tmp_path / 'plan_history.json'
    p.write_text(json.dumps(dict(end=end, held=[], prices=dict(dates=dates, SPY=spy, gold=gold, bonds=bonds))))
    return str(p)


def test_plan_chart_carries_the_backtest_lines_on_with_the_live_closes(tmp_path):
    dates = ['2026-10-12', '2026-10-13', '2026-10-14']
    path = _plan_hist(tmp_path, dates, [100.0, 101.0, 102.0], [None, 50.0, 51.0], [20.0, 20.0, 20.5], '2026-10-14')
    scan = dict(SCAN, havens=dict(dates=['2026-10-14', '2026-10-15', '2026-10-16'],
                                  SPY=[204.0, 206.04, 208.08], GLD=[102.0, 104.04, None], TLT=[41.0, 41.0, 41.82]))
    tl = [('2026-10-01', (1.0, 0.0, 0.0, 0.0, 0.0)), ('2026-10-14', (0.0, 1.0, 0.0, 0.0, 0.0))]
    vals = {'2026-10-12': 1000.0, '2026-10-13': 1010.0, '2026-10-14': 1020.123456, '2026-10-16': 1030.0}
    d = render_scanner.plan_chart_data(scan, path=path, timeline=tl, live_from='2026-10-15', plan_values=vals,
                                       top5={'2026-10-12': 500.0, '2026-10-16': 520.0})
    assert d['p'] == [1000.0, 1010.0, 1020.1, None, 1030.0]   # the plan's own value; a day without one is a gap
    assert d['k'] == [500.0, None, None, None, 520.0]          # Boost 100%, the plan's stocks alone
    assert d['d'] == dates + ['2026-10-15', '2026-10-16']
    assert d['s'][-2:] == [103.02, 104.04]        # live SPY scaled to the backtest's level on Oct 14
    assert d['g'][0] is None and d['g'][-2:] == [52.02, None]
    assert d['b'][-1] == 20.91
    assert d['h'] == [['2026-10-01', 1.0, 0.0, 0.0, 0.0, 0.0], ['2026-10-14', 0.0, 1.0, 0.0, 0.0, 0.0]]
    assert d['live'] == '2026-10-15'


def test_plan_chart_keeps_one_close_a_week_before_the_last_five_years(tmp_path):
    dates = ['2015-01-05', '2015-01-06', '2015-01-09', '2015-01-12', '2026-10-13', '2026-10-14']
    path = _plan_hist(tmp_path, dates, [1, 2, 3, 4, 5, 6], [1] * 6, [1] * 6, '2026-10-14')
    d = render_scanner.plan_chart_data(dict(SCAN), path=path, timeline=[('2015-01-05', (1.0, 0, 0, 0, 0))], plan_values={}, top5={})
    assert d['d'] == ['2015-01-09', '2015-01-12', '2026-10-13', '2026-10-14']   # Jan 5-9 2015 is one week: its last close
    assert d['s'] == [3, 4, 5, 6]


def test_plan_chart_is_left_out_without_closes(tmp_path):
    p = tmp_path / 'plan_history.json'
    p.write_text(json.dumps(dict(end='2026-10-14', held=[['2026-10-01', 1.0, 0, 0, 0, 0]])))
    assert render_scanner.plan_chart_data(SCAN, path=str(p), timeline=[], plan_values={}, top5={}) is None
    page = render_scanner.render(SCAN)
    assert '__PLANCHART__' not in page and '__PCDATA__' not in page


def test_recent_events_show_what_usually_followed_each(tmp_path):
    q = lambda up, held=False, n=12: dict(n=n, up=up, avg=0.01, held=held)
    assets = lambda up: {a: dict(quarter=q(up, held=a == 'Gold')) for a in ('S&P 500', 'Bonds', 'Gold', 'Oil', 'Dollar')}
    pats = dict(baseline={a: {'63': dict(up=0.6, avg=0.01, n=100)} for a in ('S&P 500', 'Bonds', 'Gold', 'Oil', 'Dollar')},
                types={'Fed hike / hawkish': dict(n=15, assets=assets(0.31)),
                       'Oil up 50% in a year': dict(n=11, assets=assets(0.75))},
                groups={})
    evs = [dict(d='2026-09-16', what='Fed hikes <0.25%>', src='curated', type='Fed hike / hawkish'),
           dict(d='2026-04-02', what='Oil up 50% in a year: $113 against $72 a year earlier', src='auto: signal', type='Oil up 50% in a year'),
           dict(d='2026-03-01', what='An old curated event', src='curated', type='Fed hike / hawkish'),
           dict(d='2025-06-01', what='Oil up 50% in a year: last year', src='auto: signal', type='Oil up 50% in a year'),
           dict(d='2026-10-20', what='A new kind of thing', src='curated', type='Other')]
    (tmp_path / 'ev.json').write_text(json.dumps(dict(events=evs)))
    (tmp_path / 'p.json').write_text(json.dumps(pats))
    out = render_scanner.recent_events_html('2026-10-26', path=str(tmp_path / 'ev.json'), pats_path=str(tmp_path / 'p.json'))
    assert 'id="events-recent"' in out and 'Fed hikes &lt;0.25%&gt;' in out                     # escaped
    assert 'An old curated event' not in out and 'last year' not in out                       # 3 months; signals a year
    body = out[out.index('class="evr-norm"'):]                                               # the list, under the plain box
    assert body.index('A new kind of thing') < body.index('Fed hikes') < body.index('Oil up 50%')  # newest first
    assert 'In plain words:</b> the latest news is “Fed hikes &lt;0.25%&gt;”' in out and 'less often than usual (31%' in out
    assert '<span class="evr-c neg">S&amp;P 500 ▼ <b>31%</b> <small>vs 60%</small></span>' in out                # only where 10+ points off
    assert ('<span class="evr-c pos">gold ▲ <b>75%</b> <small>vs 60%</small><span class="ok" title="held in both halves of '
            '2000-2026">✓</span></span>') in out and 'After the 15 past Fed hike / hawkish events, higher 3 months later' in out
    assert 'Too few past events of this type' in out and 'any 3 months since 2000: S&amp;P 500 60%' in out
    assert '<span class="tag">Oil up 50% in a year</span>' not in out                           # a signal names itself
    assert 'Tendencies, not forecasts' in out and 'momentum' not in out.lower()
    page = render_scanner.render(SCAN)
    assert '__RECENT__' not in page


def test_dominoes_card_shows_now_past_falls_and_past_times_like_now(tmp_path):
    D = dict(asOf='2026-10-27', spxOff=-0.0123, count=2, infl=0.037, since='1988-03-09', falls=52, normal10=0.215,
             dominoes=[dict(key='banks', label='Banks', on=False, value=-0.089, line=0.1, how='off'),
                       dict(key='transport', label='Transports', on=True, value=-0.105, line=0.1, how='off'),
                       dict(key='fed', label='Fed raising rates', on=False, value=-0.23, line=1.0, how='fed'),
                       dict(key='curve', label='Inverted yield curve', on=False, value=0.08, line=0.0, how='curve'),
                       dict(key='oil', label='Oil shock', on=True, value=0.73, line=0.5, how='oil')],
             table=[dict(dominoes='2', falls=12, to10=2, to20=0, to30=0), dict(dominoes='3', falls=7, to10=4, to20=3, to30=1)],
             split=dict(low=dict(falls=38, deep=0), high=dict(falls=14, deep=6)),
             matches=[dict(d='2021-09-15', on=['oil'], infl=0.0515, spxOff=-0.0124, then=['Oil up 50% in a year (Mar 2021)', '<b>x</b>'],
                           next=dict(fall6=-0.0692, spx6=-0.0274, spx12=-0.1293, bonds6=-0.1076, bonds12=-0.26, gold6=None, gold12=None))],
             test=dict(n=316, since='2000-01-01', rate=0.285, brier=0.237, brierNormal=0.224, auc=0.519, aucCount=0.63))
    p = tmp_path / 'dom.json'
    p.write_text(json.dumps(D))
    out = render_scanner.dominoes_html('2026-10-27', path=str(p))
    assert 'id="dominoes"' in out and '2 of 8 dominoes down' in out and 'inflation 3.7%' in out
    assert '<span class="chip on" title="line −10%">Transports −10.5%' in out and 'Oil +73% in a year' in out
    assert 'Fed rate −0.23 pt in a year' in out and 'Yield curve lowest +0.08 in the last year' in out
    assert '<tr class="now"><td>2</td>' in out and 'With 0–2 down, 0 of 38 reached −20%; with 3 or more, 6 of 14 did' in out
    assert 'Sep 2021' in out and '&lt;b&gt;x&lt;/b&gt;' in out and 'gold – / –' in out                      # escaped; gold missing
    assert '0 of 1 fell 10% or more within six months (any six months since 1988: 22%)' in out
    assert 'no better than a coin flip (52%' in out and 'scored worse than the normal rate' in out and 'alone did better (63%)' in out
    assert 'last good reading' not in out and 'momentum' not in out.lower()
    assert 'last good reading' in render_scanner.dominoes_html('2026-11-09', path=str(p))
    assert render_scanner.dominoes_html(path=str(tmp_path / 'missing.json')) == ''
    assert '__DOMINOES__' not in render_scanner.render(SCAN)


def test_scanner_page_shows_the_dominoes_card_too(tmp_path, monkeypatch):
    D = dict(asOf='2026-10-27', spxOff=-0.011, count=2, dominoes=[dict(key='oil', label='Oil shock', on=True, value=0.73, line=0.5, how='oil')],
             table=[dict(dominoes='2', falls=12, to10=2, to20=0, to30=0)], split=dict(low=dict(falls=38, deep=0), high=dict(falls=14, deep=6)),
             falls=52, since='1988-03-09', matches=[], test=None)
    p = tmp_path / 'dom.json'
    p.write_text(json.dumps(D))
    monkeypatch.setattr(render_scanner, 'DOMINOES_PATH', str(p))
    page = render_scanner.render(SCAN)
    assert page.count('id="dominoes"') == 1 and '2 of 8 dominoes down' in page
    assert page.count('.dom .chip {') == 1 and '__DOMCSS__' not in page and '__DOMINOES__' not in page   # one copy of the styles
    if 'id="events-recent"' in page:
        assert page.index('id="events-recent"') < page.index('id="dominoes"')


def test_dominoes_card_says_what_to_expect(tmp_path):
    c = lambda med: dict(med=med, p10=-0.031, p90=0.048, up=0.69, fall5=0.11, fall10=0.008, bonds=-0.0004, gold=0.005)
    E = dict(count=2, lo=-0.068, hi=0.0, otherLabel='3+', same=dict(days=1086, stretches=49, **{'1': c(0.014), '3': c(0.031), '6': c(0.062)}),
             all=dict(days=7255, stretches=15, **{'1': c(0.012), '3': c(0.03), '6': dict(c(0.057), fall10=0.16)}),
             other=dict(days=1048, stretches=38, **{'1': c(0.016), '3': c(0.038), '6': dict(c(0.058), fall10=0.25)}))
    out = render_scanner.expect_html(E)
    assert 'What to expect' in out and '2 dominoes down, S&amp;P within 7% of its high' in out and '1,086 days since 1988, in 49 separate' in out
    assert '<table class="exp">' in out and '<td>+6.2%</td>' in out and '−3.1% and +4.8%' in out
    assert '0.0% / +0.5%' in out and '−0.0%' not in out                       # a move that rounds to zero shows plain
    assert 'days like this 1% / 1% / 1%; any day this close to the high 1% / 1% / 16%; with 3 or more dominoes down 1% / 1% / 25%' in out
    assert render_scanner.expect_html(None) == '' and render_scanner.expect_html(dict(same=None)) == ''


def test_scanner_page_shows_the_crowding_gauge_too():
    G = dict(asOf='2026-10-20', window=156, crowded=0.9, rows=[dict(name='Nasdaq-100 futures', date='2026-10-20', net=0.19, pct=0.94, prev=0.91,
             lo=0, hi=0.3, flag='long', hist=[['2026-10-13', 0.91, 0.18, 1.0], ['2026-10-20', 0.94, 0.19, 1.0]])])
    page = render_scanner.render(dict(SCAN, plan=dict(auto=dict(crowding=G))))
    assert page.count('id="crowding"') == 1 and 'Crowded long' in page and '__CROWDING__' not in page
    assert '<a href="stress.html#crowding">charts →</a>' in page
    if 'id="dominoes"' in page:
        assert page.index('id="dominoes"') < page.index('id="crowding"')
    assert '__CROWDING__' not in render_scanner.render(SCAN)                     # no gauge tonight: nothing shown


def test_clock_script_has_no_clashing_function_names():
    # a second `function mix(...)` once silently replaced the clock's colour mixer and blanked its ring
    import collections
    import re
    names = re.findall(r'\bfunction\s+([A-Za-z_$][\w$]*)\s*\(', render_scanner.CLOCK_JS)
    assert [n for n, c in collections.Counter(names).items() if c > 1] == []


def test_holding_card_lookups_are_defined_before_the_plans_holdings_are_drawn():
    # Nov 27, 2026: the plan's holdings were drawn before ES_HELD / VB / GR existed; with the plan back in stocks the
    # first card threw and every section after it came up blank
    import render_scanner as _rs
    page = _rs.PAGE
    draw = page.index("box.innerHTML = PH.map(function (h) { return holdCard(h, true); })")
    for name in ('var ES_HELD = ', 'var VB = ', 'var GR = '):
        assert page.index(name) < draw, name


def test_every_top_level_step_of_the_page_script_is_guarded():
    # Nov 28, 2026: one failing step used to blank every section after it; now each runs through __g
    import render_scanner as _rs
    page = _rs.PAGE
    assert 'var __errs = window.__scannerErrors = [];' in page and "__g('error note'" in page
    assert page.count('__g("L') >= 90


def test_check_page_states_cover_the_plan_modes():
    import importlib.util as _iu, os as _os
    sp = _iu.spec_from_file_location('check_page', _os.path.join(_os.path.dirname(__file__), '..', 'scripts', 'check_page.py'))
    m = _iu.module_from_spec(sp); sp.loader.exec_module(m)
    D = {'asOf': '2026-11-27', 'holdings': [1, 2, 3], 'planHoldings': [1], 'story': {}, 'plan': {'auto': {'rotation': {'mode': 'boost', 'earnsell': {}}}}}
    st = m.states(D)
    assert {'mode CASH', 'mode TLT', 'mode DBMF', 'whipsaw switch', 'signal day', 'missing extras', 'short lists'} <= set(st)
    assert st['mode CASH']['plan']['auto']['rotation']['mode'] == 'CASH' and D['plan']['auto']['rotation']['mode'] == 'boost'
    assert 'earnsell' not in st['missing extras']['plan']['auto']['rotation'] and st['short lists']['planHoldings'] == []


def test_paper_record_and_rotation_note_name_the_whipsaw_holding():
    page = render_scanner.render(SCAN)
    assert "'all in ' + (hn[e.half] || e.half) + ' (whipsaw switch; the stock list on hold: '" in page
    assert 'out of stocks by the whipsaw switch, the whole account in <b>' in page


def test_page_has_tabs_and_every_section_sits_in_one():
    """Dec 13, 2026: Today / Plan / Market / Research / Mine. Each section belongs to the tab of the marker before it."""
    import re
    page = render_scanner.PAGE
    assert 'id="tabbar"' in page and "var TABS = ['today', 'plan', 'market', 'research', 'mine']" in page
    body = page[page.index('<div class="wrap">'):page.index('<script type="application/json" id="scan-data">')]
    marks = re.findall(r'<i class="tabmark" data-tab="(\w+)"></i>', body)
    assert marks[0] == 'today' and marks[-1] == 'all' and set(marks) == {'today', 'plan', 'market', 'research', 'mine', 'all'}
    tab_of = {}
    cur = None
    for line in body.splitlines():
        m = re.search(r'data-tab="(\w+)"></i>', line)
        if m:
            cur = m.group(1)
        for key in ('id="mine"', 'id="banner"', '__STORY__', '__DROPODDS__', 'id="plan-holdings"', '__ISSUES__', 'Your plan <span', 'Your calls <span',
                    '__WATCHRULE__', '__RESEARCH__', '__WORLD__', 'Track record <span', '<footer>'):
            if key in line:
                tab_of[key] = cur
    assert tab_of == {'id="mine"': 'today', 'id="banner"': 'today', '__STORY__': 'today', '__DROPODDS__': 'market', 'id="plan-holdings"': 'today',
                      '__ISSUES__': 'today', 'Your plan <span': 'plan', 'Your calls <span': 'mine', '__WATCHRULE__': 'research',
                      '__RESEARCH__': 'research', '__WORLD__': 'market', 'Track record <span': 'plan', '<footer>': 'all'}
    assert '.wrap > .tab-off { height: 0 !important;' in page   # folded, not display:none, so charts keep their width


def test_update_button_starts_the_scan_from_the_page():
    """Dec 14, 2026: with the GitHub token saved in this browser, Update the report now starts scanner.yml in one tap and
    reloads the page when the run is done; without one it still opens GitHub."""
    page = render_scanner.PAGE
    assert 'id="run-scanner" href="https://github.com/danreed001-droid/NIBII/actions/workflows/scanner.yml"' in page
    assert "actions/workflows/scanner.yml/'" in page and "WF + 'dispatches'" in page and 'id="run-st"' in page
    assert "localStorage.getItem('nibii-gh-token')" in page and 'if (!tk) return;   // no token: the link opens GitHub' in page


def test_record_has_a_date_range_and_lines_to_hide():
    """Dec 15, 2026: the record chart takes 1W / 1M / 3M / All or a custom From / To range (every line restarts at
    $100 on the range's first close) and buttons to hide lines; the choice is remembered in this browser."""
    page = render_scanner.PAGE
    assert 'id="y2-ctl"' in page and 'id="y2-from"' in page and 'id="y2-to"' in page and 'id="y2-lines"' in page
    for r in ('data-r="7"', 'data-r="30"', 'data-r="91"', 'data-r="all"'):
        assert r in page
    assert "VK = 'nibii-y2-view'" in page and 'function slice(pts)' in page and 'Every line is hidden' in page


def test_record_chart_has_daily_weekly_monthly_views_and_scrolls():
    """Dec 23, 2026: the record chart opens on one point a week, with Daily and Monthly next to it; a record too long
    for the screen scrolls sideways or fits on one screen, so it still reads after 20 years."""
    page = render_scanner.PAGE
    for u in ('data-u="d">Daily', 'data-u="w">Weekly', 'data-u="m">Monthly'):
        assert u in page
    assert "u: 'w', fit: 0 }" in page and '.rc-scroll { flex: 1 1 0; min-width: 0; overflow-x: auto;' in page
    assert 'Fit it all on one screen' in page and 'sc.scrollLeft = sc.scrollWidth;' in page and 'id="y2-read"' in page


def test_record_prices_reach_back_to_the_start_of_the_record():
    """A stock you once held may leave the S&P 500 later: its prices are fetched from the record's first day, not only
    the last 400 days, or its old moves would count as 0%."""
    src = open(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'momentum_scan.py')).read()
    assert 'timedelta(days=400)).isoformat(), RECORD_FROM), volumes=volumes)' in src


def test_holdings_card_says_how_old_its_extended_hours_prices_are():
    """Dec 24, 2026: at 7:55 am the card said "as of 7:55" over trades from 7:59 the evening before. The column's box now
    carries the newest trade's time, a line says when this morning has no prices yet, and a star marks a stock that
    hasn't traded this session."""
    page = render_scanner.PAGE
    assert "if (xL && xAt) xL += ', ' + xAt;" in page and "(liveNow ? 'Live as of ' : 'Checked ')" in page
    assert 'No pre-market prices for this morning yet.' in page and '* No trade yet this session' in page


def test_holdings_card_always_shows_futures_with_their_time():
    """Dec 24, 2026 (owner's ask): the S&P 500 futures line always shows, market open or not; an old price says so."""
    page = render_scanner.PAGE
    assert 'S&amp;P 500 futures: ' in page and "fold ? 'Last price we have: ' : 'As of '" in page
    assert 'S&amp;P 500 futures: no price saved yet' in page and "nothing you hold moves with the market.</p>' + fut;" in page


def test_holdings_card_in_cash_still_shows_spy_and_qqq():
    """Dec 29, 2026 (owner's ask): in cash the card keeps the SPY and QQQ rows, without the Share column, and the
    Update now button; only the account's totals go."""
    page = render_scanner.PAGE
    assert "if (!inCash || cur) {" in page and "{ SPY: 'S&amp;P 500', QQQ: 'Nasdaq 100' }[q.t]" in page
    assert "(inCash ? '' : '<th>Share</th>')" in page and 'rows.concat(cmp).some(function (r) { var o' in page
    assert "if (rows.length" not in page[page.index('var tk = tok();\n      if (updating)'):page.index('function readLive()')]


def test_record_log_shows_only_the_latest_move():
    """Dec 16, 2026: the record card shows only your latest move (the full history stays in docs/my_calls.json,
    so the card doesn't grow over the years)."""
    page = render_scanner.PAGE
    assert "'Your latest move: '" in page and 'y2-all' not in page


def test_followed_the_plan_button_and_saves_keep_the_whole_file():
    """Dec 21, 2026: one button fills Your actual moves with what the plan holds; with a token Save move writes
    docs/my_calls.json straight away. Every save from the page keeps the rest of the file (moves and plans included)."""
    page = render_scanner.PAGE
    assert 'id="y2-mv-plan"' in page and 'I followed the plan' in page and 'var planNow = function' in page
    assert "doc.moves = doc.moves || {}; doc.moves[d] = e;" in page
    assert "Object.assign({}, g.doc || {}, { app: 'nibii-calls', v: 1, calls: calls })" in page


def test_the_stock_list_line_is_gone_and_the_record_reads_its_own_block():
    """Dec 22, 2026: the stock list on the plan's timing is gone (page, code and saved lists): no list input or
    line; the record card reads the scan's record block (mtl/myrecord.py) and shows You (actual) against the default
    plan, SPY and QQQ."""
    page = render_scanner.PAGE
    assert 'You-2' not in page and 'you2' not in page and 'id="y2-in"' not in page
    assert "var Y = D.plan && D.plan.record;" in page and 'id="myrecord"' in page
    assert "var SER = [['You (actual)', C, 'var(--s-boost)']]" in page and '<p class="chart-title">Your record</p>' in page
    assert '<option value="plan">' not in page and 'id="y2-mv-plan"' in page


def test_cross_watch_styles_stay_in_their_own_section():
    """The crowding table is also class "cw": unscoped, these styles squeezed it into a narrow strip on phones."""
    css = re.sub(r'/\*.*?\*/|</?style>|@media[^{]*\{', '', render_scanner.CROSSWATCH_CSS, flags=re.S)
    for sel in re.findall(r'([^{}]+)\{', css):
        assert all(s.strip().startswith('#crosswatch ') for s in sel.split(',')), sel


def test_no_weekday_is_typed_next_to_a_date():
    # "Signal Fri Dec 31" on a week ending on Thursday (Dec 28, 2026): the weekday must come from the date itself
    with open(render_scanner.__file__) as f:
        src = f.read()
    assert not re.findall(r"\b(?:Mon|Tue|Wed|Thu|Fri|Monday|Friday) ' \+ fmtDate\(", src)


def test_another_plan_picked_never_hides_the_default_plans_trade():
    # Dec 28, 2026: with "Boost 100%" picked on the device, the Today box left out the default plan's move to TLT
    page = render_scanner.render(SCAN)
    assert 'The default plan (Boost + rotation) trades at the close' in page and 'id="use-default"' in page


def test_page_never_waits_for_good():
    """A stalled download (a weak phone signal) must not leave the page or its charts stuck."""
    import render_scanner
    docs = os.path.join(os.path.dirname(__file__), '..', 'docs')
    P = render_scanner.PAGE
    assert 'rel="stylesheet" media="print" onload=' in P                      # the fonts never hold the page up
    assert "fetch('ohlc.json'" not in P.replace("steady('ohlc.json'", '')     # price files have a time limit
    sw = open(os.path.join(docs, 'sw.js'), encoding='utf-8').read()
    assert 'Promise.race' in sw and 'SLOW = 4000' in sw and 'my_calls' not in sw
