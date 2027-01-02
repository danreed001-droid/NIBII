"""The rule test (research/backtest/ablate.py): variants, the numbers read from the curves, and the report."""
import json
import os
import re
import sys
from datetime import date, timedelta

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'research', 'backtest'))
import ablate  # noqa: E402


def curve(rate_a, rate_b, start='2000-01-10', end='2026-11-19', split=ablate.TUNE_END, dip=None):
    """A daily curve growing at rate_a a year to `split` and rate_b after; dip=(date, fall) cuts it once."""
    d, v, out = date.fromisoformat(start), 100.0, []
    while d.isoformat() <= end:
        if d.weekday() < 5:
            out.append([d.isoformat(), v])
        v *= (1 + (rate_a if d.isoformat() < split else rate_b)) ** (1 / 365.25)
        if dip and d.isoformat() == dip[0]:
            v *= 1 - dip[1]
        d += timedelta(1)
    return out


def test_every_rule_is_a_setting_of_the_default_plan():
    line = [x for x in open(os.path.join(ROOT, 'research', 'backtest', 'overlay', 'scripts', 'improve.py'))
            if x.startswith(f"    '{ablate.PLAN}':")][0]
    for r, (where, keys, what) in ablate.RULES.items():
        assert where in ('top', 'leg') and what
        for k in keys:
            assert re.search(r'\b%s=' % k, line), (r, k)


def test_without_takes_the_keys_out_and_leaves_the_original():
    cfg = dict(top_n=5, vz=dict(k=4), pf=dict(a=1), plan=dict(ladder=(1.0,), legrot=dict(side=dict(share=1.0), rg_boost='side', major=dict(n=4), pick=('both', 126))))
    out = ablate.without(cfg, ['vz', 'side'])
    assert 'vz' not in out and out['pf'] == dict(a=1) and out['top_n'] == 5
    assert set(out['plan']['legrot']) == {'major', 'pick'}
    assert 'vz' in cfg and 'side' in cfg['plan']['legrot'] and 'rg_boost' in cfg['plan']['legrot']
    assert ablate.without(dict(top_n=5), ['major', 'vz']) == dict(top_n=5)      # nothing to drop, no plan: unchanged


def test_parse_names_and_refuses_unknown_rules():
    assert ablate.parse(['earnsell', 'sel=vz+pf']) == {'ABx_earnsell': ['earnsell'], 'ABx_sel': ['vz', 'pf']}
    with pytest.raises(SystemExit):
        ablate.parse(['nosuchrule'])
    with pytest.raises(SystemExit):
        ablate.parse(['sel=vz+nosuchrule'])


def test_stats_growth_and_worst_drop():
    g, dd = ablate.stats(curve(0.10, 0.10))
    assert g == pytest.approx(0.10, abs=0.002) and dd == 0
    g, dd = ablate.stats(curve(0.10, 0.10, dip=('2010-06-01', 0.30)))
    assert dd == pytest.approx(-0.30, abs=0.005)
    assert ablate.stats(curve(0.1, 0.1)[:10]) is None
    a = ablate.stats(curve(0.20, 0.05), None, ablate.TUNE_END)[0]
    b = ablate.stats(curve(0.20, 0.05), ablate.TUNE_END, None)[0]
    assert a == pytest.approx(0.20, abs=0.003) and b == pytest.approx(0.05, abs=0.003)


def curves():
    c = {'NBup': curve(0.50, 0.90), 'B1S': curve(0.10, 0.30), 'spy': curve(0.05, 0.16), 'qqq': curve(0.03, 0.20)}
    for r in ablate.RULES:
        c[f'ABx_{r}'] = curve(0.50, 0.90)                 # a rule that changes nothing
    c['ABx_vz'] = curve(0.40, 0.95)                       # helped before, hurt after
    c['ABx_pf'] = curve(0.45, 0.80)                       # helped on both
    c['ABx_major'] = curve(0.55, 0.85)                    # hurt before
    c['ABx_fedday'] = curve(0.495, 0.90)                  # helped before, by under a point
    return c


def test_report_worth_of_each_rule_and_what_to_drop():
    rep = ablate.report(curves())
    assert rep['rules']['vz']['worth_tune'] == pytest.approx(0.10, abs=0.004) and rep['rules']['vz']['worth_exam'] == pytest.approx(-0.05, abs=0.004)
    assert rep['rules']['major']['worth_tune'] == pytest.approx(-0.05, abs=0.004)
    assert rep['helped_tune'] == 3 and rep['helped_both'] == 1
    assert 'major' in rep['drop']['sel'] and 'vz' not in rep['drop']['sel'] and 'pf' not in rep['drop']['sel'] and 'fedday' not in rep['drop']['sel']
    assert 'fedday' in rep['drop']['sel1'] and set(rep['drop']['sel']) <= set(rep['drop']['sel1'])
    assert rep['sel'] is None and rep['missing'] == []
    assert rep['plan']['tune'][0] == pytest.approx(0.50, abs=0.004) and rep['plan']['exam'][0] == pytest.approx(0.90, abs=0.006)
    assert rep['years']['NBup']['2010'] == pytest.approx(0.50, abs=0.01)


def test_report_missing_variants_and_the_chosen_plans():
    c = curves()
    del c['ABx_candle']
    c['ABx_sel'] = curve(0.52, 0.40)
    rep = ablate.report(c)
    assert rep['missing'] == ['candle'] and 'candle' not in rep['rules']
    assert rep['sel']['exam'][0] == pytest.approx(0.40, abs=0.005) and rep['sel1'] is None
    md = ablate.markdown(rep)
    assert 'Not run' in md and 'candle' in md and '2000-2018' in md and '2019-2026' in md and 'Chosen on 2000-2018' in md
    with pytest.raises(SystemExit):
        ablate.report({'B1S': curve(0.1, 0.1)})


def test_load_curves_and_pick(tmp_path):
    c = curves()
    json.dump(dict(series={'NBup_boost': dict(pre=c['NBup']), 'NBup_auto': dict(pre=c['B1S']), 'spy': dict(pre=c['spy'])}), open(tmp_path / 'curves_dump_ab0.json', 'w'))
    json.dump(dict(series={'ABx_vz_boost': dict(pre=c['ABx_vz']), 'spy': dict(pre=c['qqq'])}), open(tmp_path / 'curves_dump_ab1.json', 'w'))
    json.dump(dict(series={'NBup_boost': dict(pre=c['B1S'])}), open(tmp_path / 'curves_dump_track.json', 'w'))   # another run's file: ignored
    got = ablate.load_curves(str(tmp_path))
    assert set(got) == {'NBup', 'ABx_vz', 'spy'} and got['NBup'] == c['NBup'] and got['spy'] == c['spy']
    out = tmp_path / 'r.json'
    json.dump(dict(drop=dict(sel=['major'], sel1=['fedday', 'major'])), open(out, 'w'))
    import io
    from contextlib import redirect_stdout
    buf = io.StringIO()
    with redirect_stdout(buf):
        ablate.main(['pick', str(out)])
    assert buf.getvalue().strip() == 'sel=major sel1=fedday+major'
    json.dump(dict(drop=dict(sel=[], sel1=[])), open(out, 'w'))
    buf = io.StringIO()
    with redirect_stdout(buf):
        ablate.main(['pick', str(out)])
    assert buf.getvalue().strip() == ''


def test_the_job_is_information_only():
    sh = open(os.path.join(ROOT, 'research', 'backtest', 'ablate.sh')).read()
    wf = open(os.path.join(ROOT, '.github', 'workflows', 'rule-test.yml')).read()
    for bad in ('track_record', 'plan_history', 'paper_ledger', 'scanner.html', 'momentum_scan', 'render_scanner'):
        assert bad not in wf and (bad not in sh or bad == 'track_record' and 'never touches data/track_record.json' in sh)
    assert 'git add research/validation/rule_test_2018.json research/validation/rule_test_2018.md' in wf
    assert set(re.findall(r'^run \d (.*)$', sh, re.M) and ' '.join(re.findall(r'^run \d (.*)$', sh, re.M)).split()) == set(ablate.RULES)
