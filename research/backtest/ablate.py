"""Rule test: which of the default plan's added rules earn their place on 2000-2018 alone, and what the plan built
from only those makes on 2019 onward. Information only: nothing here changes the live plan or the published record.

The default plan (engine variant NBup) is the Boost list plus a layer of switching and weighting rules added in
Oct-Nov 2026, each judged on the whole 2000-2026 history. This test reads them on years the choice did not see:

1. drop one: the plan without each rule in turn (RULES), against the whole plan, on 2000-2018 (TUNE_END) and after;
2. chosen on 2000-2018: the plan without every rule that did not help on 2000-2018 (`sel`), and without every rule
   that added less than a point a year there (`sel1`), read on the years after.

Limits, said in the report too: each rule's own settings were still chosen on all the years, and dropping rules one
at a time does not see how they work together.

    python ablate.py run <tag> <name>[=<rule>+<rule>...] ...   inside the engine folder (research/backtest/ablate.sh):
                                                               adds the variants and runs the engine on them
    python ablate.py report <engine data folder> <out.json> <out.md>
    python ablate.py pick <out.json>                           prints the two chosen-on-2000-2018 variants for step 2
"""
import copy
import glob
import json
import os
import sys
from datetime import date

TUNE_END = '2018-12-31'
PLAN, BOOST = 'NBup', 'B1S'          # the default plan and the Boost list without any of the layer
PRE = 'ABx'                          # prefix of the test's variants
# rule -> (where its keys sit in the plan's settings, the keys, what it is)
RULES = {
    'earnsell': ('top', ('earnsell',), 'near-high earnings sell'),
    'fallgroup': ('top', ('fallgroup',), 'falling stock-and-industry skip'),
    'rebound': ('top', ('rebound',), 'crash-rebound ranking'),
    'nostretch_down': ('top', ('nostretch_down',), 'run-up skip'),
    'vz': ('top', ('vz',), 'heavy-volume selling: no new buys'),
    'vz2': ('top', ('vz2',), 'heavy-volume selling: sell part'),
    'vw': ('top', ('vw',), 'buying-volume, earnings-jump and near-the-high weighting'),
    'pf': ('top', ('pf',), 'fading-energy filter'),
    'fzr': ('top', ('fzr',), 'buy freeze and green light'),
    'prec': ('leg', ('prec',), 'order of the re-entry, step-aside, lower-high and rebound rules'),
    'resist': ('leg', ('resist',), 'resistance-line exit'),
    'candle': ('leg', ('candle',), 'candle re-entry and crash-bottom candle'),
    'reentry': ('leg', ('reentry',), 'break re-entry'),
    'stretchwarn': ('leg', ('stretchwarn',), 'stretched-and-warned exit'),
    'jobwarn': ('leg', ('jobwarn',), 'unemployment step-aside'),
    'fedday': ('leg', ('fedday',), 'Fed-day hold'),
    'fstock': ('leg', ('fstock',), 'back to stocks after a rally'),
    'pbreak': ('leg', ('pbreak',), 'price-break haven rule'),
    'major': ('leg', ('major',), 'weekly downtrend exit'),
    'narrowcash': ('leg', ('narrowcash',), 'narrow-market step-aside'),
    'side': ('leg', ('side', 'rg_boost'), 'whipsaw switch'),
    'nobil': ('leg', ('nobil', 'nobil_n', 'nobil_fb'), 'no-T-bills haven pick'),
    'overlay': ('leg', ('overlay',), 'grinding-downtrend exit'),
}


def without(cfg, rules):
    """A deep copy of a variant's settings with the named rules' keys taken out (a key that isn't there is skipped)."""
    out = copy.deepcopy(cfg)
    leg = (out.get('plan') or {}).get('legrot') or {}
    for r in rules:
        where, keys, _ = RULES[r]
        for k in keys:
            (out if where == 'top' else leg).pop(k, None)
    return out


def parse(specs):
    """['earnsell', 'sel=vz+pf'] -> {'ABx_earnsell': ['earnsell'], 'ABx_sel': ['vz', 'pf']}. Unknown rules raise."""
    out = {}
    for s in specs:
        name, _, rules = s.partition('=')
        rules = [r for r in (rules or name).split('+') if r]
        bad = [r for r in rules if r not in RULES]
        if bad:
            raise SystemExit(f'unknown rule(s): {bad}')
        out[f'{PRE}_{name}'] = rules
    return out


def years(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days / 365.25


def stats(curve, a=None, b=None):
    """(growth a year, worst drop) of [[date, value], ...] between two dates; None when under 30 points."""
    pts = [(d, v) for d, v in curve if (a is None or d >= a) and (b is None or d <= b)]
    if len(pts) < 30 or pts[0][1] <= 0:
        return None
    peak, dd = pts[0][1], 0.0
    for _, v in pts:
        peak = max(peak, v)
        dd = min(dd, v / peak - 1)
    return round((pts[-1][1] / pts[0][1]) ** (1 / years(pts[0][0], pts[-1][0])) - 1, 4), round(dd, 4)


def year_table(curve):
    out, last = {}, None
    for d, v in curve:
        y = d[:4]
        if y not in out:
            out[y] = [last if last is not None else v, v]
        out[y][1] = v
        last = v
    return {y: round(b / a - 1, 4) for y, (a, b) in out.items()}


def load_curves(folder):
    """{variant: daily curve} from every curves_dump*.json in the engine's data folder (the '_boost' runs, and the
    benchmarks as 'spy' / 'qqq')."""
    out = {}
    for p in sorted(glob.glob(os.path.join(folder, 'curves_dump_ab*.json'))):
        for k, v in json.load(open(p))['series'].items():
            if k in ('spy', 'qqq'):
                out.setdefault(k, v['pre'])
            elif k.endswith('_boost'):
                out.setdefault(k[:-len('_boost')], v['pre'])
    return out


def report(curves, tune_end=TUNE_END):
    """The test's numbers from the curves: each variant on the two stretches, each rule's worth (whole plan minus the
    plan without it), the rules to keep, and the chosen-on-2000-2018 variants when they have been run."""
    if PLAN not in curves:
        raise SystemExit(f'no curve for the default plan ({PLAN})')
    end = curves[PLAN][-1][0]

    def both(k):
        c = curves.get(k)
        if not c:
            return None
        t, e, w = stats(c, None, tune_end), stats(c, tune_end, None), stats(c)
        return dict(tune=t, exam=e, all=w) if t and e else None

    plan, rules, missing = both(PLAN), {}, []
    for r, (_, _, what) in RULES.items():
        v = both(f'{PRE}_{r}')
        if not v:
            missing.append(r)
            continue
        rules[r] = dict(what=what, without=v, worth_tune=round(plan['tune'][0] - v['tune'][0], 4),
                        worth_exam=round(plan['exam'][0] - v['exam'][0], 4))
    drop0 = sorted(r for r, x in rules.items() if x['worth_tune'] <= 0)
    drop1 = sorted(r for r, x in rules.items() if x['worth_tune'] < 0.01)
    helped = [r for r, x in rules.items() if x['worth_tune'] > 0]
    out = dict(tune_end=tune_end, start=curves[PLAN][0][0], end=end, plan=plan, boost=both(BOOST),
               spy=both('spy'), qqq=both('qqq'), rules=rules, missing=missing, drop=dict(sel=drop0, sel1=drop1),
               helped_tune=len(helped), helped_both=sum(1 for r in helped if rules[r]['worth_exam'] > 0),
               sel=both(f'{PRE}_sel'), sel1=both(f'{PRE}_sel1'),
               years={k: year_table(curves[k]) for k in (PLAN, BOOST, f'{PRE}_sel', f'{PRE}_sel1', 'spy') if k in curves})
    return out


def pct(x, sign=True):
    return '-' if x is None else (f'{x * 100:+.1f}%' if sign else f'{x * 100:.1f}%')


def markdown(rep):
    a, b = rep['start'][:4], rep['tune_end'][:4]
    tune, exam = f'{a}-{b}', f'{int(b) + 1}-{rep["end"][:4]}'
    rows = [('Default plan (all rules)', rep['plan']), ('Chosen on ' + tune + ': without the rules that did not help there', rep.get('sel')),
            ('Chosen on ' + tune + ': without the rules worth under 1 point a year there', rep.get('sel1')),
            ('Boost list (none of the layer)', rep.get('boost')), ('S&P 500', rep.get('spy'))]
    L = ['# Rule test: the default plan\'s added rules, chosen on ' + tune + ' and read on ' + exam, '',
         f'Backtest {rep["start"]} to {rep["end"]}, S&P 500 members of each date, 0.15% a trade. Information only.', '',
         f'| | {tune} a year | worst drop | {exam} a year | worst drop |', '|---|---|---|---|---|']
    for name, v in rows:
        if v:
            L.append(f'| {name} | {pct(v["tune"][0])} | {pct(v["tune"][1])} | {pct(v["exam"][0])} | {pct(v["exam"][1])} |')
    L += ['', f'{rep["helped_tune"]} of {len(rep["rules"])} rules helped on {tune}; {rep["helped_both"]} of those also helped on {exam}.',
          '', f'Dropped for the first chosen plan: {", ".join(rep["drop"]["sel"]) or "none"}.',
          f'Dropped for the second: {", ".join(rep["drop"]["sel1"]) or "none"}.', '',
          '## Each rule: the whole plan minus the plan without it, in points a year', '',
          f'| Rule | {tune} | {exam} |', '|---|---|---|']
    for r, x in sorted(rep['rules'].items(), key=lambda kv: -kv[1]['worth_tune']):
        L.append(f'| {x["what"]} (`{r}`) | {x["worth_tune"] * 100:+.1f} | {x["worth_exam"] * 100:+.1f} |')
    if rep['missing']:
        L += ['', 'Not run (the engine stopped on them): ' + ', '.join(rep['missing']) + '.']
    L += ['', 'Limits: each rule\'s own settings were still chosen with all the years in view, and dropping rules one at a time '
          'does not see how they work together. The years after ' + b + ' were in view when the rules were written.', '']
    return '\n'.join(L)


def main(argv):
    if argv[:1] == ['run']:
        tag, todo = argv[1], parse(argv[2:])
        sys.path[:0] = ['scripts', '.']
        import improve                                  # the overlay engine (cwd is the engine folder)
        base = improve.VARIANTS[PLAN][0]
        for name, rules in todo.items():
            improve.VARIANTS[name] = (without(base, rules), None)
        keep = [PLAN, BOOST] if tag == '0' else []
        os.environ.update(ONLY=','.join(keep + list(todo)), TAG=f'_ab{tag}', DUMP_DAILY='1',
                          DUMP_CURVES=','.join([f'{k}_boost' for k in keep] + [PRE + '_']))
        improve.main()
    elif argv[:1] == ['report']:
        rep = report(load_curves(argv[1]))
        json.dump(rep, open(argv[2], 'w'), indent=1)
        open(argv[3], 'w').write(markdown(rep))
        print(markdown(rep))
    elif argv[:1] == ['pick']:
        d = json.load(open(argv[1]))['drop']
        print(' '.join(f'{k}={"+".join(v)}' for k, v in d.items() if v))
    else:
        raise SystemExit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
