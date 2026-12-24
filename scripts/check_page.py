"""Open the scanner page in a real browser (headless Chromium, via Playwright) and check that its script ran cleanly.

    python scripts/check_page.py                     # docs/scanner.html as it is
    python scripts/check_page.py --states            # instead: redrawn by this code in each plan state from the page's data:
                                                     # in stocks, cash, TLT, DBMF, the whipsaw switch, a signal
                                                     # day, a trade night, missing data and an empty plan list
    python scripts/check_page.py --log               # on a failure, also add a line to the issues log

Every top-level step of the page's script runs through a guard (render_scanner.py, since Nov 28, 2026): a step that
throws is noted at the top of the page and in window.__scannerErrors instead of blanking every section after it. This
check reads that list and any uncaught page error, then opens every tab at phone width and looks for a layout wider
than the screen, cut-off tab names, a squeezed crowding table and a blank 3D chart, and exits 1 when any has anything. Network requests other than
the page's own files are blocked, so it runs offline; failures to fetch those files don't count.

Needs `pip install playwright` and `python -m playwright install chromium` (the Verify and Top 5 Strongest workflows
install them). Without them it says so and exits 0, so a missing browser never blocks a run."""
import copy
import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'docs', 'scanner.html')
IGNORE = re.compile(r'Failed to load resource|Fetch API cannot load|net::ERR_|file://', re.I)
# Each tab at phone width (since Dec 24, 2026, after two breaks no script error showed: the crowding table squeezed into
# a strip by another section's styles, and the 3D chart an empty box with the browser's 3D graphics off).
LAYOUT = """async () => {
  const out = [], wait = ms => new Promise(r => setTimeout(r, ms)), bar = document.getElementById('tabbar');
  if (!bar || bar.hidden) return out;
  for (const b of bar.querySelectorAll('button[data-tab]')) {
    b.click(); await wait(150);
    const over = document.documentElement.scrollWidth - innerWidth;
    if (over > 2) out.push(b.textContent + ' tab is ' + over + 'px wider than the screen');
    if (b.scrollWidth - b.clientWidth > 1) out.push('tab name cut off: ' + b.textContent);
    const cr = document.getElementById('crowding'), cb = cr && cr.querySelector('.cw-bar');
    if (cb && !cr.closest('.tab-off') && cb.offsetWidth < cr.offsetWidth * 0.35) out.push('the crowding table is squeezed');
    const pv = document.getElementById('pv');
    if (pv && !pv.hidden && !pv.closest('.tab-off')) {
      pv.scrollIntoView(); await wait(600);
      const c = pv.querySelector('#pv-plot canvas'), g = c && c.getContext('2d');
      const px = g && c.width && c.height ? g.getImageData(0, 0, c.width, c.height).data : [];
      if (!px.some(v => v)) out.push('the 3D price-volume chart is blank without 3D graphics');
    }
  }
  return out;
}"""
SECTIONS = ('plan-holdings', 'holdings', 'trades', 'heat', 'dheat', 'story', 'myrecord')


def scan_data(html):
    m = re.search(r'<script type="application/json" id="scan-data">(.*?)</script>', html, re.S)
    return json.loads(m.group(1).replace('<\\/', '</')) if m else None


def states(D):
    """{name: scan data} for each plan state, built from tonight's data."""
    def rot(d):
        return d['plan']['auto']['rotation']
    out = {'as is': copy.deepcopy(D)}
    for mode in ('CASH', 'TLT', 'DBMF', 'boost'):
        d = copy.deepcopy(D)
        rot(d)['mode'] = mode
        out[f'mode {mode}'] = d
    d = copy.deepcopy(D)
    rot(d)['whip'] = dict(rot(d).get('whip') or {}, half='GLD', part=1.0)
    out['whipsaw switch'] = d
    d = copy.deepcopy(D)
    d['signalDay'] = True
    out['signal day'] = d
    d = copy.deepcopy(D)
    rot(d)['trade'] = d.get('asOf')
    out['trade night'] = d
    d = copy.deepcopy(D)
    for k in ('story', 'volBreak', 'sectorRsi', 'marketClock', 'track', 'human', 'option'):
        d.pop(k, None)
    for k in ('earnsell', 'resist', 'candle', 'reentry', 'credit', 'fallgroup', 'crashrank'):
        rot(d).pop(k, None)
    out['missing extras'] = d
    d = copy.deepcopy(D)
    d['planHoldings'] = []
    d['holdings'] = (d.get('holdings') or [])[:2]
    out['short lists'] = d
    return out


def check(paths):
    """{path: [problems]} for each page file."""
    from playwright.sync_api import sync_playwright
    out = {}
    with sync_playwright() as pw:
        exe = os.environ.get('CHROMIUM_PATH')   # a browser already on the machine (else Playwright's own)
        args = ['--disable-3d-apis']   # the page must also work in a browser with its 3D graphics off
        browser = pw.chromium.launch(executable_path=exe, args=args) if exe else pw.chromium.launch(args=args)
        for path in paths:
            page = browser.new_page(viewport={'width': 420, 'height': 900})
            probs = []
            page.on('pageerror', lambda e, p=probs: p.append('uncaught: ' + str(e)[:300]))
            page.on('console', lambda m, p=probs: p.append('console: ' + m.text[:300])
                    if m.type == 'error' and not IGNORE.search(m.text) else None)
            page.route('**/*', lambda r: r.continue_() if r.request.url.startswith('file:') else r.abort())
            page.goto('file://' + os.path.abspath(path), wait_until='domcontentloaded')
            page.wait_for_timeout(2000)
            probs += ['section: ' + x for x in (page.evaluate('window.__scannerErrors || []') or [])]
            if page.evaluate('window.__scannerErrors === undefined'):
                probs.append('the page script never started (no error list)')
            probs += ['layout: ' + x for x in page.evaluate(LAYOUT)]
            out[path] = probs
            page.close()
        browser.close()
    return out


def main(argv):
    try:
        import playwright  # noqa: F401
    except ImportError:
        print('check_page: Playwright is not installed here; skipped')
        return 0
    with open(PAGE) as f:
        html = f.read()
    files = {} if '--states' in argv else {'docs/scanner.html': PAGE}
    tmp = None
    if '--states' in argv:
        D = scan_data(html)
        if D is None:
            print('check_page: no scan data in docs/scanner.html')
            return 1
        sys.path.insert(0, os.path.join(ROOT, 'scripts'))
        import render_scanner as rs
        tmp = tempfile.mkdtemp()
        for name, d in states(D).items():
            p = os.path.join(tmp, re.sub(r'\W+', '_', name) + '.html')
            with open(p, 'w') as f:
                f.write(rs.render(d))
            files['state: ' + name] = p
    res = check(list(files.values()))
    bad = {k: res[p] for k, p in files.items() if res[p]}
    for k, p in files.items():
        print(('FAIL ' if res[p] else 'ok   ') + k + ('' if not res[p] else ': ' + ' | '.join(res[p])[:500]))
    if bad and '--log' in argv:
        import subprocess
        what = '; '.join(f"{k}: {v[0]}" for k, v in bad.items())[:400]
        subprocess.run([sys.executable, os.path.join(ROOT, 'scripts', 'log_issue.py'), 'page',
                        f"Part of tonight's scanner page failed to draw ({what}). The rest of the page shows; the plan is unaffected."])
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
