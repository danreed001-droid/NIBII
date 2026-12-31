#!/usr/bin/env python3
"""Renders docs/scanner.html - the "Top 5 Strongest" momentum dashboard -
from data/momentum_scan.json (written by scripts/momentum_scan.py).

Static like the Ledger page it sits next to: the data is embedded as JSON
and drawn by an inline script (holdings cards with sparklines, growth of
$100 vs SPY/QQQ, year by year, on-deck list, trade log, sortable top-100
table). Shares the Ledger's tokens, fonts and dark/light toggle.

Usage:
    python scripts/render_scanner.py
"""
import html
import json
import os
import sys
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ROOT, 'data', 'momentum_scan.json')
OUT_PATH = os.path.join(ROOT, 'docs', 'scanner.html')

PAGE = r'''<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>Top 5 Strongest</title>
<link rel="manifest" href="manifest.webmanifest">
<meta name="theme-color" content="#17181a">
<link rel="icon" type="image/png" href="img/app-192.png">
<link rel="apple-touch-icon" href="img/apple-touch-180.png">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Top 5">
<script>
  // installable app: the service worker (docs/sw.js) opens the last page seen when there is no connection
  if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) {
    window.addEventListener('load', function () { navigator.serviceWorker.register('sw.js').catch(function () {}); });
  }
  // A price file with a limit on standing still: 20 seconds with nothing arriving ends the try, and it tries once more.
  // A slow download that keeps moving is left alone.
  function steady(u, o) {
    function go() {
      return new Promise(function (ok, no) {
        var ac = window.AbortController ? new AbortController() : null, t, q = {}; for (var k in o || {}) q[k] = o[k]; if (ac) q.signal = ac.signal;
        function tick() { clearTimeout(t); t = setTimeout(function () { no(new Error('stalled')); if (ac) ac.abort(); }, 20000); }
        tick();
        fetch(u, q).then(function (r) {
          if (!r.ok || !r.body || !r.body.getReader) { if (!r.ok) { clearTimeout(t); ok(r); return; } return r.blob().then(function (b) { clearTimeout(t); ok(new Response(b)); }); }
          var rd = r.body.getReader(), parts = [];
          return (function more() { tick(); return rd.read().then(function (x) { if (x.done) { clearTimeout(t); ok(new Response(new Blob(parts))); return; } parts.push(x.value); return more(); }); })();
        }).catch(function (e) { clearTimeout(t); no(e); });
      });
    }
    return go().catch(go);
  }
  // the service worker says when this is the saved page and when the newest one has arrived
  if ('serviceWorker' in navigator) (function () {
    var touched = false, mine = null; ['pointerdown', 'keydown'].forEach(function (k) { window.addEventListener(k, function (e) { if (!e.target.closest || !e.target.closest('#pg-note')) touched = true; }, true); });
    function made(t) { var m = /"generatedAt":\s*"([^"]+)"/.exec(t); return m ? Date.parse(m[1]) : 0; }
    function note(h, bt) {
      var n = document.getElementById('pg-note'); if (!h) { if (n) n.remove(); return; }
      if (!n) { n = document.createElement('div'); n.id = 'pg-note'; n.setAttribute('role', 'status'); n.style.cssText = 'padding:10px 14px;background:#1f2023;color:#fff;border-bottom:1px solid #2c2c2a;font:500 14px/1.45 system-ui,sans-serif;display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center'; document.body.insertBefore(n, document.body.firstChild); }
      n.textContent = h; if (bt) { var b = document.createElement('button'); b.type = 'button'; b.textContent = bt; b.style.cssText = 'min-height:36px;padding:6px 14px;border-radius:8px;border:1px solid #3987e5;background:#2b62c9;color:#fff;font:inherit'; b.onclick = function () { location.reload(); }; n.appendChild(b); }
    }
    navigator.serviceWorker.addEventListener('message', function (e) {
      var w = e.data && e.data.page; if (!w) return;
      if (w === 'saved') note('Slow connection. This is the page saved on this device; the newest one is still loading.');
      else if (w === 'failed') note('Couldn\u2019t reach the newest page. This is the one saved on this device.', 'Try again');
      else if (w === 'fresh') caches.match(location.pathname).then(function (r) { return r ? r.text() : ''; }).then(function (t) {
        mine = mine || made(document.documentElement.innerHTML);
        if (!(made(t) > mine)) return note('');
        if (!touched && window.scrollY < 200) location.reload(); else note('A newer page is ready.', 'Show it');
      }).catch(function () { note(''); });
    });
    navigator.serviceWorker.startMessages();
  })();
</script>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Space+Grotesk:wght@500;600&display=swap" rel="stylesheet" media="print" onload="this.media='all'">
<style>
:root {
  --bg: #0d0d0d; --surface: #17181a; --surface-2: #1f2023; --ink: #ffffff; --ink-2: #c3c2b7;
  --muted: #8b8a85; --hairline: #2c2c2a; --accent: #3987e5; --gold: #d9b46a;
  --masthead-bg: #17181a; --masthead-ink: #ffffff; --masthead-ink-2: #a9adba;
  --pos: #3fbf5f; --neg: #e5605a; --grid: #2c2c2a;
  --s-strat: #3987e5; --s-spy: #c98500; --s-qqq: #d55181; --s-spmo: #9aa86a; --s-calls: #e0a43a; --s-ccalls: #d98ad0; --s-plan: #3fb8a0; --s-boost: #a989f5; --s-b100: #4fd1e8; --s-rot: #f2d03b; --s-cush: #e6a14a; --s-mon: #f08c4a; --s-monb: #8fbf3a;
  --pc-stocks: #4a8ee0; --pc-gold: #b88a2c; --pc-bonds: #2f9e8a; --pc-futures: #9277e6; --pc-cash: #8b8a85;
  color-scheme: dark;
}
:root[data-mtl-theme="light"] {
  --bg: #f4f3ef; --surface: #fdfdfc; --surface-2: #f0efea; --ink: #0b0c0e; --ink-2: #52514e;
  --muted: #898781; --hairline: #e1e0d9; --accent: #2a78d6; --gold: #93701f;
  --masthead-bg: #10141c; --masthead-ink: #f4f3ef; --masthead-ink-2: #a9adba;
  --pos: #0a8f0a; --neg: #c43232; --grid: #e1e0d9;
  --s-strat: #2a78d6; --s-spy: #eda100; --s-qqq: #e87ba4; --s-spmo: #6b7a33; --s-calls: #b7791f; --s-ccalls: #a1459a; --s-plan: #13866f; --s-boost: #6d44d4; --s-b100: #0a8aa3; --s-rot: #8a6d00; --s-cush: #b4600b; --s-mon: #c4561a; --s-monb: #5f8a12;
  --pc-stocks: #2a78d6; --pc-gold: #a8760f; --pc-bonds: #0e8a72; --pc-futures: #6d44d4; --pc-cash: #898781;
  color-scheme: light;
}
* { box-sizing: border-box; }
[hidden] { display: none !important; }
body { background: var(--bg); color: var(--ink); margin: 0; font: 15px/1.55 "Space Grotesk", system-ui, -apple-system, "Segoe UI", sans-serif; }
.wrap { max-width: 1120px; margin-inline: auto; padding: 0 16px 64px; }
/* tabs (owner's ask, Dec 13, 2026): Today / Plan / Market / Research / Mine. A section in another tab is folded to zero
   height but keeps its full width, so charts drawn while it is out of sight still come out the right size. */
.tabmark { display: none; }
.wrap > * { scroll-margin-top: calc(66px + env(safe-area-inset-top, 0px)); }   /* clear of the sticky tab bar */
.tabbar { position: sticky; top: env(safe-area-inset-top, 0px); z-index: 50; display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 6px; max-width: 620px;
  padding: 10px 0; margin: 0 0 6px; background: var(--bg); border-bottom: 1px solid var(--hairline); }
.tabbar button { font: inherit; font-size: .84rem; padding: 8px 2px; border: 1px solid var(--hairline); border-radius: 10px; background: var(--surface); color: var(--ink-2); cursor: pointer; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
@media (max-width: 520px) { .tabbar { gap: 5px; } .tabbar button { font-size: .75rem; padding: 9px 1px; } }
.tabbar button.on { background: var(--accent); border-color: transparent; color: var(--bg); font-weight: 600; }
.wrap > .tab-off { height: 0 !important; min-height: 0 !important; margin-top: 0 !important; margin-bottom: 0 !important; padding-top: 0 !important; padding-bottom: 0 !important;
  border-top-width: 0 !important; border-bottom-width: 0 !important; overflow: hidden !important; visibility: hidden !important; pointer-events: none; }
h1, h2 { font-family: "Fraunces", Georgia, serif; margin: 0; text-wrap: balance; }
.mono, td.num, .num { font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; font-variant-numeric: tabular-nums; }
a { color: var(--accent); }
.pos { color: var(--pos); } .neg { color: var(--neg); } .muted { color: var(--muted); }

/* masthead */
.masthead { background: var(--masthead-bg); color: var(--masthead-ink);
  background-image: radial-gradient(1200px 300px at 85% -40%, rgba(217,180,106,0.16), transparent 60%); }
.masthead-inner { max-width: 1120px; margin-inline: auto; padding: 20px 16px 24px; border-bottom: 2px solid var(--gold); }
.nav { display: flex; justify-content: space-between; flex-wrap: wrap; gap: 6px 12px; font-size: 0.8rem; }
.nav a { color: var(--masthead-ink-2); text-decoration: none; }
.nav a:hover { color: var(--gold); }
.nav .bt { color: var(--gold); font-weight: 600; }
.nav-r { display: flex; align-items: center; gap: 14px; }
@media (max-width: 520px) { .nav-r { gap: 6px 12px; flex-wrap: wrap; font-size: 0.76rem; } .nav-r .bt { white-space: nowrap; } }
.nav .add { border: 1px solid var(--gold); border-radius: 999px; padding: 1px 9px; }
.eyebrow { font-size: 0.72rem; letter-spacing: 0.16em; text-transform: uppercase; color: var(--gold); font-weight: 600; margin: 16px 0 6px; }
.top { display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; }
h1 { font-size: 2.4rem; font-weight: 600; }
.subtitle { color: var(--masthead-ink-2); margin: 8px 0 0; font-size: 0.92rem; max-width: 760px; }
.meta { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px; }
.meta span { border: 1px solid rgba(255,255,255,0.14); border-radius: 999px; padding: 4px 11px; font-size: 0.76rem; color: var(--masthead-ink-2); }
.meta b { color: var(--masthead-ink); font-weight: 600; }
.evf .evf-q { width: 100%; }
.evf input, .evf select { font: inherit; font-size: 16px; color: var(--ink); background: var(--surface-2); border: 1px solid var(--hairline);
  border-radius: 8px; padding: 7px 10px; min-width: 0; }
.evf select { padding: 7px 4px; }
.evf .evf-mv { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin-top: 8px; color: var(--muted); font-size: 0.86rem; }
.evf .evf-mv input { width: 3em; padding: 7px 5px; }
.evf .evf-n { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
@media (max-width: 520px) { .evf { padding: 12px; } .evf .evf-mv { gap: 5px; } }
.evf button { font: inherit; font-size: 0.86rem; color: var(--muted); background: none; border: 0; padding: 7px 4px; cursor: pointer;
  text-decoration: underline; text-underline-offset: 2px; }
.evf .evf-count { color: var(--muted); font-size: 0.82rem; margin: 8px 0 0; }
.evf table { width: 100%; border-collapse: collapse; font-size: 0.84rem; margin-top: 6px; }
.evf th { text-align: left; color: var(--muted); font-weight: 600; font-size: 0.72rem; border-bottom: 1px solid var(--hairline); padding: 4px;
  text-transform: none; letter-spacing: 0; background: none; white-space: nowrap; }
.evf td { border-bottom: 1px solid var(--hairline); padding: 6px 4px; vertical-align: top; text-align: left; white-space: normal; }
.evf td.d { white-space: nowrap; color: var(--muted); width: 3.6em; } .evf td.d small { display: block; font-size: 0.72rem; }
.evf .n { text-align: right; white-space: nowrap; }
.evf .tag { font-size: 0.68rem; background: var(--surface-2); color: var(--muted); border-radius: 6px; padding: 1px 6px; white-space: nowrap; }
.evf .clamp { display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.evf td a { color: inherit; text-decoration-color: var(--muted); text-underline-offset: 2px; }
.evf .evf-more { font-size: 0.82rem; margin: 8px 0 0; }
.evr { font-size: 0.86rem; }
.evr .evr-norm, .evr .evr-note { color: var(--muted); font-size: 0.78rem; line-height: 1.45; margin: 0; }
.evr .evr-row { border-top: 1px solid var(--hairline); padding: 8px 0; }
.evr .evr-row:first-of-type { margin-top: 8px; }
.evr .evr-h { display: flex; gap: 8px; align-items: baseline; }
.evr .evr-h .when { color: var(--muted); font-size: 0.76rem; white-space: nowrap; min-width: 3.6em; }
.evr .evr-h .evr-t { flex: 1; font-weight: 600; color: var(--ink); line-height: 1.35; }
.evr .evr-o .ok { color: var(--pos); font-weight: 700; margin-left: 3px; }
.evr .evr-cs { display: flex; flex-wrap: wrap; gap: 4px 6px; margin-top: 4px; }
.evr .evr-c { font-size: 0.78rem; border-radius: 6px; padding: 2px 7px; background: var(--surface-2); white-space: nowrap; }
.evr .evr-c b { font-weight: 700; } .evr .evr-c small { color: var(--muted); }
.evr .evr-c.neg b { color: var(--neg); } .evr .evr-c.pos b { color: var(--pos); }
.evr .tag { font-size: 0.68rem; background: var(--surface-2); color: var(--muted); border-radius: 6px; padding: 1px 6px; white-space: nowrap; }
.evr .evr-o { color: var(--ink-2); font-size: 0.82rem; margin: 4px 0 0 calc(3.6em + 8px); line-height: 1.5; }
.evr .evr-o b { font-weight: 600; color: var(--ink); } .evr .evr-o b.pos { color: var(--pos); } .evr .evr-o b.neg { color: var(--neg); }
.evr .evr-note { border-top: 1px solid var(--hairline); padding-top: 8px; }
@media (max-width: 520px) { .evr .evr-o { margin-left: 0; } .evr .evr-h { flex-wrap: wrap; justify-content: space-between; } .evr .evr-h .evr-t { order: 3; flex: 1 0 100%; } }
__DOMCSS__
.issues-card ul { margin: 6px 0 0; padding-left: 0; list-style: none; }
.issues-card li { padding: 7px 0; border-top: 1px solid var(--hairline); font-size: 0.84rem; line-height: 1.45; }
.issues-card li:first-child { border-top: 0; }
.issues-card .when { color: var(--muted); font-size: 0.74rem; margin-right: 6px; white-space: nowrap; }
.issues-card .ok { color: var(--pos); font-weight: 600; }
.issues-card .clamp { display: -webkit-box; -webkit-line-clamp: 2; line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.issues-card .more { font-size: 0.82rem; margin: 6px 0 0; }
.meta b.pos { color: var(--pos); } .meta b.neg { color: var(--neg); } .meta b.warn { color: var(--gold); }
.meta .market-signs { flex-basis: 100%; font-size: 0.8rem; line-height: 1.4; color: var(--muted); }
.meta .data-issues { flex-basis: 100%; border: 1px solid var(--neg); border-radius: 8px; padding: 8px 11px; font-size: 0.82rem; line-height: 1.4; color: var(--masthead-ink); background: rgba(220, 60, 60, 0.14); }
.meta .dot { display: inline-block; width: 7px; height: 7px; border-radius: 99px; background: #5fb87a; margin-right: 6px; vertical-align: 1px; }
.meta .dot.aging { background: #d9b46a; } .meta .dot.stale { background: #e5705f; }
.theme-toggle { display: inline-flex; align-items: center; justify-content: center; width: 30px; height: 30px; border-radius: 999px;
  border: 1px solid rgba(255,255,255,0.18); background: transparent; color: var(--masthead-ink-2); cursor: pointer; }
.theme-toggle:hover { color: var(--gold); border-color: var(--gold); }
.theme-toggle svg { width: 15px; height: 15px; } .theme-toggle svg[hidden] { display: none; }

.section-label { font-size: 0.72rem; letter-spacing: 0.12em; text-transform: uppercase; color: var(--muted); font-weight: 600;
  margin: 34px 0 12px; display: flex; justify-content: space-between; align-items: baseline; gap: 12px; flex-wrap: wrap; }
.section-label .hint { text-transform: none; letter-spacing: 0; font-weight: 500; font-size: 0.8rem; }
.section-label .hint a { color: var(--accent); text-decoration: none; }

/* your holdings now: live change today and the session before (from docs/my_calls.json "moves") */
.mine { margin-top: 18px; background: var(--surface); border: 1px solid var(--hairline); border-left: 4px solid var(--accent);
  border-radius: 12px; padding: 12px 16px; font-size: 0.88rem; }
.mine-h { display: flex; justify-content: space-between; align-items: baseline; gap: 8px 14px; flex-wrap: wrap; }
.mine-h b { font-weight: 600; }
.mine-st { font-size: 0.76rem; color: var(--muted); font-variant-numeric: tabular-nums; }
.mine-st .dot { display: inline-block; width: 7px; height: 7px; border-radius: 50%; background: var(--pos); margin-right: 5px; vertical-align: 1px; }
.mine-tot { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin: 10px 0 8px; }
.mine-tot.three { grid-template-columns: 1fr 1fr 1fr; } .mine-tot.three b { font-size: 1.15rem; }
.mine-tot.four { grid-template-columns: repeat(4, 1fr); } .mine-tot.four b { font-size: 1.15rem; }
@media (max-width: 520px) { .mine-tot.four { grid-template-columns: 1fr 1fr; } }
.mine-tot div { border: 1px solid var(--hairline); border-radius: 10px; padding: 8px 10px; }
.mine-tot > div > span { display: block; font-size: 0.72rem; color: var(--muted); letter-spacing: 0.04em; text-transform: uppercase; }
.mine-tot b { font-size: 1.35rem; font-variant-numeric: tabular-nums; }
.mine-tw { overflow-x: auto; }
.mine table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; font-size: 0.84rem; }
@media (max-width: 520px) { .mine .nm, .mine .px { display: none; } .mine th, .mine td { padding-left: 6px; } .mine th { font-size: 0.64rem; } }
.mine th { font-size: 0.7rem; color: var(--muted); font-weight: 600; text-align: right; padding: 4px 0 4px 8px; }
.mine th:first-child, .mine td:first-child { text-align: left; padding-left: 0; }
.mine td { text-align: right; padding: 5px 0 5px 8px; border-top: 1px solid var(--hairline); }
.mine td small { color: var(--muted); }
.mine .up { color: var(--pos); } .mine .dn { color: var(--neg); }
.mine-key { margin-top: 8px; font-size: 0.78rem; color: var(--ink-2); }
.mine-key input { width: 11em; margin-top: 4px; max-width: 100%; font: inherit; padding: 3px 6px; border: 1px solid var(--hairline); border-radius: 6px; background: transparent; color: inherit; }
.mine-key button { font: inherit; padding: 3px 10px; border: 1px solid var(--hairline); border-radius: 6px; background: transparent; color: inherit; cursor: pointer; }
.mine-key a { color: var(--accent); }

/* rebalance banner */
.banner { margin-top: 18px; display: flex; gap: 10px 16px; align-items: center; flex-wrap: wrap; background: var(--surface);
  border: 1px solid var(--hairline); border-left: 4px solid var(--gold); border-radius: 12px; padding: 12px 16px; font-size: 0.88rem; }
.banner b { font-weight: 600; }
.banner .otherplan { flex-basis: 100%; display: flex; gap: 8px 12px; align-items: center; flex-wrap: wrap; padding-bottom: 10px; border-bottom: 1px solid var(--hairline); }
.banner .otherplan.on > b { color: var(--gold); }
.banner .otherplan button { font: inherit; font-size: .82rem; font-weight: 600; color: var(--accent); background: none; border: 1px solid var(--accent); border-radius: 999px; padding: 4px 12px; cursor: pointer; }
.banner .why { flex-basis: 100%; margin: 2px 0 0; padding-left: 18px; font-size: 0.85rem; color: var(--ink-2); }
.banner .why li { margin-top: 3px; }
.tag { display: inline-flex; align-items: center; gap: 4px; border-radius: 999px; padding: 2px 9px; font-size: 0.74rem; font-weight: 600;
  border: 1px solid var(--hairline); }
.tag.buy { color: var(--pos); border-color: color-mix(in srgb, var(--pos) 50%, transparent); }
.tag.sell { color: var(--neg); border-color: color-mix(in srgb, var(--neg) 50%, transparent); }
.tag.ndx { font-size: 0.64rem; padding: 1px 6px; color: var(--muted); letter-spacing: 0.04em; }
.tag.earn { color: var(--gold); border-color: color-mix(in srgb, var(--gold) 60%, transparent); }
.hold.earn-soon { border: 3px solid var(--gold); padding: 12px 12px 10px; }

/* holdings */
.holdings { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-top: 16px; }
@media (max-width: 1000px) { .holdings { grid-template-columns: repeat(auto-fill, minmax(min(200px, 100%), 1fr)); } }
.hold { position: relative; background: var(--surface); border: 1px solid var(--hairline); border-radius: 14px; padding: 14px 14px 12px;
.grp-box { margin-top: 8px; padding-top: 7px; border-top: 1px solid var(--hairline); display: grid; gap: 3px; font-size: 0.76rem; }
.grp-line { display: flex; justify-content: space-between; gap: 6px; align-items: center; }
.grp-box .grp-n { color: var(--ink-2); line-height: 1.25; margin-top: -1px; } .grp-line .grp-v { white-space: nowrap; font-family: ui-monospace, Menlo, monospace; }
.grp-line .r6pill { display: inline-block; min-width: 34px; padding: 0 5px; border-radius: 999px; font-size: 0.7rem; font-weight: 700; color: #fff; text-align: center; }
.grp-line .r6pill.r6p { background: #1f9a5a; } .grp-line .r6pill.r6n { background: #c8413a; }
  display: flex; flex-direction: column; gap: 8px; overflow: hidden; }
.hold[data-t] { cursor: pointer; transition: border-color .15s; }
.hold[data-t]:hover { border-color: var(--muted); }
.hold[data-t]:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.hold[aria-expanded="true"] { border-color: var(--gold); }
.chart-hint { font-size: 0.7rem; color: var(--muted); text-align: right; }
.swpanel { margin-top: 12px; }
.swhead { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; flex-wrap: wrap; }
.swhead h3 { margin: 0; font: 600 1.05rem "Space Grotesk", system-ui, sans-serif; }
.swhead .x { font: inherit; font-size: 0.8rem; border: 1px solid var(--hairline); background: var(--surface-2); color: var(--ink-2); border-radius: 999px; padding: 4px 12px; cursor: pointer; }
.swpat { display: flex; flex-wrap: wrap; gap: 6px 14px; align-items: center; font-size: 0.78rem; color: var(--ink-2); margin: 6px 0 2px; }
.swpat label { max-width: 100%; }
.swpat select { max-width: min(260px, 62vw); font: inherit; padding: 2px 6px; border-radius: 8px; border: 1px solid var(--hairline); background: var(--surface-2); color: var(--ink); }
.swpat .nzread.hot b { color: var(--neg); }
.swpat .ptkey { color: var(--muted); }
.ptl { font: 600 9px ui-monospace, monospace; }
.swread { display: inline-block; font-size: 0.72rem; font-weight: 700; padding: 2px 8px; border-radius: 999px; margin-left: 6px; vertical-align: 2px; }
.swread.up { background: color-mix(in srgb, var(--pos) 18%, transparent); color: var(--pos); }
.swread.down { background: color-mix(in srgb, var(--neg) 18%, transparent); color: var(--neg); }
.swread.chop { background: var(--surface-2); color: var(--muted); }
.swchart { position: relative; margin-top: 8px; }
.swchart svg { display: block; width: 100%; height: auto; overflow: visible; }
.swchart .wick { stroke-width: 1; }
.swchart .wkbox { fill-opacity: .05; stroke-width: .9; stroke-opacity: .9; }
.swchart .wkwick { stroke-width: .9; stroke-opacity: .55; stroke-dasharray: 3 2; }
.swchart { --wkup: #2f7fd6; --wkdn: #e0a800; }
.pkbar { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; margin: 6px 0 2px; }
.pkbar input[type=text], #pk-in { font: inherit; font-size: .95rem; width: 12rem; max-width: 100%; padding: 6px 10px; border-radius: 8px; border: 1px solid var(--hairline); background: var(--surface-2); color: var(--ink); text-transform: uppercase; }
#pk-chart { min-height: 40px; position: relative; }
.swrng { display: inline-flex; gap: 4px; margin: 0 12px 4px 0; vertical-align: middle; }
.swrng button { font: inherit; font-size: .78rem; padding: 3px 10px; border-radius: 999px; border: 1px solid var(--hairline); background: transparent; color: var(--muted); cursor: pointer; }
.swrng button[aria-pressed="true"] { background: var(--ink); color: var(--bg); border-color: var(--ink); }
.wkc { font-size: .8rem; color: var(--muted); display: inline-flex; gap: 5px; align-items: center; margin: 0 0 4px; cursor: pointer; }
.swchart .lbl { font: 700 10px ui-monospace, monospace; fill: var(--ink); }
.swchart .strip text { font: 700 9px "Space Grotesk", system-ui, sans-serif; }
.swnote { font-size: 0.78rem; color: var(--muted); margin: 8px 0 0; }
.hold::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 3px; background: linear-gradient(90deg, var(--gold), transparent); }
.why { margin: 10px 0 0; font-size: 0.78rem; line-height: 1.45; }
.why summary { cursor: pointer; font-weight: 600; color: var(--accent); padding: 6px 0; }
.why ul { margin: 4px 0 0; padding-left: 18px; }
.why li { margin: 2px 0; }
.hold-top { display: flex; justify-content: space-between; align-items: center; }
.rank { font-family: ui-monospace, monospace; font-size: 0.74rem; color: var(--gold); font-weight: 600; }
.tk { font-family: "Fraunces", Georgia, serif; font-size: 1.6rem; font-weight: 600; line-height: 1.05; }
.nm { color: var(--ink-2); font-size: 0.78rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.big { font-family: ui-monospace, monospace; font-size: 1.35rem; font-weight: 600; line-height: 1.1; }
.small { font-size: 0.72rem; color: var(--muted); }
.spark { width: 100%; height: 44px; display: block; }
.spark path { fill: none; stroke-width: 1.8; stroke-linejoin: round; }
.kv { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 10px; font-size: 0.74rem; }
.kv span { color: var(--muted); } .kv b { font-family: ui-monospace, monospace; font-weight: 600; text-align: right; }
.tr { display: inline-flex; gap: 6px; font-size: 0.74rem; color: var(--muted); }
.tr i { font-style: normal; font-weight: 600; }
.up { color: var(--pos); } .down { color: var(--neg); } .chop { color: var(--muted); }

/* stat tiles */
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(170px, 1fr)); gap: 1px; background: var(--hairline); border: 1px solid var(--hairline);
  border-radius: 12px; overflow: hidden; }
@media (max-width: 720px) { .stats { grid-template-columns: repeat(2, 1fr); } }
.stat { background: var(--surface); padding: 14px 16px; display: flex; flex-direction: column; gap: 3px; }
.stat-label { font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); }
.stat-value { font-family: ui-monospace, monospace; font-size: 1.5rem; font-weight: 600; line-height: 1.2; }
.stat-sub { font-size: 0.75rem; color: var(--ink-2); }
.stat.default { box-shadow: inset 4px 0 0 var(--s-rot); }
.stat.default .stat-label { color: var(--ink); font-weight: 600; }
.badge-def { display: inline-block; margin-left: 6px; padding: 1px 6px; border-radius: 999px; background: var(--s-rot); color: var(--surface); font-size: 0.62rem; font-weight: 700; letter-spacing: 0.05em; text-transform: uppercase; vertical-align: 1px; }

/* charts */
.card { background: var(--surface); border: 1px solid var(--hairline); border-radius: 12px; padding: 14px 16px; }
.two { display: grid; grid-template-columns: 1.7fr 1fr; gap: 12px; }
@media (max-width: 900px) { .two { grid-template-columns: 1fr; } }
.two > * { min-width: 0; }
.chart-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; flex-wrap: wrap; margin-bottom: 6px; }
.chart-title { font-size: 0.95rem; font-weight: 600; margin: 0; }
.chart-sub { font-size: 0.78rem; color: var(--muted); margin: 2px 0 0; }
.legend { display: flex; gap: 14px; flex-wrap: wrap; font-size: 0.78rem; color: var(--ink-2); margin: 4px 0 6px; }
.legend span { display: inline-flex; align-items: center; gap: 6px; }
.legend .lg { display: inline-flex; align-items: center; gap: 6px; font: inherit; color: inherit; background: none; border: 1px solid var(--hairline); border-radius: 999px; padding: 3px 9px; cursor: pointer; }
.legend .lg[aria-pressed="false"] { opacity: 0.45; text-decoration: line-through; }
.legend .lg-hint { font-size: 0.72rem; }
.legend .lg.default { font-weight: 600; border-color: var(--s-rot); }
.legend .seg { margin-right: 4px; }
.years th.def, .years td.def { background: color-mix(in srgb, var(--s-rot) 12%, transparent); }
.years th.def { color: var(--ink); }
.years th .sub { display: block; font-weight: 400; font-size: 0.66rem; color: var(--muted); }
.key { width: 16px; height: 3px; border-radius: 2px; background: var(--c); }
.seg { display: inline-flex; border: 1px solid var(--hairline); border-radius: 999px; padding: 2px; background: var(--surface-2); }
.seg button { font: inherit; font-size: 0.76rem; border: 0; background: transparent; color: var(--ink-2); padding: 3px 10px; border-radius: 999px; cursor: pointer; }
.seg button[aria-pressed="true"] { background: var(--ink); color: var(--bg); font-weight: 600; }
.wc-btn { font: inherit; font-size: 13px; padding: 4px 10px; margin: 2px 2px; border-radius: 6px; border: 1px solid var(--hairline); background: var(--surface); color: inherit; cursor: pointer; }
.wc-btn[aria-pressed="true"] { background: var(--ink); color: var(--bg); border-color: var(--ink); font-weight: 600; }
.chart { position: relative; }
.chart svg { display: block; width: 100%; height: auto; overflow: visible; }
.grid line { stroke: var(--grid); stroke-width: 1; }
.axis text { fill: var(--muted); font-size: 11px; font-family: ui-monospace, monospace; }
.base { stroke: var(--muted); stroke-width: 1; stroke-dasharray: 3 3; }
.line { fill: none; stroke-linejoin: round; stroke-linecap: round; stroke-width: 1.8; }
.line.main { stroke-width: 2.6; }
.line.default { stroke-width: 3.6; }
.endlabel { font-size: 11px; font-family: ui-monospace, monospace; fill: var(--ink-2); }
.cross { stroke: var(--muted); stroke-width: 1; }
.dotm { stroke: var(--surface); stroke-width: 2; }
.tip { position: absolute; pointer-events: none; background: var(--ink); color: var(--bg); font-size: 0.76rem; padding: 7px 10px; border-radius: 6px; min-width: 150px; z-index: 3; }
.tip .row { display: flex; align-items: center; gap: 6px; white-space: nowrap; }
.tip .row i { width: 12px; height: 3px; background: var(--c); display: inline-block; }
.tip b { font-family: ui-monospace, monospace; }

/* years */
.years td, .years th { padding: 6px 6px; }
.years.tight td, .years.tight th { padding: 6px 4px; } .years.tight .ybar i { display: none; } .years.tight .ybar { gap: 0; }
.ybar { display: flex; align-items: center; gap: 6px; }
.ybar i { display: block; height: 8px; border-radius: 3px; background: var(--c); min-width: 2px; }
.ybar.neg i { background: var(--neg); opacity: 0.8; }

/* on deck + trades */
.deck { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(250px, 100%), 1fr)); gap: 8px; }
.dk { background: var(--surface); border: 1px solid var(--hairline); border-radius: 10px; padding: 9px 12px; display: grid;
  grid-template-columns: 34px 1fr auto; gap: 2px 10px; align-items: center; }
.dk .rank { font-size: 0.8rem; }
.dk[data-t] { cursor: pointer; transition: border-color .15s; }
.dk[data-t]:hover { border-color: var(--muted); }
.dk[data-t]:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.dk[aria-expanded="true"] { border-color: var(--gold); }
.deck > .swpanel, .holdings > .swpanel { grid-column: 1 / -1; margin-top: 0; }
.dk .tk2 { font-weight: 600; } .dk .nm2 { font-size: 0.72rem; color: var(--muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; grid-column: 2; }
.dk .val { text-align: right; font-family: ui-monospace, monospace; font-size: 0.85rem; font-weight: 600; }
.dk .chg { text-align: right; font-size: 0.72rem; grid-column: 3; }
.timeline { list-style: none; margin: 0; padding: 0; }
.timeline li { display: grid; grid-template-columns: 92px 52px 1fr auto; gap: 8px; align-items: center; padding: 7px 0; border-bottom: 1px solid var(--hairline); font-size: 0.84rem; }
.timeline li:last-child { border-bottom: 0; }
.timeline .when { color: var(--muted); font-size: 0.76rem; font-family: ui-monospace, monospace; }

/* table */
.filters { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 10px; }
.filters input, .filters select { font: inherit; font-size: 0.85rem; background: var(--surface); color: var(--ink); border: 1px solid var(--hairline); border-radius: 8px; padding: 7px 10px; min-width: 0; }
.filters input { flex: 1 1 200px; }
.count { font-size: 0.78rem; color: var(--muted); margin-left: auto; }
/* 3D price-volume chart */
.pv { background: var(--surface); border: 1px solid var(--hairline); border-radius: 12px; padding: 14px 14px 12px; margin-bottom: 18px; }
.pv-bar { display: flex; flex-wrap: wrap; gap: 8px 16px; align-items: center; margin-bottom: 8px; }
.pv-group { display: flex; flex-wrap: wrap; gap: 5px; align-items: center; }
.pv-group > span { font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); margin-right: 2px; }
.pv button { font: inherit; font-size: 0.78rem; border: 1px solid var(--hairline); background: transparent; color: var(--ink-2);
  border-radius: 999px; padding: 4px 10px; cursor: pointer; }
.pv button:hover { border-color: var(--muted); color: var(--ink); }
.pv button[aria-pressed="true"] { background: var(--ink); border-color: var(--ink); color: var(--surface); }
.pv button.tk { font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; font-size: 0.74rem; }
.pv button.tk.held { border-color: color-mix(in srgb, var(--gold) 70%, var(--hairline)); }
.pv button.tk sup { color: var(--muted); font-size: 0.6rem; margin-left: 2px; }
.pv button.tk[aria-pressed="true"] sup { color: inherit; opacity: 0.7; }
.pv-stage { position: relative; border-radius: 10px; overflow: hidden; background: var(--surface-2); }
.pv-plot { width: 100%; height: min(68vh, 560px); min-height: 360px; }
.pv-wait { position: absolute; inset: 0; display: grid; place-items: center; color: var(--muted); font-size: 0.85rem; pointer-events: none; }
.pv-hint { position: absolute; left: 12px; bottom: 8px; font-size: 0.72rem; color: var(--muted); pointer-events: none; }
.pv-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(140px, 1fr)); gap: 8px 12px; margin-top: 10px; }
.pv-stat { border-top: 1px solid var(--hairline); padding-top: 6px; min-width: 0; }
.pv-stat .k { font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.08em; color: var(--muted); }
.pv-stat .v { font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; font-variant-numeric: tabular-nums; font-size: 0.98rem; margin-top: 2px; }
.pv-stat .s { font-size: 0.74rem; color: var(--ink-2); }
.pv .pos { color: var(--pos); } .pv .neg { color: var(--neg); }
.pv-note { font-size: 0.8rem; color: var(--muted); margin: 10px 2px 0; line-height: 1.5; }
.pv-note i { display: inline-block; width: 12px; height: 3px; border-radius: 2px; vertical-align: middle; margin: 0 3px 0 1px; }

/* weekly rank heatmap */
.heatbar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; margin-bottom: 8px; font-size: 0.8rem; color: var(--muted); }
.heatbar .hkey { display: inline-flex; align-items: center; gap: 6px; }
.heatbar .hkey i { display: inline-block; width: 64px; height: 10px; border-radius: 3px; background: linear-gradient(90deg, var(--neg), var(--surface-2) 50%, var(--accent)); }
.heatbox { overflow-x: auto; border: 1px solid var(--hairline); border-radius: 12px; background: var(--surface); }
table.heat { border-collapse: separate; border-spacing: 2px; width: 100%; min-width: 340px; padding: 6px; }
table.heat th { font-size: 0.74rem; font-weight: 600; color: var(--ink-2); padding: 4px 2px; text-align: center; white-space: nowrap; }
table.heat th.wk, table.heat td.wk { text-align: left; color: var(--muted); font-weight: 500; font-size: 0.72rem; padding-right: 6px; position: sticky; left: 0; background: var(--surface); width: 52px; }
table.heat th.held { color: var(--gold); }
table.heat th.extra { color: var(--muted); font-style: italic; }
table.heat td.c { text-align: center; font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; font-variant-numeric: tabular-nums; font-size: 0.74rem; padding: 4px 2px; border-radius: 4px; cursor: default; min-width: 26px; }
@media (max-width: 520px) { table.heat { border-spacing: 1px; padding: 4px; min-width: 680px; } table.heat th { font-size: 0.66rem; } table.heat td.c { font-size: 0.68rem; padding: 4px 0; } table.heat th.wk, table.heat td.wk { width: 48px; font-size: 0.66rem; padding-right: 3px; } table.heat tr.sum td { font-size: 0.64rem; } table.heat tr.sum td.wk { white-space: normal; line-height: 1.2; } table.heat th.ud, table.heat td.ud { width: 70px; padding-left: 4px; } }
table.heat td.c.px { font-size: 0.62rem; letter-spacing: -0.02em; }
table.heat td.c:focus-visible { outline: 2px solid var(--gold); outline-offset: 1px; }
table.heat tr.sum td { font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; font-variant-numeric: tabular-nums; font-size: 0.74rem; text-align: center; color: var(--ink-2); padding-top: 6px; border-top: 1px solid var(--hairline); }
table.heat tr.sum td.wk { font-family: inherit; }
table.heat th.ud, table.heat td.ud { width: 104px; padding-left: 8px; }
.udrow { display: flex; align-items: center; gap: 6px; }
.udbar { flex: 1; display: flex; height: 12px; border-radius: 3px; overflow: hidden; background: var(--surface-2); }
.udbar span { display: block; height: 100%; }
.udbar .u { background: var(--accent); } .udbar .d { background: var(--neg); }
.udnum { font-size: 0.68rem; color: var(--ink-2); font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; font-variant-numeric: tabular-nums; white-space: nowrap; width: 2.6em; text-align: right; }
.udtrend { margin-top: 8px; border: 1px solid var(--hairline); border-radius: 12px; background: var(--surface); padding: 8px 10px 4px; }
.udtrend svg { display: block; width: 100%; height: auto; }
.udtrend .t { font-size: 11px; fill: var(--muted); font-family: ui-monospace, "SF Mono", Menlo, Consolas, monospace; }
.udtrend .cap { font-size: 0.74rem; color: var(--muted); display: flex; flex-wrap: wrap; gap: 4px 14px; align-items: center; }
.udtrend .cap i { display: inline-block; width: 14px; height: 3px; border-radius: 2px; vertical-align: middle; margin-right: 5px; }
.heatnote { font-size: 0.8rem; color: var(--muted); margin: 8px 2px 0; min-height: 1.3em; }
.tablebox { position: relative; overflow-x: auto; border: 1px solid var(--hairline); border-radius: 12px; background: var(--surface); }
table { border-collapse: collapse; width: 100%; font-size: 0.84rem; }
th, td { padding: 8px 10px; text-align: right; border-bottom: 1px solid var(--hairline); white-space: nowrap; }
th:first-child, td:first-child, th.l, td.l { text-align: left; }
th { font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); font-weight: 600; background: var(--surface); }
th button { font: inherit; color: inherit; background: none; border: 0; padding: 0; cursor: pointer; text-transform: inherit; letter-spacing: inherit; }
th button[data-dir]::after { content: attr(data-dir); margin-left: 4px; }
tr.held td { background: color-mix(in srgb, var(--gold) 9%, transparent); }
td .sub { display: block; color: var(--muted); font-size: 0.72rem; max-width: 210px; overflow: hidden; text-overflow: ellipsis; }
tbody tr:last-child td { border-bottom: 0; }
@media (max-width: 640px) { .hide-sm { display: none; } }
.more { display: block; margin: 12px auto 0; font: inherit; font-size: 0.82rem; color: var(--accent); background: none; border: 1px solid var(--hairline); border-radius: 999px; padding: 7px 16px; cursor: pointer; }
/* plan */
.plan { display: grid; grid-template-columns: 1.25fr 1fr; gap: 12px; }
.plan > * { min-width: 0; }
@media (max-width: 520px) { .alloc .nm2 { display: none; } .alloc td { padding: 7px 2px; } }
@media (max-width: 900px) { .plan { grid-template-columns: 1fr; } }
.plan-controls { display: flex; flex-wrap: wrap; gap: 10px 16px; align-items: center; margin-bottom: 10px; }
.plan-controls .seg { flex-wrap: wrap; border-radius: 14px; }
.plan-controls .seg button { white-space: nowrap; }
.plan-controls label { font-size: 0.8rem; color: var(--ink-2); display: inline-flex; align-items: center; gap: 8px; }
.money-in { display: inline-flex; align-items: center; border: 1px solid var(--hairline); border-radius: 8px; background: var(--surface-2); padding: 0 8px; }
.money-in span { color: var(--muted); }
.money-in input { font: 600 0.95rem ui-monospace, monospace; width: 110px; border: 0; background: transparent; color: var(--ink); padding: 6px 4px; outline: none; }
.money-in:focus-within { border-color: var(--accent); }
.mlist { margin: 6px 0 0; font-size: 0.8rem; color: var(--ink-2); }
.mlist b { font-family: ui-monospace, monospace; }
.alloc { width: 100%; border-collapse: collapse; font-size: 0.86rem; table-layout: fixed; }
.alloc td:nth-child(2) { width: 86px; } .alloc td:nth-child(3) { width: 72px; }
.alloc td:first-child { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.alloc tr.borrow td:first-child { white-space: normal; }
@media (max-width: 520px) { .alloc td:first-child { white-space: normal; line-height: 1.7; } }
.alloc td { padding: 7px 4px; border-bottom: 1px solid var(--hairline); }
.alloc td.r .muted { display: block; font-size: 0.74rem; }   /* the share under the dollars: side by side they ran into the shares column */
.alloc td.r { text-align: right; font-family: ui-monospace, monospace; font-variant-numeric: tabular-nums; }
.alloc tr.sum td { font-weight: 600; border-bottom: 0; }
.alloc tr.borrow td { color: var(--muted); }
.alloc .sw { display: inline-block; width: 8px; height: 8px; border-radius: 2px; margin-right: 8px; background: var(--c); }
.plan-stats { display: flex; flex-wrap: wrap; gap: 6px 18px; margin-top: 10px; font-size: 0.8rem; color: var(--ink-2); }
.plan-stats b { font-family: ui-monospace, monospace; }
.assets { list-style: none; margin: 6px 0 0; padding: 0; }
.assets li { display: grid; grid-template-columns: 52px 1fr 70px; align-items: center; gap: 8px; padding: 6px 0; border-bottom: 1px solid var(--hairline); font-size: 0.84rem; }
.assets li:last-child { border-bottom: 0; }
.assets li.pick { font-weight: 600; }
.assets li.pick .atk::after { content: ' ★'; color: var(--gold); }
.abar { height: 6px; border-radius: 3px; background: var(--surface-2); position: relative; overflow: hidden; }
.abar i { position: absolute; top: 0; bottom: 0; left: 50%; background: var(--c); border-radius: 3px; }
.assets .num { text-align: right; }
.note { font-size: 0.78rem; color: var(--muted); margin: 8px 0 0; }
.optcheck { margin-top: 12px; }
/* date range */
.range { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 14px; margin: 0 0 10px; font-size: 0.8rem; color: var(--ink-2); }
.range label { display: inline-flex; align-items: center; gap: 6px; }
.range select { font: inherit; font-size: 0.82rem; color: var(--ink); background: var(--surface-2); border: 1px solid var(--hairline); border-radius: 8px; padding: 4px 8px; }
.range input[type="date"] { font: inherit; font-size: 0.82rem; color: var(--ink); background: var(--surface-2); border: 1px solid var(--hairline); border-radius: 8px; padding: 4px 8px; color-scheme: inherit; }
/* your calls (human model) */
.choices { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin: 10px 0; }
.choice { text-align: left; font: inherit; border: 1px solid var(--hairline); background: var(--surface-2); color: var(--ink); border-radius: 10px; padding: 9px 11px; cursor: pointer; }
.choice b { display: block; font-size: 0.88rem; }
.choice span { font-size: 0.74rem; color: var(--muted); }
.choice[aria-checked="true"] { border-color: var(--gold); box-shadow: inset 0 0 0 1px var(--gold); }
.choice:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.custom { display: flex; gap: 8px 14px; flex-wrap: wrap; align-items: center; font-size: 0.82rem; color: var(--ink-2); margin-bottom: 10px; }
.custom input { width: 58px; font: 600 0.9rem ui-monospace, monospace; border: 1px solid var(--hairline); border-radius: 8px; background: var(--surface-2); color: var(--ink); padding: 5px 6px; text-align: right; }
.custom b { font-family: ui-monospace, monospace; }
.picks { margin: 2px 0 10px; }
.picks .ph { font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); margin: 0 0 4px; }
.pk { display: grid; grid-template-columns: 1fr auto; align-items: center; gap: 8px; padding: 5px 0; border-bottom: 1px solid var(--hairline); font-size: 0.84rem; }
.pk:last-child { border-bottom: 0; }
.pk select { font: inherit; font-size: 0.8rem; color: var(--ink); background: var(--surface-2); border: 1px solid var(--hairline); border-radius: 8px; padding: 4px 6px; max-width: 190px; }
.pk.changed select { border-color: var(--gold); }
#call-note { width: 100%; min-height: 52px; font: inherit; font-size: 0.84rem; border: 1px solid var(--hairline); border-radius: 8px; background: var(--surface-2); color: var(--ink); padding: 8px 10px; resize: vertical; }
.call-actions { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin-top: 8px; }
.btn { font: inherit; font-size: 0.85rem; font-weight: 600; background: var(--ink); color: var(--bg); border: 0; border-radius: 999px; padding: 7px 16px; cursor: pointer; }
.submitbar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; padding: 10px 12px; border: 1px solid var(--gold); border-radius: 10px; background: color-mix(in srgb, var(--gold) 10%, transparent); font-size: 0.84rem; }
.submitbar .btn { text-decoration: none; }
.submitbar[hidden] { display: none; }
.btn.ghost { background: transparent; color: var(--ink); border: 1px solid var(--hairline); }
.linkbtn { background: none; border: 0; padding: 0; color: var(--accent); cursor: pointer; font: inherit; font-size: 0.8rem; }
.linkbtn input { display: none; }
#call-status { font-size: 0.8rem; color: var(--ink-2); }
#trk-card { margin-top: 28px; }
#trk-card .btn { text-decoration: none; display: inline-block; }
#y2-mv-mix { width: 100%; font: 0.9rem ui-monospace, monospace; border: 1px solid var(--hairline); border-radius: 8px; background: var(--surface-2); color: var(--ink); padding: 8px 10px; margin: 4px 0 8px; box-sizing: border-box; }
#pp-chart svg { width: 100%; height: auto; display: block; }
.rc { display: flex; align-items: flex-start; } .rc svg { display: block; flex: none; }
.rc-scroll { flex: 1 1 0; min-width: 0; overflow-x: auto; overflow-y: hidden; -webkit-overflow-scrolling: touch; }
.rc-scroll svg { cursor: crosshair; } .rc-scroll:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.y2-lab { font-size: 0.8rem; color: var(--muted); }
.y2-read { margin: 8px 0 10px; font-size: 0.82rem; } .y2-read p { margin: 0 0 4px; color: var(--muted); }
.y2-read table { border-collapse: collapse; } .y2-read td, .y2-read th { padding: 2px 0 2px 10px; text-align: right; white-space: nowrap; font-weight: 400; }
.y2-read th { color: var(--muted); font-size: 0.72rem; letter-spacing: 0; text-transform: none; } .y2-read td:first-child, .y2-read th:first-child { text-align: left; padding-left: 0; }
.y2-read i { display: inline-block; width: 10px; height: 4px; border-radius: 2px; margin-right: 6px; vertical-align: middle; }
#y2-log { font-size: 0.82rem; color: var(--ink-2); margin-top: 6px; }
.y2-mv-t { margin-top: 14px; } .y2-mv-row { display: flex; flex-wrap: wrap; gap: 6px 14px; font-size: 0.84rem; color: var(--ink-2); margin: 4px 0 6px; }
.y2-mv-row label { max-width: 100%; } .y2-mv-row select { max-width: 100%; }
.y2-mv-row input, .y2-mv-row select { font: inherit; font-size: 16px; background: var(--surface-2); color: var(--ink); border: 1px solid var(--hairline); border-radius: 8px; padding: 4px 6px; margin-left: 4px; }
.why-note, #mp-in, #mp-name, #mp-pick { width: 100%; font: inherit; font-size: 0.84rem; border: 1px solid var(--hairline); border-radius: 8px; background: var(--surface-2); color: var(--ink); padding: 8px 10px; margin: 4px 0 8px; box-sizing: border-box; }
.why-note { min-height: 52px; resize: vertical; }
#mp-in { font: 0.9rem ui-monospace, monospace; }
.mp-one { border-top: 1px solid var(--hairline); padding-top: 8px; margin-top: 8px; }
.mp-one:first-child { border-top: 0; margin-top: 0; padding-top: 0; }
.mp-one svg { width: 100%; height: auto; display: block; }
.tbl-wrap { overflow-x: auto; }
table.mylog { width: 100%; border-collapse: collapse; font-size: 0.82rem; }
table.mylog th, table.mylog td { text-align: left; padding: 5px 8px; border-bottom: 1px solid var(--hairline); vertical-align: top; }
table.mylog td.why { color: var(--ink-2); min-width: 14em; }
table.mylog td.num { white-space: nowrap; }
@media (max-width: 640px) {
  table.mylog thead { display: none; }
  table.mylog tr { display: block; border-bottom: 1px solid var(--hairline); padding: 6px 0; }
  table.mylog td { display: block; border: 0; padding: 2px 0; }
  table.mylog td::before { content: attr(data-l); color: var(--muted); font-size: 0.72rem; text-transform: uppercase; letter-spacing: 0.04em; margin-right: 6px; }
  table.mylog td.why { min-width: 0; }
}
#sync-token { flex: 1 1 180px; min-width: 0; font: 0.84rem ui-monospace, monospace; border: 1px solid var(--hairline); border-radius: 8px; background: var(--surface-2); color: var(--ink); padding: 6px 8px; }
.sync code { font-size: 0.74rem; }
.rec-tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(96px, 1fr)); gap: 8px; margin: 8px 0 10px; }
.rec-tile { background: var(--surface-2); border-radius: 10px; padding: 8px 10px; }
.rec-tile .k { font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); display: flex; align-items: center; gap: 6px; }
.rec-tile .k i { width: 12px; height: 3px; border-radius: 2px; background: var(--c); display: inline-block; }
.rec-tile .v { font: 600 1.15rem ui-monospace, monospace; }
.rec-tile .d { font-size: 0.72rem; color: var(--muted); }
.wk { width: 100%; border-collapse: collapse; font-size: 0.8rem; margin-top: 8px; table-layout: fixed; }
.wk th:first-child { width: 62px; } .wk th.r { width: 64px; }
.wk td { overflow-wrap: anywhere; }
.wk th { text-align: left; font-weight: 600; color: var(--muted); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.04em; padding: 4px; border-bottom: 1px solid var(--hairline); }
.wk td { padding: 6px 4px; border-bottom: 1px solid var(--hairline); text-align: left; }
.wk td.r, .wk th.r { text-align: right; font-family: ui-monospace, monospace; }
.wk .note-i { color: var(--muted); font-size: 0.74rem; display: block; }
@media (max-width: 520px) { .years .y-strategy { display: none; } .wk .hide-xs { display: none; } .rec-tiles { gap: 6px; grid-template-columns: repeat(auto-fit, minmax(96px, 1fr)); } .rec-tile .v { font-size: 1rem; } }
footer { margin-top: 36px; padding-top: 16px; border-top: 1px solid var(--hairline); color: var(--muted); font-size: 0.8rem; }
footer li { margin-bottom: 6px; }
.y2-ctl { display: flex; flex-direction: column; gap: 8px; margin: 6px 0 10px; }
.y2-rng, .y2-lines { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
.y2-ctl button, #y2-fit { font: inherit; font-size: 0.8rem; padding: 4px 10px; border-radius: 999px; border: 1px solid var(--hairline); background: transparent; color: var(--muted); cursor: pointer; }
.y2-ctl button.on, #y2-fit { color: var(--ink); border-color: var(--ink); }
.y2-lines button i { display: inline-block; width: 10px; height: 4px; border-radius: 2px; margin-right: 6px; vertical-align: middle; }
.y2-lines button:not(.on) i { opacity: 0.3; }
.y2-rng label { font-size: 0.8rem; color: var(--muted); display: inline-flex; align-items: center; gap: 4px; max-width: 100%; }
.y2-rng input[type=date] { font: inherit; font-size: 0.8rem; max-width: 9.5rem; }
.refresh-bar { margin: 20px 0 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: center; gap: 10px; text-align: center; }
.refresh-bar .note { margin: 0; }
.refresh-bar a.btn { text-decoration: none; display: inline-block; }
.refresh-help { text-align: center; max-width: 62ch; margin: 0 auto 12px; }
.wr { margin: 14px 0; border-left: 4px solid var(--hairline); }
.wr.differ { border-left-color: var(--neg); }
.wr.haven { border-left-color: var(--accent); }
.wr .wr-status { font-weight: 600; font-size: 1rem; margin: 2px 0 8px; }
.wr.differ .wr-status { color: var(--neg); }
.wr ul { list-style: none; margin: 4px 0 8px; padding: 0; }
.wr li { margin: 3px 0; padding-left: 22px; position: relative; font-size: 0.9rem; }
.wr li::before { position: absolute; left: 0; width: 18px; text-align: center; font-weight: 700; }
.wr li.y::before { content: "\2713"; color: var(--neg); }
.wr li.n::before { content: "\2013"; color: var(--muted); }
.wr li.w::before { content: "!"; color: var(--neg); }
.wr li.i::before { content: "\2022"; color: var(--muted); }
.wr li.w { color: var(--ink); font-weight: 600; }
.wr .wr-h { font-size: 0.78rem; text-transform: uppercase; letter-spacing: .06em; color: var(--muted); margin-top: 10px; }
.wr .note { color: var(--muted); font-size: 0.8rem; margin: 6px 0 0; }
</style>

<div class="masthead"><div class="masthead-inner">
  <div class="nav"><a href="index.html">← Market Tape Ledger</a><span class="nav-r"><a class="bt add" href="__ADD_URL__" target="_blank" rel="noopener" title="Add your own news to the market events page">＋ Add news</a><a class="bt" href="stress.html" title="Market stress, dominoes, news and speculator crowding (information only)">Stress →</a><a class="bt" href="forward.html" title="Fixed guesses about what comes next (the news, analysts' estimates), scored only afterwards (information only)">Forward tests →</a><a class="bt" href="events.html">Events →</a><a class="bt" href="backtest.html">Backtests →</a></span></div>
  <p class="eyebrow">NIBII · Momentum</p>
  <div class="top"><h1>Top 5 Strongest</h1>
    <button id="theme-toggle" class="theme-toggle" type="button" aria-label="Toggle dark/light theme">
      <svg id="icon-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"></circle><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"></path></svg>
      <svg id="icon-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" hidden><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z"></path></svg>
    </button></div>
  <p class="subtitle">At each week’s last close (usually Friday), rank the S&amp;P 500 by 6-month performance (skipping the latest month), hold the
    5 strongest that beat SPY, and keep each while it stays in the top 10. Trade at the next session (usually Monday), 3:30–4:00 pm ET.</p>
  <div class="meta" id="meta"></div>
</div></div>

<div class="wrap">
  <nav class="tabbar" id="tabbar" aria-label="Page tabs" hidden><button type="button" data-tab="today">Today</button><button type="button" data-tab="plan">Plan</button><button type="button" data-tab="market">Market</button><button type="button" data-tab="research">Research</button><button type="button" data-tab="mine">Mine</button></nav>
  <i class="tabmark" data-tab="today"></i>
  <div class="mine" id="mine" hidden></div>
  <div class="banner" id="banner"></div>
__STORY__
__MKTCAL__
  <i class="tabmark" data-tab="market"></i>
__CHANNELS__
  <i id="hl-market" hidden></i>
__DROPODDS__

  <i class="tabmark" data-tab="today"></i>
  <p class="section-label" id="plan-hold-label">Holdings: the default plan <span class="hint" id="plan-hold-hint"></span></p>
  <div class="holdings" id="plan-holdings"></div>
  <i class="tabmark" data-tab="plan"></i>
  <p class="section-label">Reference list: plain top 5 <span class="hint" id="hold-hint"></span></p>
  <div class="holdings" id="holdings"></div>
  <div class="card optcheck" id="optcheck" hidden></div>
  <div class="card swpanel" id="swpanel" hidden></div>
  <i class="tabmark" data-tab="research"></i>
__WATCHRULE__

__SECRSI__
__CROSSWATCH__
  <i class="tabmark" data-tab="market"></i>
__RECENT__
__NEWSFWD__
__DOMINOES__
__CROWDING__
__FLOWBOX__
__CLOCK__
__EVENTS__
  <i class="tabmark" data-tab="plan"></i>
  <p class="section-label">Your plan <span class="hint" id="plan-hint"></span></p>
  <div class="plan">
    <div class="card">
      <div class="plan-controls">
        <label>Account <span class="money-in"><span>$</span><input id="acct" type="text" inputmode="numeric" value="10,000" aria-label="Account size in dollars"></span></label>
        <label>Mix <span class="seg" id="mix-seg"></span></label>
      </div>
      <table class="alloc" id="alloc"></table>
      <div class="plan-stats" id="plan-stats"></div>
      <p class="note" id="auto-note"></p>
    </div>
    <div class="card">
      <p class="chart-title">The sleeve this week</p>
      <p class="chart-sub" id="sleeve-sub"></p>
      <ul class="assets" id="assets"></ul>
      <p class="note" id="sleeve-note"></p>
    </div>
  </div>

  <div id="monthly-wrap" hidden>
  <p class="section-label">Monthly plan <span class="hint">tracked alongside the weekly plans · decided at the last close of each month, traded the next session</span></p>
  <div class="plan" id="monthly"></div>
  </div>

  <i class="tabmark" data-tab="mine"></i>
  <p class="section-label">Your calls <span class="hint">the human model · you decide each week · saved in this browser</span></p>
  <div class="plan">
    <div class="card">
      <p class="chart-title" id="call-title">Your call</p>
      <p class="chart-sub" id="call-sub"></p>
      <div class="choices" id="choices" role="radiogroup" aria-label="Your call for the week"></div>
      <div class="custom" id="custom" hidden>
        <label>Stocks <input id="cu-s" type="number" min="0" max="100" step="5" value="70">%</label>
        <label>Sleeve <input id="cu-v" type="number" min="0" max="100" step="5" value="20">%</label>
        <span>Cash <b id="cu-c">10</b>%</span>
      </div>
      <div class="picks" id="picks"></div>
      <textarea id="call-note" placeholder="Why? (optional — e.g. earnings week, Fed meeting, charts look heavy)"></textarea>
      <div class="call-actions"><button type="button" class="btn" id="call-save">Save my call</button>
        <button type="button" class="linkbtn" id="call-clear" hidden>Remove this week’s call</button><span id="call-status" role="status"></span></div>
      <div class="submitbar" id="submitbar" hidden><span id="submit-msg"></span>
        <a class="btn" id="call-submit" target="_blank" rel="noopener">Submit to repo ↗</a></div>
      <p class="note">Saved calls stay in this browser until you <b>Submit to repo</b>: it opens a filled-in GitHub issue — tap <b>Create</b> and the repo records your calls within a minute and closes it. No token needed; only issues from your GitHub account are accepted.</p>
      <p class="note">A call carries forward until you change it.
        <button type="button" class="linkbtn" id="call-export">Back up</button> ·
        <label class="linkbtn">restore<input type="file" id="call-import" accept="application/json"></label></p>
      <div class="sync" hidden>
        <p class="note" style="margin-top:6px"><span id="sync-status"></span> <button type="button" class="linkbtn" id="sync-toggle"></button></p>
        <div id="sync-panel" hidden>
          <p class="note">Your calls are saved to <code>docs/my_calls.json</code> in the NIBII repo, so every device sees them. To save from this device, paste a GitHub
            <a href="https://github.com/settings/personal-access-tokens/new" target="_blank" rel="noopener">fine-grained token</a> limited to <b>danreed001-droid/NIBII</b> with
            <b>Contents: Read and write</b>. It is kept only in this browser. Devices without a token still read your calls (view only).
            Notes you write are visible to anyone who can see the repo.</p>
          <div class="call-actions"><input type="password" id="sync-token" placeholder="github_pat_…" autocomplete="off" aria-label="GitHub token">
            <button type="button" class="btn" id="sync-save">Connect</button><button type="button" class="linkbtn" id="sync-off">Disconnect this device</button></div>
        </div>
      </div>
    </div>
    <div class="card">
      <p class="chart-title">Your record</p>
      <p class="chart-sub">Your calls vs following Auto or Steps over the same weeks</p>
      <div class="range" id="rec-range" hidden><label>From <input type="date" id="rr-from"></label><label>To <input type="date" id="rr-to"></label>
        <button type="button" class="linkbtn" id="rr-all">All</button></div>
      <div id="rec"></div>
    </div>
  </div>

  <p class="section-label">Your record <span class="hint">what you actually did · since Oct 14, 2026</span></p>
  <div class="plan">
    <div class="card" id="myrecord">
      <p class="chart-title">Your actual moves</p>
      <div id="y2-now"></div>
      <div class="call-actions y2-mv-quick"><button type="button" class="btn" id="y2-mv-plan" hidden>I followed the plan</button><span class="note" id="y2-mv-plan-what"></span></div>
      <div class="y2-mv-row"><label>On <input type="date" id="y2-mv-date"></label><label>I moved to <select id="y2-mv-to">
        <option value="cash">cash</option><option value="GLD">gold (GLD)</option><option value="TLT">bonds (TLT)</option>
        <option value="DBMF">managed futures (DBMF)</option><option value="mix">a mix: stocks, bonds, gold… (type it below)</option></select></label></div>
      <input id="y2-mv-mix" type="text" autocomplete="off" autocapitalize="characters" spellcheck="false" hidden placeholder="e.g. MRNA 40, TLT 30, GLD 20, MU 10" aria-label="Your mix: tickers and the share of the account in each">
      <textarea id="y2-mv-note" class="why-note" maxlength="300" placeholder="Why? (optional, e.g. sold everything Friday before the weekend)"></textarea>
      <div class="call-actions"><a class="btn" id="y2-mv-submit" target="_blank" rel="noopener">Save move ↗</a><span id="y2-mv-status" role="status"></span></div>
      <p class="note">Log what you actually did. A move counts from the close of the day you give: you trade on the day itself, unlike the plan, which trades at the next close. For a split, pick <b>a mix</b> and type each ticker with its share, e.g. <i>TLT 50, MRNA 50</i> (bought at that close and left to drift). Your record holds what you moved into from each move on.</p>
    </div>
    <div class="card">
      <p class="chart-title">Your record</p>
      <p class="chart-sub" id="y2-csub">$100 from Oct 14, 2026: you vs the default plan, SPY and QQQ (Nasdaq-100)</p>
      <div class="y2-ctl" id="y2-ctl" hidden>
        <div class="y2-rng" role="group" aria-label="Date range"><button type="button" data-r="7">1W</button><button type="button" data-r="30">1M</button><button type="button" data-r="91">3M</button><button type="button" data-r="all">All</button>
          <label>From <input type="date" id="y2-from"></label><label>To <input type="date" id="y2-to"></label></div>
        <div class="y2-rng" role="group" aria-label="One point for each"><span class="y2-lab">View</span><button type="button" data-u="d">Daily</button><button type="button" data-u="w">Weekly</button><button type="button" data-u="m">Monthly</button></div>
        <div class="y2-lines" id="y2-lines" role="group" aria-label="Lines to show"></div>
      </div>
      <div id="y2-chart"></div>
      <div id="y2-read" class="y2-read" aria-live="polite"></div>
      <div id="y2-log"></div>
    </div>
  </div>

  <p class="section-label">My plans <span class="hint">your own named stock lists, each on the default plan’s timing, with your reasons</span></p>
  <div class="plan">
    <div class="card" id="myplans">
      <p class="chart-title">Make or change a plan</p>
      <label class="note" for="mp-pick">Plan</label>
      <select id="mp-pick"></select>
      <input id="mp-name" type="text" maxlength="30" autocomplete="off" placeholder="Name of the new plan, e.g. Tech rebound">
      <label class="note" for="mp-in">Its stocks (up to 10 tickers, commas or spaces)</label>
      <input id="mp-in" type="text" autocomplete="off" autocapitalize="characters" spellcheck="false" placeholder="NVDA, AVGO, MU">
      <textarea id="mp-note" class="why-note" maxlength="300" placeholder="Why? (e.g. semis held their lows while the plan sold them; I expect a rebound into earnings)"></textarea>
      <div class="call-actions"><a class="btn" id="mp-submit" target="_blank" rel="noopener">Save to repo ↗</a><span id="mp-status" role="status"></span></div>
      <p class="note">Each plan holds its stocks in equal weights from the next close after you save, in gold, bonds or cash whenever the default plan is, and back in its stocks when the plan is. Save a new list for a plan whenever you change your mind; each list keeps your reason. Up to 10 plans.</p>
    </div>
    <div class="card">
      <p class="chart-title">My plans record</p>
      <p class="chart-sub">$100 from each plan’s first list, next to the default plan and SPY over the same time</p>
      <div id="mp-list"></div>
    </div>
  </div>

  <p class="section-label">Your plans and why <span class="hint">every call and list you’ve made, with your reason and how it went</span></p>
  <div class="card" id="mylog"><div class="tbl-wrap"><table class="mylog"><thead><tr><th>Date</th><th>Plan</th><th>What</th><th>Why</th><th>Since then</th></tr></thead><tbody id="mylog-body"></tbody></table></div><p class="note" id="mylog-note"></p></div>

  <i class="tabmark" data-tab="plan"></i>
  <p class="section-label">Paper record <span class="hint">the default plan, frozen and logged every evening · since Oct 14, 2026</span></p>
  <div class="plan">
    <div class="card" id="paper">
      <p class="chart-title">Paper record: the default plan</p>
      <p class="chart-sub" id="pp-sub">Starts Oct 14, 2026</p>
      <div id="pp-now"></div>
      <div id="pp-chart"></div>
      <p class="note">Each evening after the close, the decision for the next close is logged with the time and a fingerprint of the rule code, and never edited. It fills at the next close with 0.15% per side, like the backtest. Every run also replays each logged day on fresh data and code, and lists any difference.</p>
    </div>
    <div class="card">
      <p class="chart-title">What the backtest says to expect</p>
      <p class="chart-sub">Every 3-, 6- and 12-month window of the default plan on this page’s universe, 2000–2026: return, share of windows ahead of SPY, and the typical worst drop inside a window</p>
      <div class="tablebox" style="border:0;background:none;overflow-x:auto"><table class="years" id="pp-bands"></table></div>
      <div id="pp-log"></div>
    </div>
  </div>

  <p class="section-label">Track record <span class="hint" id="range-hint">$100 in the rule vs buying and holding</span></p>
  <div class="range" id="range">
    <label>Years <select id="ry-from" aria-label="From year"></select></label><label>to <select id="ry-to" aria-label="To year"></select></label>
    <span class="seg" id="r-pre"><button type="button" data-r="ytd">YTD</button><button type="button" data-r="1y">1Y</button><button type="button" data-r="3y">3Y</button><button type="button" data-r="5y">5Y</button><button type="button" data-r="10y">10Y</button><button type="button" data-r="all">All</button></span>
    <span class="seg" id="r-tax"><button type="button" data-t="0" aria-pressed="true">Before tax</button><button type="button" data-t="1" aria-pressed="false">After 37% tax</button></span>
    <label>From <input type="date" id="r-from"></label><label>To <input type="date" id="r-to"></label>
  </div>
  <div class="stats" id="stats"></div>
  <div class="two" style="margin-top:12px">
    <div class="card">
      <div class="chart-head"><div><p class="chart-title">Growth of $100</p><p class="chart-sub" id="growth-sub">The thick line is the default plan, <b>Boost + rotation</b>. The other lines are alternative mixes to compare it with.</p></div>
        <span class="seg" id="scale-seg"><button type="button" data-v="log">Log</button><button type="button" data-v="linear">Linear</button></span></div>
      <div class="legend" id="legend"></div>
      <div class="chart" id="growth"></div>
    </div>
    <div class="card">
      <p class="chart-title">Year by year</p><p class="chart-sub" id="ytd-note"></p>
      <div class="tablebox" style="border:0;background:none"><table class="years" id="years"></table></div>
    </div>
  </div>

__PLANCHART__
  <i class="tabmark" data-tab="market"></i>
__WALLST__
__FITNESS__
__WORLD__
  <i class="tabmark" data-tab="plan"></i>
  <div class="two" style="margin-top:0">
    <div>
      <p class="section-label">On deck <span class="hint">ranks 6–20 · climbing ▲ / slipping ▼ vs last week · tap one to open its swing chart below it</span></p>
      <div class="deck" id="deck"></div>
      <div class="card swpanel" id="swpanel2" hidden></div>
    </div>
    <div>
      <p class="section-label">Recent trades</p>
      <div class="card" style="padding:4px 14px"><ul class="timeline" id="trades"></ul></div>
    </div>
  </div>

  <i class="tabmark" data-tab="market"></i>
__OVLIB__
  <p class="section-label"><span><span id="heat-title">Top 15</span>, week by week</span> <span class="hint" id="heat-hint"></span></p>
  <div class="heatbar" id="heat-bar">
    <span class="seg" role="group" aria-label="Show in each cell">
      <button type="button" id="heat-rank" data-v="rank" aria-pressed="true">Week rank</button>
      <button type="button" id="heat-pct" data-v="pct" aria-pressed="false">% change</button>
      <button type="button" id="heat-price" data-v="price" aria-pressed="false">Price</button>
    </span>
    <span class="seg" role="group" aria-label="Color cells by">
      <button type="button" id="heat-size" data-c="size" aria-pressed="true">Color: size of move</button>
      <button type="button" id="heat-norm" data-c="norm" aria-pressed="false">vs its normal week</button>
      <button type="button" id="heat-pricec" data-c="price" aria-pressed="false">Price level</button>
    </span>
    <span class="hkey"><span>down</span><i></i><span>up</span><span id="heat-scale"></span></span>
  </div>
  <div id="heat-ov"></div>
  <div class="heatbox"><table class="heat" id="heat"></table></div>
  <div class="udtrend" id="heat-trend" aria-label="Share of stocks up over time"></div>
  <p class="heatnote" id="heat-note">Hover or tap a cell for details. On a phone, swipe the table sideways.</p>

  <p class="section-label"><span><span id="dheat-title">Top 30 + large caps</span>, day by day</span> <span class="hint" id="dheat-hint"></span></p>
  <div class="heatbar" id="dheat-bar">
    <span class="seg" role="group" aria-label="Show in each cell">
      <button type="button" id="dheat-rank" data-v="rank" aria-pressed="true">Day rank</button>
      <button type="button" id="dheat-pct" data-v="pct" aria-pressed="false">% change</button>
      <button type="button" id="dheat-price" data-v="price" aria-pressed="false">Price</button>
    </span>
    <span class="seg" role="group" aria-label="Color cells by">
      <button type="button" id="dheat-size" data-c="size" aria-pressed="true">Color: size of move</button>
      <button type="button" id="dheat-norm" data-c="norm" aria-pressed="false">vs its normal day</button>
      <button type="button" id="dheat-pricec" data-c="price" aria-pressed="false">Price level</button>
    </span>
    <span class="hkey"><span>down</span><i></i><span>up</span><span id="dheat-scale"></span></span>
  </div>
  <div class="heatbox"><table class="heat" id="dheat"></table></div>
  <div class="udtrend" id="dheat-trend" aria-label="Share of stocks up over time"></div>
  <p class="heatnote" id="dheat-note">Hover or tap a cell for details. On a phone, swipe the table sideways.</p>

  <i class="tabmark" data-tab="research"></i>
  <p class="section-label">Price, volume and time in 3D <span class="hint" id="pv-hint">last 6 months, daily · drag to rotate</span></p>
  <div class="pv" id="pv">
    <div class="pv-bar">
      <div class="pv-group" role="group" aria-label="Top 10 picks" id="pv-top"><span>Top 10</span></div>
      <div class="pv-group" role="group" aria-label="Other tickers" id="pv-oth"><span>Others</span></div>
    </div>
    <div class="pv-bar">
      <div class="pv-group" role="group" aria-label="Volume shape" id="pv-shape"><span>Volume as</span>
        <button type="button" data-shape="poles" aria-pressed="true">Poles</button>
        <button type="button" data-shape="wall" aria-pressed="false">Wall</button></div>
      <div class="pv-group" role="group" aria-label="View" id="pv-views"><span>View</span>
        <button type="button" data-view="3d" aria-pressed="true">3D</button>
        <button type="button" data-view="top" aria-pressed="false">From above: price</button>
        <button type="button" data-view="front" aria-pressed="false">Front: volume over time</button>
        <button type="button" data-view="side" aria-pressed="false">Side: volume by price</button>
        <button type="button" id="pv-spin" aria-pressed="false">Spin</button></div>
    </div>
    <div class="pv-stage">
      <div class="pv-plot" id="pv-plot" role="img" aria-label="3D chart of daily price and volume"></div>
      <div class="pv-wait" id="pv-wait">Loading the 3D chart…</div>
      <div class="pv-hint">Drag to rotate · scroll or pinch to zoom · hover a point for the day</div>
    </div>
    <div class="pv-stats" id="pv-stats"></div>
    <p class="pv-note">x = time, y = price, z = volume (millions of shares). The grey line on the floor is the price chart; each day stands on it as a pole as tall as that day's volume:
      <i style="background:var(--pos)"></i>green = closed up, <i style="background:var(--neg)"></i>red = closed down. <b>Wall</b> joins the poles into one surface.
      <b>From above</b> = a price chart, <b>Front</b> = volume over time, <b>Side</b> = volume by price level. Gold-edged = held now; the small number is the current rank.</p>
  </div>

  <i class="tabmark" data-tab="market"></i>
__GROWTH__
  <p class="section-label">Top 100 ranking <span class="hint">trend = weekly / daily swing structure</span></p>
  <div class="filters">
    <input id="q" type="search" placeholder="Search ticker or company" aria-label="Search ticker or company">
    <select id="sector" aria-label="Sector"><option value="">All sectors</option></select>
    <span class="count" id="count"></span>
  </div>
  <div class="tablebox"><table>
    <thead><tr>
      <th><button type="button" data-sort="rank">#</button></th>
      <th class="l"><button type="button" data-sort="t">Stock</button></th>
      <th class="l hide-sm"><button type="button" data-sort="sec">Sector</button></th>
      <th><button type="button" data-sort="score">6-1m</button></th>
      <th><button type="button" data-sort="vsSpy">vs SPY</button></th>
      <th class="hide-sm"><button type="button" data-sort="r1m">1m</button></th>
      <th class="hide-sm"><button type="button" data-sort="r12m">12m</button></th>
      <th><button type="button" data-sort="d1w">Δ 1w</button></th>
      <th class="hide-sm"><button type="button" data-sort="d4w">Δ 4w</button></th>
      <th class="hide-sm"><button type="button" data-sort="offHigh">Off high</button></th>
      <th><button type="button" data-sort="revEps" title="Change in analysts' estimate of this year's earnings over the last 90 days, and how many raised / cut estimates in the last 30 days (information only - the rule does not use it)">Estimates</button></th>
      <th>Trend</th>
    </tr></thead>
    <tbody id="rows"></tbody>
  </table></div>
  <button type="button" class="more" id="more" hidden>Show all 100</button>

  <i class="tabmark" data-tab="research"></i>
__RESEARCH__
  <i class="tabmark" data-tab="plan"></i>
  <div class="card" id="trk-card">
    <p class="chart-title">Refresh the track record</p>
    <p class="note">The growth chart and year table come from the point-in-time backtest, run through <b id="trk-end">its last refresh</b>; after that each line carries on with the daily scan.
      It reruns by itself every 3 months (Jan 5, Apr 5, Jul 5, Oct 5).</p>
    <div class="call-actions"><a class="btn" id="trk-refresh" href="https://github.com/danreed001-droid/NIBII/actions/workflows/track-refresh.yml" target="_blank" rel="noopener">Refresh now ↗</a></div>
    <p class="note">Opens GitHub: tap <b>Run workflow</b>, then the green <b>Run workflow</b> button. It takes about 15 minutes, and the page updates when it finishes.
      If the default plan’s return a year moves more than 3 points, or its worst drop more than 5, it stops without publishing. To publish anyway, run it again with <b>Publish even if the numbers moved a lot</b> ticked.</p>
  </div>

  <i class="tabmark" data-tab="research"></i>
  <div class="card" id="pick-card">
    <p class="chart-title">Any stock: daily candles with weekly candles and volume</p>
    <div class="pkbar"><input id="pk-in" list="pk-list" placeholder="Type a ticker, e.g. NVDA" autocomplete="off" autocapitalize="characters" spellcheck="false" aria-label="Ticker"><datalist id="pk-list"></datalist><button type="button" class="btn" id="pk-go">Show</button>
      <span class="swrng" id="pk-rng" role="group" aria-label="Chart range"></span><label class="wkc"><input type="checkbox" id="pk-wk" checked> Weekly candles (blue up, yellow down)</label></div>
    <p class="chart-sub" id="pk-sub">S&amp;P 500 and Nasdaq-100 stocks, plus SPY, QQQ, RSP, GLD, TLT, IEF, UUP, DBC, BIL and DBMF. The prices load when you pick one.</p>
    <div class="swchart" id="pk-chart"></div>
  </div>

  <i class="tabmark" data-tab="today"></i>
__ISSUES__
  <i class="tabmark" data-tab="all"></i>
  <footer><ul>
    <li><b>The rule.</b> Score = return from 6 months ago to 1 month ago. Each Friday close: a stock must beat SPY's score to qualify; buy the top 5 in equal weight; a holding stays while it ranks in the top 10, otherwise it is replaced by the best-ranked stock not held. Trades are placed the following Monday in the last 30 minutes before the close (the track record uses Monday's closing prices; trading at Monday's open did about 3% a year worse in testing). Mon–Thu the banner previews what Friday's signal would be if it were today.</li>
    <li><b>Fair test.</b> Picks come from S&amp;P 500 members only, each counted only while it was in the index (the real daily member lists, 1996 on). Former members are priced where data exists, from Tiingo when Yahoo no longer carries them: 56% of members in 2000, 82% in 2010 and 97% since 2020. Most of the rest went bankrupt or were bought out before 2010, so the early years are still somewhat flattered; results from 2010 on rest on nearly complete data. Small caps are deliberately excluded: adding the Russell 2000 cut the result to about +509% with a −73% drawdown.</li>
    <li><b>Risk.</b> Five stocks is concentrated: in the backtest since 2000 the stocks alone, never stepping aside, fell as much as <span id="risk-dd">−85%</span>, and the default plan, with its moves into gold and bonds, <span id="risk-dd-plan">−35%</span>. It trailed QQQ in <span id="trail-yrs">some years</span>, and a single year's gains can come mostly from one theme. Prices from Yahoo Finance, split-adjusted closes (benchmarks include dividends). A mechanical rule's output, not investment advice.</li>
    <li>Generated by <code>scripts/momentum_scan.py</code> + <code>scripts/render_scanner.py</code> in <a href="https://github.com/danreed001-droid/NIBII">danreed001-droid/NIBII</a> · <span id="gen"></span></li>
  </ul></footer>
  <div class="refresh-bar"><a class="btn" id="run-scanner" href="https://github.com/danreed001-droid/NIBII/actions/workflows/scanner.yml" target="_blank" rel="noopener">▶ Update the report now ↗</a>
    <button type="button" class="btn ghost" id="page-refresh" onclick="var u=location.pathname+'?r='+Date.now()+location.hash;location.replace(u);">↻ Refresh page</button></div>
  <p class="note refresh-help" id="run-st" hidden></p>
  <p class="note refresh-help"><b>Update the report now</b> starts the scan in one tap when your GitHub token is saved in this browser (the box on the holdings card), then reloads this page when it is done (about 10 minutes). Without a token it opens GitHub: tap <b>Run workflow</b>, then the green <b>Run workflow</b> button, and tap <b>Refresh page</b> here when it is done.
    It rebuilds everything on this page from the latest closes. Before the day’s close it uses the previous close, and the day’s decision is only logged after the close, so running it during the day changes nothing in the plan.</p>
</div>
<script>
(function () {   // Update the report now: one tap starts the scan with the GitHub token saved in this browser (the holdings card's); without one the link opens GitHub
  var b = document.getElementById('run-scanner'), st = document.getElementById('run-st'), busy = false;
  var WF = 'https://api.github.com/repos/danreed001-droid/NIBII/actions/workflows/scanner.yml/';
  if (!b || !st) return;
  function tok() { try { return localStorage.getItem('nibii-gh-token') || ''; } catch (e) { return ''; } }
  function say(h) { st.innerHTML = h; st.hidden = false; }
  var gh = ' <a href="' + b.href + '" target="_blank" rel="noopener">Start it on GitHub ↗</a>';
  if (tok()) b.textContent = '▶ Update the report now';
  b.addEventListener('click', function (ev) {
    var tk = tok();
    if (!tk) return;   // no token: the link opens GitHub
    ev.preventDefault();
    if (busy) return;
    busy = true;
    var t0 = Date.now(), H = { Authorization: 'Bearer ' + tk, Accept: 'application/vnd.github+json' };
    say('Starting the scan…');
    fetch(WF + 'dispatches', { method: 'POST', headers: { Authorization: H.Authorization, Accept: H.Accept, 'Content-Type': 'application/json' }, body: JSON.stringify({ ref: 'main' }) }).then(function (r) {
      if (!r.ok) { busy = false; say('GitHub refused it (' + r.status + '): the token needs <b>Actions: Read and write</b> on NIBII.' + gh); return; }
      say('<b>Started.</b> The scan takes about 10 minutes; this page reloads itself when it is done.');
      var n = 0, poll = setInterval(function () {
        if (++n > 60) { clearInterval(poll); busy = false; say('Still running after 30 minutes: tap <b>Refresh page</b> later.'); return; }
        fetch(WF + 'runs?event=workflow_dispatch&per_page=1&t=' + Date.now(), { headers: H, cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
          var w = j && j.workflow_runs && j.workflow_runs[0];
          if (!w || Date.parse(w.created_at) < t0 - 60000) return;   // not this tap's run yet
          if (w.status !== 'completed') { say('<b>Running</b>: ' + Math.max(1, Math.round((Date.now() - t0) / 60000)) + ' min so far (about 10 in all). This page reloads itself when it is done.'); return; }
          clearInterval(poll); busy = false;
          if (w.conclusion === 'success') { say('<b>Done.</b> Reloading in about a minute, once GitHub has published the page…'); setTimeout(function () { location.replace(location.pathname + '?r=' + Date.now() + location.hash); }, 90000); }
          else say('The scan ended with “' + w.conclusion + '”. <a href="' + w.html_url + '" target="_blank" rel="noopener">See it on GitHub ↗</a>');
        }).catch(function () {});
      }, 30000);
    }).catch(function () { busy = false; say('Couldn’t reach GitHub.' + gh); });
  });
})();
</script>
<script>
(function () {   // the page's tabs: each section belongs to the tab of the marker (<i class="tabmark">) before it
  var wrap = document.querySelector('.wrap'), bar = document.getElementById('tabbar');
  if (!wrap || !bar) return;
  var TABS = ['today', 'plan', 'market', 'research', 'mine'], KEY = 'nibii-tab', cur = null;
  function assign() { var t = 'all'; [].forEach.call(wrap.children, function (e) { if (e.classList.contains('tabmark')) t = e.getAttribute('data-tab'); else e.setAttribute('data-tab-in', t); }); }
  function apply() {
    assign();
    [].forEach.call(wrap.children, function (e) { var k = e.getAttribute('data-tab-in'); if (!k || e === bar) return; var off = k !== 'all' && k !== cur; if (e.classList.contains('tab-off') !== off) e.classList.toggle('tab-off', off); });
    [].forEach.call(bar.querySelectorAll('button'), function (b) { var on = b.getAttribute('data-tab') === cur; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false'); });
  }
  var both = null;   // where the fire and ice card lives in Research; Market has its own spot for it
  function share(t) {   // one card, two tabs: it moves to the tab that is open (nothing is loaded or drawn twice)
    var c = document.getElementById('heatline'), m = document.getElementById('hl-market');
    if (!c || !m || c.parentNode !== wrap || (t !== 'market' && t !== 'research')) return;
    if (!both) { both = document.createComment('heatline'); wrap.insertBefore(both, c); }
    var at = t === 'market' ? m : both; if (at.nextSibling !== c) wrap.insertBefore(c, at.nextSibling);
  }
  function show(t) {
    if (TABS.indexOf(t) < 0) t = 'today';
    var changed = cur !== t; cur = t; try { share(t); } catch (e) {} apply();
    try { localStorage.setItem(KEY, t); } catch (e) {}
    if (changed) setTimeout(function () { try { window.dispatchEvent(new Event('resize')); } catch (e) {} }, 0);   // charts that size themselves on resize
  }
  function tabOf(el) { while (el && el.parentNode !== wrap) el = el.parentNode; if (!el) return null; assign(); return el.getAttribute('data-tab-in'); }
  function goTo(id) {   // an old link to a section (#watch, #issues...): open its tab, then scroll to it
    var el = id && document.getElementById(id);
    if (!el || !wrap.contains(el) || el === bar) return false;
    var t = tabOf(el); if (t && t !== 'all') show(t);
    setTimeout(function () { el.scrollIntoView(); }, 30);
    return true;
  }
  window.mtlTabs = { show: show, of: tabOf, cur: function () { return cur; }, order: TABS };
  bar.addEventListener('click', function (ev) {
    var b = ev.target.closest ? ev.target.closest('button[data-tab]') : null; if (!b) return;
    show(b.getAttribute('data-tab'));
    try { history.replaceState(null, '', '#' + cur); } catch (e) {}
    var top = wrap.getBoundingClientRect().top + window.pageYOffset;
    if (window.pageYOffset > top) window.scrollTo(0, top);   // back to the top of the tab
  });
  window.addEventListener('hashchange', function () { var h = decodeURIComponent(location.hash.slice(1)); if (TABS.indexOf(h) >= 0) show(h); else goTo(h); });
  try { new MutationObserver(function () { if (cur) apply(); }).observe(wrap, { childList: true }); } catch (e) {}
  bar.hidden = false;
  var h = decodeURIComponent(location.hash.slice(1)), saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  if (TABS.indexOf(h) >= 0) show(h);
  else if (!goTo(h)) show(saved || 'today');
})();
</script>

<script type="application/json" id="scan-data">__DATA__</script>
<script>
(function () {
  // Every top-level step below runs through __g: a step that throws is reported (console, and a note at the top of the
  // page) instead of stopping the whole script and blanking every section after it (Nov 28, 2026 fix).
  var __errs = window.__scannerErrors = [];
  function __g(name, f) {
    try { f(); } catch (e) {
      __errs.push(name + ': ' + (e && e.message));
      try { console.error('[scanner] a section failed to draw:', name, e); } catch (x) {}
    }
  }
  var D; __g("L3 var D = JSON.parse(document.getElementById(scan-data).text", function () { D = JSON.parse(document.getElementById('scan-data').textContent); });
  var SINCE; __g("L4 var SINCE = (D.rule && D.rule.start ? D.rule.start : 2020)", function () { SINCE = (D.rule && D.rule.start ? D.rule.start : '2020').slice(0, 4); });
  var RESIST_AUDIT = '61.5% a year from 2000 vs 60.4% without it, 63.3% vs 61.9% from 2010, 82.0% from 2016 and 122.5% from 2020 (the same as without it), worst drop −25% both, ahead in 3 years and behind in none (t-stat 1.6; the first version of Nov 13 made 61.7% and was behind in 2024)';
  // the track record and its figures come from the point-in-time backtest (data/track_record.json) when there is one
  var TRK, TSINCE; __g("L7 var TRK = D.track || null, TSINCE = TRK && TRK.start ? TRK.s", function () { TRK = D.track || null; TSINCE = TRK && TRK.start ? TRK.start.slice(0, 4) : SINCE; });
  function bt(k) { return TRK && TRK.stats && TRK.stats[k] ? TRK.stats[k] : null; }
  var NS = 'http://www.w3.org/2000/svg';
  function $(id) { return document.getElementById(id); }
  function cushionLog(CU) {   // the cushion's recent on/off weeks
    if (!CU.log || !CU.log.length) return '';
    return '<br><b>Cushion log</b> (newest first): ' + CU.log.map(function (r) {
      return fmtDate(r[0], { month: 'short', day: 'numeric', year: 'numeric' }) + ' → <b>' + (r[1] === '100/0' ? 'off' : 'on (' + r[1] + ')') + '</b> <span class="muted">(SPY ' + (r[2] == null ? '–' : pct(r[2])) + ', credit ' + (r[3] == null ? '–' : pct(r[3])) + ')</span>';
    }).join(' · ') + '. ';
  }
  var ROTN = { TLT: 'Long Treasuries (20y+)', GLD: 'Gold', SPY: 'S&amp;P 500 ETF', BIL: 'T-bills (cash)', CASH: 'Cash (no T-bills)', DBMF: 'Managed futures (DBMF)', boost: 'the Boost 100% stock list' };
  function rotName(m) { return m === 'boost' ? 'the Boost list' : m === 'CASH' ? 'cash' : m === 'DBMF' ? 'DBMF (managed futures)' : m; }
  function rotTag(RT) {   // the switch decided at the last close
    if (!RT.trade) return whipTag(RT);
    var X = D.plan && D.plan.auto && D.plan.auto.boostx, buy = esc(rotName(RT.mode)) + ' (rotation)';
    if (RT.mode === 'boost' && X && X.holdings && X.holdings.length) {   // back into stocks: name them, and any cash slot
      var sk = (X.fade && X.fade.skipped) || [], open = Math.max(0, 5 - X.holdings.length);
      var VWr = {}; ((X.vw && X.vw.stocks) || []).forEach(function (s) { VWr[s.t] = s.w; });   // rule 12: the buying-volume weights
      var eqw = !X.holdings.some(function (t) { return VWr[t] && Math.abs(VWr[t] - 0.2) > 1e-6; });
      buy = (eqw ? X.holdings.map(esc).join(', ') + ' (20% each' : X.holdings.map(function (t) { return esc(t) + ' ' + Math.round((VWr[t] || 0.2) * 1000) / 10 + '%'; }).join(', ') + ' (buying-volume weights') + (open ? '; keep ' + open * 20 + '% in cash' + (sk.length ? ', ' + sk.map(function (s) { return esc(s.t); }).join(', ') + ' fading' : '') : '') + ')';
    }
    return '<span class="tag sell">sell ' + esc(rotName(RT.held)) + '</span><span class="tag buy">buy ' + buy + '</span>';
  }
  function whipTag(RT) {   // the whipsaw switch decided at the last close
    var W = RT && RT.whip;
    if (!W || !W.trade) return '';
    var full = (W.part == null ? 0.5 : W.part) >= 1;
    if (!W.held) return full ? '<span class="tag sell">sell the Boost list</span><span class="tag buy">buy ' + esc(W.half) + ' with the whole account (whipsaw)</span>'
      : '<span class="tag sell">sell half the Boost list</span><span class="tag buy">buy ' + esc(W.half) + ' with that half (whipsaw)</span>';
    if (!W.half) return '<span class="tag sell">sell ' + esc(W.held) + '</span><span class="tag buy">back to 100% the Boost list (whipsaw off)</span>';
    return '<span class="tag sell">sell ' + esc(W.held) + '</span><span class="tag buy">buy ' + esc(W.half) + ' (whipsaw)</span>';
  }
  function callWhy(pm) {   // bullets under the rebalance banner: why this is the call
    var A = D.plan && D.plan.auto, RT = A && A.rotation, X = A && A.boostx;
    var L = (pm === 'boost100' || pm === 'cushion' || pm === 'rotation') && X ? X : null;
    var f = function (d) { return fmtDate(d, { weekday: 'short', month: 'short', day: 'numeric' }); };
    var nm = { TLT: 'TLT (Treasuries)', GLD: 'GLD (gold)', CASH: 'cash', DBMF: 'DBMF (managed futures)', BIL: 'T-bills' };
    var row = {}, keep = D.rule.keepRank, out = [];
    (D.table || []).forEach(function (r) { row[r.t] = r; });
    var rank = function (t) { return row[t] && row[t].rank ? '#' + row[t].rank : 'below #' + (D.table || []).length; };
    var beat = function (t) { return row[t] && row[t].vsSpy != null ? ' (its 6-to-1-month return beats SPY’s by ' + pct(row[t].vsSpy) + ')' : ''; };
    var held = L ? L.holdings : (D.holdings || []).map(function (h) { return h.t; });
    var FD = L && L.fade, fadeWhy = FD && FD.skipped && FD.skipped.length ? FD.skipped.map(function (s) {
      return '<b>' + esc(s.t) + '</b> (#' + s.rank + ': volume ' + Math.round(s.vol * 100) + '% of normal, daily swings ' + Math.round(s.swing * 100) + '%)';
    }).join(', ') : '';
    var out_ = pm === 'rotation' && RT && RT.mode !== 'boost';
    if (out_) {
      var N = RT.narrow, LH = RT.lowerhigh, B = RT.noBills, holds = nm[RT.mode] || RT.mode, last = (RT.log || [])[0];
      if (N && N.inCash) {
        var R = N.reading;
        out.push('<b>Your plan holds ' + esc(holds) + ', not stocks,</b> until after the close on ' + f(N.until || N.cash[1]) + ': the narrow-market cash week, since the close after ' + f(N.cash[0]) + '.');
        if (R) out.push('Why: SPY is ' + (R.high < 0 ? pct(-R.high).slice(1) + ' below' : 'at') + ' its 52-week high, the equal-weight S&amp;P 500 has trailed it by ' + pct(Math.abs(R.lag)).slice(1) + ' over 3 months (a few big stocks are carrying the index) and the VIX is ' + R.vix.toFixed(1) +
          ', near its 3-month low of ' + R.vixLow.toFixed(1) + '. A calm, narrow high like this has come before drops' + (N.on ? '. The warning fired again at the last close, and each warning moves the end back a week' : '') + '.');
      } else if (LH && LH.inCash) {
        out.push('<b>Your plan holds ' + esc(holds) + ', not stocks,</b> until after the close on ' + f(LH.until || LH.run[1]) + ': the lower-high exit. SPY made a lower high on its weekly chart and closed below it, which came before the bigger drops in testing.');
      } else {
        var rs = { rotate: 'SPY is in a daily downtrend and ' + esc(RT.mode) + ' has been leading', exit: 'SPY is below its 150-day average in a weekly downtrend (the downtrend exit)', 'switch': 'SPY is below its 150-day average in a weekly downtrend (the downtrend exit)', pricebreak: 'SPY broke below its 100-day average while that average and its 7-day average were both falling (the price-break rule), for 10 sessions', stretchwarn: '3 or more of the eight dominoes are down while SPY is stretched 2+ standard errors above its 52-week trend line (the stretched-and-warned exit), for 20 sessions', jobwarn: 'the unemployment rate has started to climb while SPY is under its 150-day average (the unemployment step-aside), for 21 sessions', resist: 'near its high and right after a sharp down day, SPY came back up to a clearly falling line through its lower highs and was turned back there with a red candle closing lower (the resistance-line exit): TLT if it is up over 3 months, else cash, until a daily close 0.3% over the line or two weeks at most' };
        out.push('<b>Your plan holds ' + esc(holds) + ', not stocks:</b> ' + (last && rs[last[3]] || 'the rotation rules are out of stocks') + '. It goes back to stocks when that ends.');
      }
      if ((RT.mode === 'CASH' || RT.mode === 'DBMF') && B) out.push((RT.mode === 'DBMF' ? 'Managed futures (DBMF)' : 'Cash') + ', not gold or bonds, because over 3 months ' + B.assets.map(function (t) { return esc(t) + ' is ' + pct(B.pct[t]); }).join(' and ') + ': the plan holds one of them only if it is up, and otherwise DBMF, a fund that follows trends in stock, bond, currency and commodity futures, instead of cash.');
      var RB2 = RT.rebound;
      if (RB2 && RB2.drop != null && RB2.drop >= RB2.drop_th && !RB2.on) {
        var miss = [];
        if (!(RB2.best != null && RB2.best >= RB2.haven_th)) miss.push('gold or bonds up ' + Math.round(RB2.haven_th * 100) + '%+ since the high (now ' + pct(RB2.best) + ')');
        if (!RB2.hl) miss.push('a higher low on SPY’s daily chart');
        out.push('Rebound rule: SPY is ' + pct(-RB2.drop) + ' from its 3-month high; the plan goes back into stocks once it also has ' + miss.join(' and ') + '.');
      }
    } else if (pm === 'rotation' && RT && RT.fedday && RT.fedday.active) {
      out.push('<b>In stocks one more session because of the Fed-day hold:</b> the rules say leave stocks, but that trade would land just before the Fed decision on ' + fmtDate(RT.fedday.next, { month: 'short', day: 'numeric' }) + ', so it waits and happens at the decision day’s close if the rules still say so.');
    } else if (pm === 'rotation' && RT && RT.candle && RT.candle.active) {
      var CD = RT.candle;
      if (CD.r26 && CD.r26.left != null && (CD.left == null || CD.r26.left >= CD.left)) out.push('<b>In stocks because of the crash-bottom candle (rule 26)</b>' + (CD.r26.left >= 1 ? ' for the next ' + CD.r26.left + ' session' + (CD.r26.left === 1 ? '' : 's') : ' for tonight’s decision only') + ': after an 8%+ drop, SPY made a fresh low on three mostly red days and then a green day longer than each of them closed above all three highs, so the plan holds the Boost list for a week over the rules that would keep it out.');
      else out.push('<b>In stocks because of the candle re-entry rule</b>' + (CD.left != null ? ' for ' + (CD.left >= 1 ? 'the next ' + CD.left + ' session' + (CD.left === 1 ? '' : 's') : 'tonight’s decision only') : '') + ': after a 12–30% drop, SPY made a fresh 20-day low on two red days and then closed above both of their opens, so the plan holds the Boost list for two weeks over the rules that would keep it out.');
    } else if (pm === 'rotation' && RT && RT.reentry && RT.reentry.active) {
      var RE = RT.reentry;
      out.push('<b>In stocks because of the break re-entry rule</b>' + (RE.left != null ? ' for ' + (RE.left >= 1 ? 'the next ' + RE.left + ' session' + (RE.left === 1 ? '' : 's') : 'tonight’s decision only') : '') + ': after a 10%+ drop, SPY broke its downtrend on its weekly chart and on its daily chart (that one after its volume had faded), so the plan holds the Boost list over the rules that would keep it out. The selling drying up before a two-scale break has marked the better turns.');
    } else if (pm === 'rotation' && RT && RT.rebound && RT.rebound.active) {
      var RB = RT.rebound;
      out.push('<b>In stocks because of the rebound rule:</b> SPY is ' + pct(-RB.drop) + ' from its 3-month high (' + fmtDate(RB.high[0], { month: 'short', day: 'numeric' }) + '), gold or bonds is up ' + pct(RB.best) + ' since then, and SPY’s daily chart has made a higher low, so the plan holds the Boost list over the rules that would take it out. Drops like this, with money running to safety and the selling drying up, have rebounded hard.');
    } else if (pm === 'rotation' && RT && RT.whip && ((RT.whip.on && RT.whip.half) || (RT.whip.held && RT.whip.trade))) {   // whipsaw switch holding the account (or part), or a switch trade pending
      var WW = RT.whip, wFull = (WW.part == null ? 0.5 : WW.part) >= 1, wHeld = WW.held || (WW.trade ? null : WW.half), wNm = function (t) { return nm[t] || esc(t); };
      out.push('<b>Now: ' + (!wHeld ? 'in the Boost list (stocks)' : wFull ? 'the whole account is in ' + wNm(wHeld) + ', not stocks' : Math.round(WW.part * 100) + '% of the account is in ' + wNm(wHeld) + ', the rest in the Boost list') + (wHeld ? ' (the whipsaw switch)' : '') + '.</b> ' +
        (WW.n != null ? WW.lost + ' of the last ' + WW.n + ' stock sales (6 months) lost money, ' + Math.round((WW.share || 0) * 100) + '%; ' : '') +
        'the switch is rechecked at Friday’s close and stays on while ' + Math.round(WW.loss * 100) + '% or more lost money.');
      if (WW.trade) out.push('<b>Trade at the ' + f(WW.trade) + ' close: ' + (!WW.half ? 'sell ' + wNm(wHeld) + ', back to the Boost list (switch off)' : !wHeld ? 'sell the Boost list, buy ' + wNm(WW.half) + (wFull ? ' with the whole account' : '') : 'sell ' + wNm(wHeld) + ', buy ' + wNm(WW.half)) + '.</b>' +
        (WW.half && wHeld && WW.chg ? ' The switch holds whichever of ' + (WW.assets || []).join(' and ') + ' is up most over 3 months without a weekly downtrend, else DBMF: now ' + (WW.assets || []).map(function (t) { return esc(t) + ' ' + pct(WW.chg[t]) + (WW.weekly && WW.weekly[t] ? ' (weekly ' + esc(WW.weekly[t]) + ')' : ''); }).join(', ') + '.' : ''));
      if (!D.signalDay && WW.on && WW.previewOn === false) out.push('<b>If Friday’s check were today: back to stocks</b> at Monday’s close (' + Math.round((WW.share || 0) * 100) + '% is under the ' + Math.round(WW.loss * 100) + '% line), into the list below.');
      else if (!D.signalDay && WW.on) out.push('If Friday’s check were today the switch would stay on, so the stock changes below are for the list it goes back to later.');
    } else if (pm === 'rotation' && RT && RT.spy) {
      var S = RT.spy, NN = RT.narrow;
      var tr = function (x) { return { up: 'uptrend', down: 'downtrend', chop: 'choppy' }[x && x[0]] || 'no clear trend'; };
      out.push('<b>In stocks</b> because SPY is ' + pct(S.gap) + ' vs its 150-day average (daily chart ' + tr(S.daily) + ', weekly ' + tr(S.weekly) + '), with no lower-high exit or narrow-market cash week in force' +
        (NN && NN.cash && !NN.inCash ? '. <b>A narrow-market cash week is scheduled</b> from the close after ' + f(NN.cash[0]) : '') + '.');
    }
    var RN = RT && RT.renote;
    if (pm === 'rotation' && RN && RN.show) {   // the re-entry note (information only)
      var rs = RN.stats || {}, st = RN.kind === 'concentrated' ? rs.conc : rs.spread;
      var nm = (RN.list || []).map(function (t) { return esc(t) + (RN.sectors && RN.sectors[t] ? ' (' + esc(RN.sectors[t]) + ')' : ''); }).join(', ');
      out.push('<b>Re-entry note</b> (information only): the plan went back into stocks ' + (RN.ago ? RN.ago + ' session' + (RN.ago === 1 ? '' : 's') + ' ago' : 'tonight') + ' with ' + nm + '. ' +
        (RN.kind === 'unknown' ? 'Their sectors couldn’t be read tonight.' :
         (RN.kind === 'concentrated' ? '<b class="pos">Concentrated: ' + RN.most + ' of them track ' + esc(RN.mostIn) + '.</b> Since 2000, re-entries like this beat the haven they left over the next month ' :
          '<b>Spread out:</b> at most ' + RN.most + ' track any one sector. Since 2000, re-entries like this beat the haven they left over the next month ') +
         (st ? st.won + ' of ' + st.n + ' times (' + (st.avg >= 0 ? '+' : '−') + Math.abs(st.avg * 100).toFixed(1) + '% on average).' : '') +
         ' As a rule (waiting, SPY instead, or the best sector’s top 3) it never beat the plan, so it is a clue for your own call, not a trade.'));
    }
    var FZ = RT && RT.fractal;
    if (pm === 'rotation' && FZ && !out_) {   // the two-scale buy rules (mtl/fractal.py)
      if (FZ.green) out.push('<b>Green light</b> for the next ' + FZ.greenFor + ' sessions: SPY’s weekly and daily charts both show a higher low, so empty slots fill at once (the fading filter and any buy freeze stand aside) and a narrow-market cash week is skipped.');
      else if (FZ.frozen) out.push('<b>Buy freeze</b> for the next ' + FZ.frozenFor + ' sessions: SPY is near a lower high on both its weekly and daily charts, so the plan buys no new stocks; holdings are kept' + (FZ.slot ? ' and an empty slot holds <b>' + esc(nm[FZ.slot] || FZ.slot) + '</b>' : '') + '.');
    }
    var lead = out_ || (pm === 'rotation' && RT && RT.whip && RT.whip.on && RT.whip.half && (RT.whip.part == null ? 0.5 : RT.whip.part) >= 1) ? ' in the list it goes back to' : '';
    // midweek the boosted lists preview Friday from their own holdings (boostx.preview); the base plan's D.changes is a different list
    var LP = L && !D.signalDay && Array.isArray(L.preview) ? L.preview : null;
    var sells = D.signalDay && L ? L.sell : LP ? L.holdings.filter(function (t) { return LP.indexOf(t) < 0; }) : D.changes.sell,
      buys = D.signalDay && L ? L.buy : LP ? LP.filter(function (t) { return L.holdings.indexOf(t) < 0; }) : D.changes.buy;
    var when = D.signalDay ? '' : ' if Friday’s signal were today';
    sells.forEach(function (t) {
      var why = L && (L.blown || []).indexOf(t) >= 0 ? 'blow-off exit: its last month’s gain is more than ' + L.mult + '× its gain over the 5 months before, and SPY is below its ' + L.ma + '-day average (blow-offs tend to fade in a weak market)'
        : L && (L.surged || []).indexOf(t) >= 0 ? 'surge exit: it closed ' + Math.round(L.surge.up * 100) + '%+ up on ' + L.surge.vol + '×+ its usual volume a week ago, which tends to fade'
        : !row[t] || row[t].rank > keep ? 'it has dropped to ' + rank(t) + ', outside the top ' + keep
        : row[t].vsSpy != null && row[t].vsSpy <= 0 ? 'its 6-to-1-month return no longer beats SPY’s (' + pct(row[t].vsSpy) + ')'
        : 'it no longer makes the list (ranks ' + rank(t) + ')';
      out.push('<b>Sell ' + esc(t) + '</b>' + lead + when + ': ' + why + '.');
    });
    var nb = 0;
    buys.forEach(function (t) {
      var why = L && (L.boosted || []).indexOf(t) >= 0 ? 'news boost: it gapped up ' + Math.round((A.boost ? A.boost.gap : 0.12) * 100) + '%+ on news in the last 4 weeks, so it takes the weakest holding’s slot'
        : 'it ranks ' + rank(t) + ', the ' + (nb++ ? 'next ' : '') + 'best-ranked stock not held' + beat(t);
      out.push('<b>Buy ' + esc(t) + '</b>' + lead + when + ': ' + why + '.');
    });
    if (!sells.length && !buys.length && held.length) {
      var hs = held.slice().sort(function (a, b) { return ((row[a] || {}).rank || 999) - ((row[b] || {}).rank || 999); });
      var edge = hs[hs.length - 1], er = (row[edge] || {}).rank;
      var nxt = (D.table || []).filter(function (r) { return held.indexOf(r.t) < 0 && r.vsSpy > 0; })[0];
      // a news-boost pick is kept while its news gap is under 4 weeks old, whatever its rank
      var gapOf = {}; (L && L.gaps || []).forEach(function (g) { if (g.held && !gapOf[g.t]) gapOf[g.t] = g.d; });
      var hb = hs.filter(function (t) { return gapOf[t] && (!row[t] || row[t].rank > keep); }), hk = hs.filter(function (t) { return hb.indexOf(t) < 0; });
      var andL = function (a) { return a.length > 1 ? a.slice(0, -1).join(', ') + ' and ' + a[a.length - 1] : a.join(''); };
      out.push('<b>No stock swaps</b>' + lead + ': ' + (hb.length ? (hk.length ? andL(hk.map(function (t) { return esc(t) + ' ' + rank(t); })) + ' still rank in the top ' + keep + ', and ' : '') +
          andL(hb.map(function (t) { return esc(t) + ' (' + rank(t) + ')'; })) + (hb.length > 1 ? ' stay as news-boost picks: they' : ' stays as a news-boost pick: it') + ' gapped up ' + Math.round((A.boost ? A.boost.gap : 0.12) * 100) + '%+ on news (' +
          andL(hb.map(function (t) { return fmtDate(gapOf[t], { month: 'short', day: 'numeric' }); }).filter(function (v, i, a) { return a.indexOf(v) === i; })) + '), and a news-boost pick is kept for 4 weeks after its gap, whatever its rank.'
        : 'all ' + held.length + ' holdings still rank in the top ' + keep + ' (' + hs.map(function (t) { return esc(t) + ' ' + rank(t); }).join(', ') + ').') +
        ' A holding stays until it drops out of the top ' + keep + ', so small rank moves don’t cause trades.' +
        (er && er >= keep - 1 && nxt ? ' Closest to the edge: ' + esc(edge) + ' at #' + er + '; if it is below #' + keep + ' at Friday’s close, ' + esc(nxt.t) + ' (#' + nxt.rank + ' now) takes its place.' : ''));
    }
    if (fadeWhy && !out_) out.push('<b>Cash slot (' + Math.round((FD.cash || FD.skipped.length) * 100 / 5) + '% of the stocks part)</b>: ' + fadeWhy + (FD.skipped.length === 1 ? ' is' : ' are') +
      ' in the top 5 but not bought: trading volume and daily swings have both faded (under ' + Math.round(FD.vol * 100) + '% and ' + Math.round(FD.swing * 100) + '% of normal), which in testing marked runs running out of steam. The slot stays in cash, not the next stock, until it drops out of the top 5 or picks up again.');
    if (L && !out_) out.push('Blow-off exit ' + (L.armed ? '<b>on</b>: SPY is below its ' + L.ma + '-day average, so a holding whose last month’s gain is more than ' + L.mult + '× its prior 5 months’ is sold'
      : 'off: SPY is above its ' + L.ma + '-day average, and in a steady market selling strong runners early cost money') + '.');
    out.push(D.signalDay ? 'Stock swaps happen only at the week’s last close, traded ' + fmtDate(D.tradeDate, { weekday: 'short', month: 'short', day: 'numeric' }) + ' in the last 30 minutes; moves into or out of stocks, and a sale by the blow-off or surge exit, can happen at any close.'
      : 'Stock swaps happen only at the week’s last close (' + fmtDate(D.signalDate, { weekday: 'short', month: 'short', day: 'numeric' }) + ', traded ' + fmtDate(D.tradeDate, { weekday: 'short', month: 'short', day: 'numeric' }) + '), so earlier in the week this is a preview; moves into or out of stocks, and a sale by the blow-off or surge exit, can happen at any close.');
    return '<ul class="why">' + out.map(function (s) { return '<li>' + s + '</li>'; }).join('') + '</ul>';
  }
  function narrowNote(RT) {   // the narrow-market cash week: rule, reading now, schedule
    var N = RT && RT.narrow;
    if (!N) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); }, R = N.reading;
    var end = N.until || (N.cash && N.cash[1]);
    var hn = { TLT: 'TLT (Treasuries)', GLD: 'GLD (gold)', CASH: 'cash', DBMF: 'DBMF (managed futures)', BIL: 'T-bills' };
    var st = !N.ok ? 'no reading (RSP or VIX data missing)' : N.inCash ? '<b>ON: the account holds ' + esc(hn[N.asset] || N.asset || 'cash') + '</b>' + (N.cash ? ' since the close after ' + f(N.cash[0]) : '') + (end ? ', back to the plan after the close on ' + f(end) + ' unless the warning fires again (each warning adds a week)' : '')
      : N.cash ? '<b>cash week scheduled</b>: out of stocks from the close after ' + f(N.cash[0]) + (end ? ' through ' + f(end) : '')
      : N.on ? '<b>warning fired today</b>: out of stocks at the close ' + (N.delay + 2) + ' sessions from now' : 'off';
    var rd = R ? ' Now: SPY ' + pct(R.high) + ' from its 52-week high (needs within ' + Math.round((1 - N.high) * 100) + '%), equal-weight S&amp;P vs SPY over 3 months ' + pct(R.lag) +
      ' (needs below −' + (N.lag * 100).toFixed(1) + '%), VIX ' + R.vix.toFixed(1) + ' vs its 3-month low ' + R.vixLow.toFixed(1) + ' (needs within ' + N.vix + ').' : '';
    var lg = (N.log || []).slice(0, 6).map(f).join(' · ');
    return '<br><span class="' + (N.inCash || N.cash ? 'neg' : 'muted') + '"><b>4. Narrow-market cash week</b> (default since Oct 13, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> When SPY closes within 2% of its 52-week high, the equal-weight S&amp;P 500 has lagged it by more than 1.5% over 3 months (a few large stocks carrying the index) and the VIX sits within 2 points of its 3-month low (a calm market), the whole account moves out of stocks at the close ' + (N.delay + 2) + ' sessions later (decided the session before) for ' + N.days + ' sessions (into gold or bonds if one is up over 3 months, else DBMF managed futures: see 6. No T-bills), then back to whatever the plan holds.' + rd +
      ' On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 54.9% without it, 61.9% vs 53.4% from 2010, 82.0% vs 68.4% from 2016 and 122.5% vs 102.1% from 2020; worst drop −25% vs −32% from 2000 (t-stat 1.8 on monthly returns from 2000). On the old member lists, since 2012 the plan lost about 39% over its cash days, which random cash weeks matched in only 0.14% of draws, and it held with the thresholds moved. It was found on 2012–2026. On 2006–07, which it was not built on, it fired three times: twice in 2006 it cost money (stocks kept rising and gold, held instead, fell: that year −13.1% instead of +3.0%, the plan’s worst drop), and in October 2007 it caught the top (+38.1% instead of +28.1%). Rebuilt abroad with stand-ins for the equal-weight index and the VIX, it lost in four of five markets (it fired less often there, and in Germany and Japan at the wrong times), so it looks specific to the US: treat it as on probation.' +
      (lg ? ' Last warnings: ' + lg + ' (' + N.n + ' warning days since 2012).' : '') + '</span>';
  }
  function lowerhighNote(RT) {   // the lower-high exit: rule, reading now, current two weeks, log
    var L = RT && RT.lowerhigh;
    if (!L) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); }, R = L.reading;
    var px = function (p) { return p[1].toFixed(2) + ' (' + f(p[0]) + ')'; };
    var end = L.until || (L.run && L.run[1]);
    var nm = { TLT: 'TLT (Treasuries)', GLD: 'GLD (gold)', BIL: 'T-bills', CASH: 'cash', DBMF: 'DBMF (managed futures)' };
    var st = L.inCash ? '<b>ON: the account holds ' + esc(nm[L.asset] || L.asset || 'cash') + '</b>' + (L.run ? ' since the close after ' + f(L.run[0]) : '') + (end ? ', back to the plan after the close on ' + f(end) : '')
      : R && R.on ? (RT.mode !== 'boost' ? 'off: the signal is on, but the plan is already out of stocks' : 'off: the signal is on, but this lower high has already had its two weeks (only a new one fires again)')
      : 'off';
    var rd = '';
    if (R) {
      var lower = R.highs[1][1] < R.highs[0][1];
      rd = ' Now: SPY ' + R.close.toFixed(2) + '; last two weekly swing highs ' + px(R.highs[0]) + ' → ' + px(R.highs[1]) + ' (' + (lower ? '<b>lower</b>' : 'higher') + ')' +
        (R.peak ? '; latest weekly peak since, not yet confirmed, ' + px(R.peak) + (R.peak[1] < R.highs[1][1] ? ' (lower)' : '') : '') +
        (R.daily && R.daily.length === 2 ? '; last two daily swing highs ' + px(R.daily[0]) + ' → ' + px(R.daily[1]) + ' (' + (R.daily[1][1] < R.daily[0][1] ? 'lower' : 'higher') + ')' : '') +
        (R.on ? ' → <b>' + (R.kind === 'early' ? 'early' : 'confirmed') + ' lower high</b>' : '') + '.';
    }
    var lg = (L.log || []).slice(0, 6).map(function (r) { return f(r[0]) + ' <span class="muted">(' + esc(r[1]) + ')</span>'; }).join(' · ');
    return '<br><span class="' + (L.inCash ? 'neg' : 'muted') + '"><b>5. Lower-high exit</b> (default since Oct 13, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> When SPY’s weekly chart (swings ' + L.swing + ' weeks either side) makes a lower high and SPY closes below it — or, without waiting for that high to be confirmed, the latest weekly peak sits below the last swing high while the daily chart has already made a lower high and SPY closes below both — the whole account moves into the stronger of TLT / GLD (the one in a daily uptrend with the steepest gradient, picked again each day; when neither is rising, the one up more over 3 months if it is up, else DBMF managed futures) for ' + L.days + ' sessions (two weeks), then back to whatever the plan holds. An early signal and the later confirmation of the same high each get their two weeks; the signal that just fired can’t fire again right away. It acts only while the plan holds the Boost list, so a lower high still in place when the plan comes back into stocks fires then.' + rd +
      ' On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 52.0% without it, 61.9% vs 57.7% from 2010, 82.0% vs 77.3% from 2016 and 122.5% vs 115.3% from 2020; worst drop −25% vs −38% from 2000 (t-stat 1.9 on monthly returns from 2000). On the old member lists, in the T-bills version of the plan (38.8% from 2000), one stretch per lower high (no second two weeks on confirmation) made 37.9% and T-bills instead of gold or bonds in the exit 37.5% (gold and bonds helped most in 2008 and 2011). The extra return depends on the exact timing (with T-bills, 12 sessions or acting a day late beat the plan from only one of four starts), but the smaller drops held in every variant. Staying out until SPY’s downtrend ended instead of two weeks cut the drops but cost 2–8 points a year, because the momentum stocks rebound before SPY confirms. It fired about once a year and was designed after looking at the 2007–2011 and 2022 drops, so treat it as on probation.' +
      (lg ? ' Last signals: ' + lg + ' (' + L.n + ' since ' + SINCE + ').' : '') + '</span>';
  }
  function noBillsNote(RT) {   // no T-bills: what the plan holds wherever it would have held T-bills
    var B = RT && RT.noBills;
    if (!B) return '';
    var nm = { TLT: 'TLT (Treasuries)', GLD: 'GLD (gold)', CASH: 'cash', DBMF: 'DBMF (managed futures)' };
    var chg = B.assets.map(function (t) { return esc(t) + ' ' + (B.pct[t] == null ? '–' : pct(B.pct[t])); }).join(' · ');
    return '<br><span class="muted"><b>6. No T-bills</b> (default since Oct 13, 2026): wherever the rules above would hold T-bills — the narrow-market cash week, the downtrend or lower-high exit with neither TLT nor GLD rising, the whipsaw switch with nothing up — the plan holds instead whichever of TLT / GLD is up more over the last ' + B.look + ' sessions (3 months; 6 months until Oct 19, 2026) if it is up at all, else DBMF, a managed-futures fund that follows trends in stock, bond, currency and commodity futures (plain cash earning nothing until Oct 20, 2026), picked again at each close. ' +
      'Now: 3-month change ' + chg + ' → it would hold <b>' + esc(nm[B.pick] || B.pick) + '</b>. ' +
      'DBMF instead of plain cash (Oct 20, 2026): ' + 'On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 59.1% with plain cash, 61.9% vs 59.8% from 2010, 82.0% vs 78.3% from 2016 and 122.5% vs 115.6% from 2020, the same worst drops (t-stat 2.3 on monthly returns from 2000). All of the gain is from May 2019, when the fund began (cash before). A trend-following stand-in rebuilt back to 2000 was ahead of cash by about 2 points a year from 2000 and in seven of nine markets abroad; month by month the gain is not proven (t 1.2). ' +
      'With plain cash, the 3-month look (Oct 19, 2026) made 42.4% a year from 2000 vs 41.0% with the 6-month one (after tax 26.7% vs 25.9%; worst drop −34% either way), 44.7% vs 43.3% from 2010, 53.2% vs 50.8% from 2016 and 77.9% vs 75.0% from 2020 (measured on the old member lists, before Oct 26, 2026); ahead from all seven start years tested (2000 to 2020, by 1.3 to 2.8 points), in 232 of 285 rolling 3-year windows (45 behind) and in Japan, the UK and Germany; 2013–2025 about level, so 2026 carries much of the recent gain; month by month the gain is not proven (t 1.2). ' +
      'On the old member lists (before Oct 26, 2026) the plan made 42.9% a year from 2000 vs 38.8% with T-bills and 38.3% with plain cash in every T-bill slot (after tax 27.0% vs 24.5%; worst drop −34% vs −32%), 45.6% vs 41.2% from 2010, 54.6% vs 47.9% from 2016 and 80.5% vs 72.6% from 2020 (same worst drops). Since 2000 it replaced 945 T-bill days: 371 in gold, 354 in bonds, 173 in DBMF, 47 in cash (before DBMF began). ' +
      'Holding the stronger of the two even when both are falling did about the same or worse (42.4%, 44.6%, 51.6%, 74.6%). The gain over T-bills is lumpy: most of it is bonds in late 2008 and gold during the 2024–2025 cash weeks, so count on it about matching T-bills, not on the extra return.</span>';
  }
  function reboundNote(RT) {   // the rebound rule: stay in stocks after a deep drop that has started to turn
    var B = RT && RT.rebound;
    if (!B) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var hv = Object.keys(B.haven || {}).map(function (t) { return esc(t) + ' ' + pct(B.haven[t]); }).join(', ');
    var lows = B.lows && B.lows.length === 2 ? 'last two daily swing lows ' + B.lows[0][1].toFixed(2) + ' (' + f(B.lows[0][0]) + ') → ' + B.lows[1][1].toFixed(2) + ' (' + f(B.lows[1][0]) + ')' : 'not two daily swing lows yet';
    var st = B.active ? '<b>ON: the plan holds the Boost list</b> over the other rules' : B.on ? 'conditions met, but the plan holds stocks anyway' : 'off';
    var rd = B.high ? ' Now: SPY ' + pct(-B.drop) + ' from its highest close of the last ' + B.look + ' sessions (' + B.high[1].toFixed(2) + ' on ' + f(B.high[0]) + '; needs −' + Math.round(B.drop_th * 100) + '% or worse); since then ' + (hv || 'no gold / bond prices') + ' (the better needs +' + Math.round(B.haven_th * 100) + '% or more); ' + lows + ' (' + (B.hl ? 'a higher low since the high' : 'no higher low since the high') + ').' : '';
    var lg = (B.log || []).map(function (r) { return f(r[0]) + (r[1] !== r[0] ? '–' + f(r[1]) : ''); }).join(' · ');
    return '<br><span class="' + (B.active ? 'pos' : 'muted') + '"><b>7. Rebound rule</b> (default since Oct 14, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> When SPY closes 12% or more under its highest close of the last 3 months, gold or bonds (the better of GLD / TLT) is up 2% or more since that high, and SPY’s daily chart has made a higher low since then (its last swing low, ' + B.swing + ' days either side, above the one before), the plan holds the Boost list whatever rules 1–6 say. Money running to safety during a deep drop marks the kind of fall that has rebounded hard, and the higher low says the selling has started to dry up; without that last check the rule stayed in stocks through the October 2008 collapse (worst drop −40% instead of −33%).' + rd +
      ' On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 58.7% without it, 61.9% vs 60.2% from 2010, 82.0% vs 81.0% from 2016 and 122.5% vs 122.5% from 2020, the same worst drop (t-stat 0.9 on monthly returns from 2000). On the old lists it overrode the other rules on only 70 sessions since 2000, most of them in late 2008 and early 2009 (2008 +32.0% instead of +24.1%, 2009 +161.3% instead of +134.2%), the rest in 2001, 2002, 2011 (+24.2% instead of +16.0%), 2016 and 2020. At 15% it made about the same as without it and at 20% a little more, so it rests on a handful of bear-market bottoms and was picked after about 80 timing tests in one day. Checked on the index alone where the audit never looked: in the US in 1962–1999 it fired 6 times and the S&amp;P 500 was higher 3 months later every time (median +17%); abroad, with US bonds and gold as the havens, the index did better after it fired than after other deep drops in the UK, Germany and Japan but not Canada, and as a re-entry on a simple 150-day timing rule it added a little return in most markets while deepening the worst drop in Japan, Germany and Hong Kong; and in 1928–1961, with no gold or bond prices to check, the deep drop and higher low alone kept buying the 1930s collapse (worst drop −66% vs −41%). Treat it as on probation. Since Nov 3, 2026 it gives way to the lower-high exit (rule 5): in 2008 it pulled the plan back into a bounce that failed (with that order the plan made +9 points that year).' +
      (lg ? ' Last held: ' + lg + ' (' + B.n + ' stretches since ' + SINCE + ').' : ' It has not had to override the other rules since ' + SINCE + '.') + '</span>';
  }
  function pricebreakNote(RT) {   // the price-break haven rule
    var P = RT && RT.pricebreak;
    if (!P) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var st = P.active ? '<b>ON: the plan holds the haven pick, not stocks</b>' : P.brk ? 'break today' : 'off';
    var rd = P.close != null ? ' Now: SPY closed ' + P.close.toFixed(2) + ', ' + (P.below ? 'under' : 'above') + ' its ' + P.slow_n + '-day average (' + P.slow.toFixed(2) + '); its ' + P.fast_n + '-day average is ' + P.fast.toFixed(2) + '; both averages are ' + (P.down ? '' : 'not ') + 'lower than ' + P.slope + ' sessions ago.' : '';
    var lg = (P.log || []).map(function (r) { return f(r[0]) + (r[1] !== r[0] ? '–' + f(r[1]) : ''); }).join(' · ');
    return '<br><span class="' + (P.active ? 'pos' : 'muted') + '"><b>8. Price-break rule</b> (default since Oct 24, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> On the day SPY closes under its ' + P.slow_n + '-day average for the first time (it closed on or above it the day before) while that average and its ' + P.fast_n + '-day average are both lower than ' + P.slope + ' sessions earlier, the plan holds the haven pick (the better of TLT / GLD over 3 months if it is up, else DBMF) for the next ' + P.hold + ' sessions, wherever it would otherwise hold stocks. On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 58.2% without it, 61.9% vs 60.7% from 2010, 82.0% vs 80.4% from 2016 and 122.5% vs 120.6% from 2020, worst drop −25% vs −29% (t-stat 1.9 on monthly returns from 2000). On the old lists it changed the holding in only 9 of 27 years (99 haven days): ahead in 2002, 2003, 2007, 2011 and 2022, behind in 2001, 2008, 2012 and 2015. The same signals moved 2–24 years in time never matched the gain, but the result rests on a handful of breaks and one rule family tried many ways; abroad it was ahead in 4 of 10 markets and behind in 5, so it is on probation.' + rd +
      (lg ? ' Last held: ' + lg + ' (' + P.n + ' stretches since ' + SINCE + ').' : ' It has not had to move the plan since ' + SINCE + '.') + '</span>';
  }
  function fractalNote(RT) {   // the two-scale buy rules
    var Z = RT && RT.fractal;
    if (!Z) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var pr = function (p) { return p && p.length === 2 ? p[1][1].toFixed(2) + ' (' + f(p[1][0]) + ') vs ' + p[0][1].toFixed(2) + ' (' + f(p[0][0]) + ')' : '–'; };
    var st = Z.green ? '<b>green light on</b> for ' + Z.greenFor + ' sessions' : Z.frozen ? '<b>buy freeze on</b> for ' + Z.frozenFor + ' sessions' + (Z.slot ? ', empty slots in ' + esc(Z.slot) : '') : 'no freeze or green light';
    var lg = (Z.log || []).map(function (r) { return f(r[0]) + ' ' + (r[1] === 'freeze' ? 'freeze' : 'green light'); }).join(' · ');
    return '<br><span class="' + (Z.frozen || Z.green ? 'pos' : 'muted') + '"><b>9. Two-scale buy rules</b> (default since Oct 26, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> Each rule needs the same pattern on SPY’s weekly chart and its daily chart. <b>Buy freeze:</b> at a week’s last close, SPY is within ' + Math.round(Z.fzNear * 100) + '% of its latest weekly swing high, that high is lower than the one before, and the daily chart also shows a lower high: no new stocks for ' + Z.fzDays + ' sessions; holdings are kept and a slot left empty at a trade in the freeze holds the haven pick (the better of TLT / GLD over 3 months if it is up, else DBMF) until the next trade. ' +
      '<b>Green light:</b> at a week’s last close, SPY’s weekly swing lows are rising, SPY is within ' + Math.round(Z.glNear * 100) + '% above the last one, and the daily chart also shows a higher low: for ' + Z.glDays + ' sessions empty slots fill at once (the fading filter and a buy freeze stand aside) and a narrow-market cash week is skipped. ' +
      'On today’s S&amp;P 500 members (0.05% per side, old engine) the plan made 47.8% a year from 2000 vs 45.9% without them, 55.1% vs 52.6% from 2010, 68.4% vs 66.4% from 2016 and 93.2% vs 90.5% from 2020. On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 58.7% without the buy freeze, 61.9% vs 59.1% from 2010, 82.0% vs 77.8% from 2016 and 122.5% vs 115.5% from 2020, worst drop −25% vs −33% (t-stat 1.2 on monthly returns from 2000). The plan made 60.4% a year from 2000 vs 59.9% without the green light, 61.9% vs 61.8% from 2010, 82.0% vs 82.4% from 2016 and 122.5% vs 122.4% from 2020, the same worst drops (t-stat 0.8 on monthly returns from 2000). So both help a little from 2000 and 2010 and cost a little from 2016 and 2020. Abroad the freeze was about level too (+0.07 points a year, ahead in 6 of 11 markets). A weekly lower high alone, without the daily one, froze buys 294 times and lost money. A third rule tested with them (no new buy of a stock with weekly and daily lower highs) cost 1–3 points a year on the members at each date and was dropped. No better than level on the stricter test, so on probation.' +
      ' Now: SPY ' + (Z.close != null ? Z.close.toFixed(2) : '–') + '; weekly highs ' + pr(Z.wHigh) + ', daily highs ' + pr(Z.dHigh) + '; weekly lows ' + pr(Z.wLow) + ', daily lows ' + pr(Z.dLow) + '.' +
      (lg ? ' Recent signals: ' + lg + ' (' + Z.n + ' since ' + SINCE + ').' : ' No signal since ' + SINCE + '.') + '</span>';
  }
  function reentryNote(RT) {   // the break re-entry rule
    var E = RT && RT.reentry;
    if (!E) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var st = E.active ? '<b>ON: the plan holds the Boost list</b> over the other rules' + (E.left != null ? ' (' + E.left + ' more session' + (E.left === 1 ? '' : 's') + ')' : '') : E.onNext ? 'in force, but the plan holds stocks anyway' : 'off';
    var rd = ' Now: SPY ' + (E.deep ? 'has been 10%+ under its 1-year high in the last 3 months' : 'has not been 10% under its 1-year high in the last 3 months') +
      '; last weekly break ' + (E.weekly ? f(E.weekly) : 'none') + ', last daily break ' + (E.dailyAny ? f(E.dailyAny) : 'none') + ' (on fading volume: ' + (E.daily ? f(E.daily) : 'none') + '); SPY’s volume over the last 10 sessions is ' + (E.fade != null ? Math.round(E.fade * 100) + '% of the 50 before (needs under ' + Math.round(E.fadeTh * 100) + '% at the daily break)' : 'not known') + '.';
    var lg = (E.log || []).map(function (d) { return f(d); }).join(' · ');
    return '<br><span class="' + (E.active ? 'pos' : 'muted') + '"><b>10. Break re-entry rule</b> (default since Oct 27, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> After SPY has been ' + Math.round(E.drop * 100) + '% or more under its highest close of the last year at some close in the last 3 months, two breaks are watched for, each the first close above SPY’s latest swing high while that high is lower than the one before (a downtrend): on the weekly chart (week closes, 2 weeks either side), and on the daily chart (closes, 3 days either side) with SPY’s volume over the 10 sessions before the break under ' + Math.round(E.fadeTh * 100) + '% of its average over the 50 before those (the selling had dried up). When both happen within ' + E.win + ' sessions of each other, the plan holds the Boost list for ' + E.hold + ' sessions over the other rules (the price-break rule can still send it to the haven). ' +
      'On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 57.7% without it, 61.9% vs 56.7% from 2010, 82.0% vs 72.5% from 2016 and 122.5% vs 104.3% from 2020, the same worst drops (t-stat 1.2 on monthly returns from 2000). It fired only 7 times since 2000 (Jun 2000, Jan 2002, Aug 2010, May 2018, Feb 2019, May 2020, Jul 2022), so a few trades make the gain. Abroad (11 markets) it was +0.25 points a year, ahead in 6 and behind in 3, but Japan’s worst drop went from −47% to −62%. The daily break alone bought back in two weeks before Lehman (Aug 28, 2008) and cost 12 points of worst drop; the weekly break kept that out. Designed after seeing that failure, from many re-entry signals tried, so on probation.' + rd +
      (lg ? ' Signals: ' + lg + ' (' + E.n + ' since ' + SINCE + ').' : ' No signal since ' + SINCE + '.') + '</span>';
  }
  function feddayNote(RT) {   // the Fed-day hold
    var F = RT && RT.fedday;
    if (!F) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var st = F.active ? '<b>ON: the plan stays in stocks one more session</b> and leaves at the Fed decision day’s close if the rules still say so' : F.watch ? 'watching: a move out of stocks decided tonight would wait one session, as tomorrow’s trade would land just before a Fed decision day' : 'off';
    return '<br><span class="' + (F.active ? 'pos' : 'muted') + '"><b>11. Fed-day hold</b> (default since Oct 31, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> When the rules decide to leave stocks and the trade would come at the close just before a scheduled Fed decision day, the trade waits one session and happens at the decision day’s close instead; it never moves the account into stocks. Stocks have tended to rise into Fed announcements: the plan’s stocks gained 0.45% a day on decision days against 0.10% on other days since 2000, in each of 2000–07, 2008–15 and 2016–26, and staying one more day after an exit normally costs the plan, but before a decision day it paid in 4 of the 6 cases on the real member lists (+0.8% on average). ' +
      'On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 59.2% without it, 61.9% vs 61.5% from 2010, 82.0% vs 81.7% from 2016 and 122.5% vs 121.6% from 2020, worst drop −25% vs −25% (t-stat 1.9 on monthly returns from 2000). It acted 6 times in 26 years, so it rests on few cases. ' +
      'Next decision day: ' + (F.next ? f(F.next) : 'unknown') + (F.covered ? '' : ' <b>(the date list runs out on ' + (F.last ? f(F.last) : '?') + ': add the next year’s dates)</b>') + '.</span>' + feddayCard(F.card, f);
  }
  function vwNote(RT) {   // the buying-volume weighting
    var V = RT && RT.vw;
    if (!V) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var pc = function (x) { return (x >= 0 ? '+' : '−') + Math.abs(x * 100).toFixed(1) + '%'; };
    var by = (V.stocks || []).map(function (s) {
      return '<b>' + esc(s.t) + '</b> ' + (s.ratio == null ? 'no reading' : s.ratio.toFixed(2)) + (s.buying ? ' <b class="pos">2×</b>' : '') + ' → ' + Math.round(s.w * 1000) / 10 + '% of the stock money' + (s.earn && s.earn.hit ? ' (with rule 13)' : '');
    }).join(' · ');
    return '<br><span class="pos"><b>12. Buying-volume weighting</b> (default since Nov 2, 2026, on probation)</span>' +
      '<span class="muted">: at each trade, a held stock whose shares traded on up days over the last ' + V.look + ' sessions (3 months), divided by those traded on its other days, is in the top third of the S&amp;P 500 gets twice the money of the others; the stocks, the slots (an empty one stays a fifth in cash) and the timing don’t change, and with none or all of them buying the split is equal. ' +
      'Heavy volume on the up days and light volume on the pullbacks tends to mean steady buying, and those runs have tended to last. On the real S&amp;P 500 member lists the plan made 42.7% a year from 2000 vs 40.7% with equal weights, 47.0% vs 45.5% from 2010, 60.0% vs 57.8% from 2016 and 86.6% vs 83.8% from 2020, worst drop −34% vs −35%, better in 15 of 27 years and still ahead at double trading costs (34.1% vs 32.7%); every nearby setting tested (1.5×–3×, top quarter to top half, 1 to 6 months) was ahead too. With rule 13 added (Nov 2, 2026): 60.4% a year from 2000 vs 52.8% without rule 12, 61.9% vs 53.9% from 2010, 82.0% vs 69.2% from 2016, 122.5% vs 101.3% from 2020 (t-stat 3.1). It was found among many ideas and did not show up in eight foreign markets, so it is on probation. ' +
      '<br>At ' + f(V.d) + ' (top third from ' + (V.threshold != null ? V.threshold.toFixed(2) : '–') + ' across ' + V.n + ' stocks): ' + (by || 'no stocks held') + '.</span>' + vwCard(V.card, f, pc);
  }
  function earnNote(RT) {   // the earnings-jump weighting (rule 13)
    var V = RT && RT.vw, E = V && V.earnRule;
    if (!E) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var pc = function (x) { return (x >= 0 ? '+' : '−') + Math.abs(x * 100).toFixed(1) + '%'; };
    var by = (V.stocks || []).map(function (s) {
      var e = s.earn || {};
      return '<b>' + esc(s.t) + '</b> ' + (e.d ? 'reported ' + fmtDate(e.d, { month: 'short', day: 'numeric' }) + ' (' + e.ago + ' sessions ago), ' + (e.move == null ? 'no move' : pc(e.move)) : 'no report on file') + (e.hit ? ' <b class="pos">2×</b>' : '');
    }).join(' · ');
    return '<br><span class="pos"><b>13. Earnings-jump weighting</b> (default since Nov 2, 2026, on probation)</span>' +
      '<span class="muted">: at each trade, a held stock that closed ' + Math.round(E.jump * 100) + '% or more higher on its last earnings report’s reaction day (the session after a report out after the close), within the last ' + E.within + ' sessions (3 months), gets twice its money too; with rule 12 the two multiply, so a stock with both gets 4 shares of the stock money against 1 for one with neither. ' +
      'Stocks whose earnings surprise the market have tended to keep drifting the same way for weeks. On the real S&amp;P 500 member lists, on top of rule 12, the plan made 60.4% a year from 2000 vs 57.1% without it, 61.9% vs 58.0% from 2010, 82.0% vs 74.9% from 2016 and 122.5% vs 109.6% from 2020, worst drop −25% vs −26% (t-stat 3.0 on monthly returns). It held for jumps of 2–5%, windows of 3–6 months and 1.5×–3×, but not for a 2-month window, and nearly all of the gain came in 2016–2026, so it is on probation. ' +
      'Report dates: SEC filings from 2004, refreshed each night from Yahoo for ' + E.refreshed + ' stocks' + (E.failed ? ' (' + E.failed + ' could not be refreshed)' : '') + '.<br>At ' + f(V.d) + ': ' + (by || 'no stocks held') + '.</span>' + vwCard(V.earnCard, f, pc, 'the plan without it');
  }
  function stretchwarnNote(RT) {   // the stretched-and-warned exit (rule 14)
    var W = RT && RT.stretchwarn;
    if (!W) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var st = (W.missing && W.missing.length) ? '<b class="neg">not checked tonight: the dominoes data (' + esc(W.missing.join(', ')) + ') could not be downloaded</b>' :
      W.active ? '<b>ON: the plan holds the haven pick, not stocks</b>' + (W.left != null ? ' (' + W.left + ' more session' + (W.left === 1 ? '' : 's') + ')' : '') :
      W.warn && W.stretched ? 'both conditions hold, but the plan is out of stocks anyway' : 'off';
    var rd = ' Now: ' + (W.count != null ? W.count + ' of 8 dominoes down' : 'dominoes not known') + ' (needs ' + W.k + '); SPY is ' + (W.z != null ? (W.z >= 0 ? W.z.toFixed(2) + ' standard errors above' : Math.abs(W.z).toFixed(2) + ' standard errors below') + ' its ' + W.weeks + '-week trend line' : 'not known against its trend line') + ' (needs ' + W.zmin.toFixed(1) + ' above).';
    var lg = (W.log || []).map(function (r) { return f(r[0]) + (r[1] !== r[0] ? '–' + f(r[1]) : ''); }).join(' · ');
    return '<br><span class="' + (W.active ? 'pos' : 'muted') + '"><b>14. Stretched-and-warned exit</b> (default since Nov 2, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> When ' + W.k + ' or more of the eight dominoes (the dominoes card) are down and SPY’s latest weekly close is ' + W.zmin.toFixed(1) + ' or more standard errors above the straight line through its last ' + W.weeks + ' weekly closes (a market stretched far above its trend with the dominoes starting to fall), the plan holds the haven pick (the better of TLT / GLD over 3 months if it is up, else DBMF) for ' + W.hold + ' sessions from the first close where both are true, if it holds stocks then. ' +
      'On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 59.3% without it, and the same from 2001 on; worst drop −25% vs −35% (without it the spring-2000 crash is the worst drop), t-stat 1.4 on monthly returns from 2000. It acted only once in 26 years (Mar 24, 2000, the dot-com top), and SPY’s stretch then was 2.05, just over the line: at 2.5 the rule never acts and at 1.5 it acts 14 times and costs 1.5 points a year; with 2 dominoes it also acts twice in late 2006 (46.0% a year). So the gain is one trade caught by a line set after seeing it: on probation.' + rd +
      (lg ? ' Last held: ' + lg + ' (' + W.n + ' stretches since ' + SINCE + ').' : ' It has not acted since ' + SINCE + '.') + '</span>';
  }
  var THREE_FIG = 'On the real S&amp;P 500 member lists (Nov 2, 2026), rules 15, 16 and 17 together, with the 40% cap, made 47.6% a year from 2000 vs 45.8% without them, 52.0% vs 49.4% from 2010, 67.9% vs 64.7% from 2016 and 102.0% vs 94.9% from 2020, worst drop −28% vs −33%, Sharpe 1.45 vs 1.38. But the t-stat is only 0.9 (ahead in 14 years, behind in 13), each setting was the best of a search, and nearby settings gave less and fell behind from 2016 and 2020, so all three are on probation. Each one switched off on its own: without the near-the-high weighting 47.9% a year but a −33% worst drop; without the 40% cap 48.5% (one stock up to 62% of the account); without the commodity skip 47.3%; without the unemployment step-aside 46.1%. ';
  var CAP50_FIG = ' The cap raised to 50% (Nov 7, 2026): on the real S&amp;P 500 member lists the plan made 54.9% a year from 2000 vs 54.3% with the 40% cap, 59.4% vs 58.5% from 2010, 79.0% vs 77.1% from 2016 and 116.7% vs 114.1% from 2020, worst drop −25% vs −26% (ahead in 16 years, behind in 10; t-stat 1.7); no cap made the same 54.9% but let one stock reach 62% of the account, and lower caps (25–38%) all lost (51.4–54.0%). Most of the gain is in 2021 and 2025: on probation.';
  function nearNote(RT) {   // the near-the-high weighting and the cap (rule 15)
    var V = RT && RT.vw, N = V && V.nearRule;
    if (!N) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var pc = function (x) { return (x >= 0 ? '+' : '−') + Math.abs(x * 100).toFixed(1) + '%'; };
    var dn = N.down, by = (V.stocks || []).map(function (s) { var n = s.near || {}; return '<b>' + esc(s.t) + '</b> ' + (n.off == null ? 'not known' : pc(n.off) + ' from its 1-year high') + (n.hit ? (dn ? ' (near its high, but no 2× in a down market)' : ' <b class="pos">2×</b>') : ''); }).join(' · ');
    var ma = N.ma ? ' In a down market (SPY under its ' + N.ma + '-day average, the same average rule 17 uses) the doubling is off (since ' + f(N.maSince) + '): in a falling market a stock at its high is often about to roll over, as at the 2000 top. With it the plan made 48.2% a year from 2000 vs 47.6% without it, 52.6% vs 52.0% from 2010, 69.1% vs 67.9% from 2016 and 103.6% vs 102.0% from 2020, the same −28% worst drop (ahead in 12 years, behind in 7); the 100- and 200-day averages gave 48.0–48.2%, but the t-stat is only 1.4, so it is on probation too. Tonight SPY is ' + (N.spyGap == null ? 'not known against its average' : pc(N.spyGap) + ' against its ' + N.ma + '-day average') + ': the doubling is <b>' + (dn ? 'off' : 'on') + '</b>. ' : '';
    return '<br><span class="pos"><b>15. Near-the-high weighting</b> (default since Nov 2, 2026, on probation)</span>' +
      '<span class="muted">: at each trade, a held stock whose close is within ' + Math.round(N.near * 100) + '% of its highest close of the last year gets twice its money too (it multiplies with rules 12 and 13), and no stock may hold more than ' + Math.round(N.cap * 100) + '% of the account (the excess goes to the others; 40% until Nov 7, 2026). Stocks that are strong and also at their highs have tended to keep going. ' + ma + THREE_FIG + CAP50_FIG +
      '<br>At ' + f(V.d) + ': ' + (by || 'no stocks held') + '.</span>' + vwCard(V.nearCard, f, pc, 'the plan without it');
  }
  function runupNote(RT) {   // the run-up skip (rule 20)
    var U = RT && RT.runup;
    if (!U) return '';
    var pc = function (x) { return x == null ? '–' : (x >= 0 ? '+' : '−') + Math.abs(x * 100).toFixed(1) + '%'; };
    var st = U.falling ? (U.blocked && U.blocked.length ? '<b>ON: not buyable now: ' + U.blocked.map(esc).join(', ') + '</b>' : '<b>ON</b> (no stock near the top of the list has run up that far)') : 'off';
    var runs = Object.keys(U.runs || {}).filter(function (t) { return U.runs[t] != null && U.runs[t] > 0.3; }).map(function (t) { return esc(t) + ' ' + pc(U.runs[t]); }).join(' · ');
    return '<br><span class="' + (U.falling && U.blocked && U.blocked.length ? 'pos' : 'muted') + '"><b>20. Run-up skip</b> (default since Nov 6, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> While SPY is lower than ' + Math.round(U.spyLook / 21) + ' months ago, no new buy of a stock up more than ' + Math.round(U.up * 100) + '% in the last ' + Math.round(U.look / 21) + ' months: in a falling market a near-vertical run has often been the top of the move (a land-drilling contractor bought in mid-2008 after such a run fell about 80%). A stock already held is kept; a skipped top-5 stock leaves its slot in cash, as the fading filter does. ' +
      'On the real S&amp;P 500 member lists (Nov 6, 2026, against the plan before it) the plan made 60.4% a year from 2000 vs 59.6% without it, 61.9% vs 60.8% from 2010, 82.0% vs 80.2% from 2016 and 122.5% vs 119.1% from 2020, the same −26% worst drop, better in 6 years and worse in 1 (t-stat 0.6). In the neighbour check all 8 versions with a 40% or 50% run over 2 months were ahead from every start, whatever the market measure (SPY under its 100-, 150- or 200-day average, or down over 6 months); a 30% run or a 4-month window was weaker. Most of the gain is in 2003, 2009 and 2026, and the idea came from the same history: on probation.' +
      ' Now: SPY is ' + pc(U.spyChange) + ' over ' + Math.round(U.spyLook / 21) + ' months' + (runs ? '; near the top of the list, up 30%+ in 2 months: ' + runs : '') + '.</span>';
  }
  function crashrankNote(RT) {   // the crash-rebound ranking (rule 21)
    var X = RT && RT.crashrank;
    if (!X) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var pc = function (x) { return x == null ? '–' : (x >= 0 ? '+' : '−') + Math.abs(x * 100).toFixed(1) + '%'; };
    var st = X.on ? '<b>ON: ranked first now: ' + (X.front || []).map(esc).join(', ') + '</b>' : 'off';
    return '<br><span class="' + (X.on ? 'pos' : 'muted') + '"><b>21. Crash-rebound ranking</b> (default since Nov 9, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> Within ' + Math.round(X.win / 21) + ' months of SPY closing ' + Math.round(X.drop * 100) + '% or more under its 1-year high (a crash), while SPY is back above its ' + X.up + '-day average, the ' + X.n + ' stocks most likely to rebound go to the front of the ranking: the most volatile, deepest under their own high and lowest priced (they need not beat SPY). Every other rule works as before. Most stocks that doubled within a year started like that, right after a crash, and the 6-month ranking, which a crash empties, held only a fifth of them. ' +
      'On the real S&amp;P 500 member lists (Nov 9, 2026, against the plan before it) the plan made 60.4% a year from 2000 vs 54.9% without it, 61.9% vs 59.4% from 2010, 82.0% vs 79.0% from 2016 and 122.5% vs 116.7% from 2020, the same −25% worst drop, better in 5 years and worse in 1 (2002; t-stat 1.5). It was on about 8% of the time (late 2001 to 2003, the 2009 rebound, spring and summer 2020). Without the wait for SPY to turn up it bought into falling markets (2002, 2022). Abroad, with its times doubled on a 12-month look-back, it added about 1 point a year in 5 of 9 markets and cost 1; most of the gain is in 2003, 2009 and 2020: on probation.' +
      ' Now: SPY is ' + pc(X.spyOffHigh) + ' from its 1-year high and ' + pc(X.spyVsAvg) + ' against its ' + X.up + '-day average' + (X.lastOn ? '; last on ' + f(X.lastOn) : '') + '.</span>';
  }
  function hotcommNote(RT) {   // the hot-commodity buy skip (rule 16)
    var H = RT && RT.hotcomm;
    if (!H) return '';
    var pc = function (x) { return x == null ? '–' : (x >= 0 ? '+' : '−') + Math.abs(x * 100).toFixed(0) + '%'; };
    var cu = H['HG=F'] || {}, oil = H['CL=F'] || {};
    var st = H.missing ? '<b class="neg">off tonight: no copper / oil prices</b>' : (cu.hot || oil.hot) ? '<b>ON</b> for ' + [cu.hot ? 'metals' : '', oil.hot ? 'energy' : ''].filter(Boolean).join(' and ') : 'off';
    return '<br><span class="' + ((cu.hot || oil.hot) ? 'pos' : 'muted') + '"><b>16. Hot-commodity buy skip</b> (default since Nov 2, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> No new buy of a metals or energy stock while its commodity is up ' + Math.round(H.jump * 100) + '% or more over the last 6 months (copper for metals, steel and mining, crude oil for energy); a stock already held is kept, and the skipped stock’s slot stays in cash, as with the fading filter. At the top of a commodity boom the strongest stocks are the miners and drillers, just before the commodity breaks. Now: copper ' + pc(cu.change) + ', oil ' + pc(oil.change) + ' over 6 months' + (H.blocked && H.blocked.length ? '; skipped near the top of the list: ' + H.blocked.map(esc).join(', ') : '') + '. See rule 15 for the figures.</span>';
  }
  function jobwarnNote(RT) {   // the unemployment step-aside (rule 17)
    var J = RT && RT.jobwarn;
    if (!J) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var st = J.missing ? '<b class="neg">not checked tonight: no unemployment data</b>' : J.active ? '<b>ON: the plan holds the haven pick, not stocks</b>' + (J.left != null ? ' (' + J.left + ' more session' + (J.left === 1 ? '' : 's') + ')' : '') : J.on ? 'both conditions hold, but the plan is out of stocks anyway' : 'off';
    var lg = (J.log || []).map(function (r) { return f(r[0]) + (r[1] !== r[0] ? '–' + f(r[1]) : ''); }).join(' · ');
    return '<br><span class="' + (J.active ? 'pos' : 'muted') + '"><b>17. Unemployment step-aside</b> (default since Nov 2, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> When the unemployment rate’s 3-month average is ' + J.th.toFixed(1) + ' points or more above its lowest of the year before (each month’s figure used from its release) while SPY is under its ' + J.ma + '-day average, the plan holds the haven pick for ' + J.hold + ' sessions from the first close where both are true. A rising unemployment rate is one of the earliest signs of a recession; with the market already weak it marked the 2001–02 and 2008 bear markets. On its own it acted 23 times since 2000 and was ahead in only 3 years and behind in 4; at 0.5 points it lost, and the backtest uses today’s revised figures. See rule 15 for the figures. Since Nov 3, 2026 it never moves a break re-entry day (rule 10) out of stocks: unemployment figures lag, and in 2020 and 2002 it held the plan in bonds after the re-entry signal had caught the turn. With this order, and the lower-high exit winning over the rebound rule (rule 7), the plan made 51.4% a year from 2000 vs 50.5%, ahead in 4 years and behind in none; on probation.' +
      ' Now: the rate is ' + (J.rise == null ? 'not known' : (J.rise >= 0 ? J.rise.toFixed(2) + ' points above' : Math.abs(J.rise).toFixed(2) + ' points under') + ' its low of the year before') + '; SPY is ' + (J.spyGap == null ? '–' : (J.spyGap >= 0 ? '+' : '−') + Math.abs(J.spyGap * 100).toFixed(1) + '% from its ' + J.ma + '-day average') + '.' +
      (lg ? ' Last held: ' + lg + ' (' + J.n + ' stretches since ' + SINCE + ').' : ' It has not acted since ' + SINCE + '.') + '</span>';
  }
  function resistNote(RT) {   // the resistance-line exit (rule 22)
    var E = RT && RT.resist;
    if (!E) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var L = E.line;
    var st = E.active ? '<b>ON: the plan holds ' + (E.log && E.log[0] && E.log[0].to === 'TLT' ? 'TLT' : 'cash') + '</b> instead of stocks' : E.armed ? '<b>ARMED</b>: SPY tested the line on ' + f(E.armed) + '; out on the first red candle closing lower under the line within ' + (E.redWait || 5) + ' sessions' : 'off';
    var rd = E.dd == null ? '' : ' Now: SPY is ' + (-E.dd * 100).toFixed(1) + '% under its 1-year high (needs within ' + Math.round(E.near * 100) + '%); its worst day of the last two weeks was ' + (E.worstDay * 100).toFixed(1) + '% (needs ' + Math.round(E.drop * 100) + '%+ down); ' +
      (L ? 'tonight it tested a falling line from ' + f(L.fromDate) + ' with ' + L.touches + ' touches, at ' + L.at.toFixed(2) + ', and closed under it.' : 'no falling line with ' + E.touches + '+ touches was tested tonight.');
    var lg = (E.log || []).map(function (x) { return f(x.date) + (x.back ? ' (back ' + f(x.back) + ')' : ' (still out)'); }).join(' · ');
    return '<br><span class="' + (E.active ? 'neg' : 'muted') + '"><b>22. Resistance-line exit</b> (default since Nov 13, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> On a week’s last close, while SPY is within ' + Math.round(E.near * 100) + '% of its highest close of the last year and one of the last 10 sessions fell ' + Math.round(E.drop * 100) + '% or more, SPY comes back up to a clearly falling line through its lower highs (falling at least 0.03% a day, touched ' + E.touches + '+ times, never closed more than 0.6% above) and closes under it. That arms the exit: out on the first red candle (closing under its open and under the day before) still under the line, within ' + (E.redWait || 5) + ' sessions; where the plan holds stocks it holds TLT if TLT is up over 3 months, else cash (nothing bought), until a daily close 0.3% over the line, or ' + E.maxWeeks + ' weeks at most. ' +
      'Your idea from SPY’s chart on Nov 13, 2026, with the human-review lesson “act early in a pullback near the highs”; the clearly falling line, the red candle and the way back on a break are your reading of the past signals (Nov 14, 2026). On the real S&amp;P 500 member lists the plan made ' + RESIST_AUDIT + '. It fired 4 times since 2000 with the plan in stocks (Mar 2000, Dec 2007, Nov and Dec 2011), all helped; the flat Sep 2024 line no longer counts. Abroad (9 markets, the foreign plan) it is about even (+0.01 / −0.25 points a year), where the first version lost (−0.23 / −0.58). Without the near-the-high condition all 144 versions tried did worse than the plan (the same picture after a crash was the start of a rebound): very few cases, on probation.' + rd +
      (lg ? ' Stretches: ' + lg + '.' : ' No signal since ' + f(E.since) + '.') + '</span>';
  }
  function candleNote(RT) {   // the candle re-entry rule (rule 19)
    var E = RT && RT.candle;
    if (!E) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var st = E.active ? '<b>ON: the plan holds the Boost list</b> over the other rules' + (E.left != null ? ' (' + E.left + ' more session' + (E.left === 1 ? '' : 's') + ')' : '') : E.onNext ? 'in force, but the plan holds stocks anyway' : 'off';
    var rd = E.dd == null ? '' : ' Now: SPY is ' + (E.dd * 100).toFixed(1) + '% under its 1-year high (needs ' + Math.round(E.drop * 100) + '%' + (E.cap ? '–' + Math.round(E.cap * 100) + '%' : '+') + '); the last two days were ' + (E.reds ? 'both red' : 'not both red') + (E.reds ? (E.fresh ? ' and made a fresh ' + E.low + '-day low' : ', but not at a fresh ' + E.low + '-day low') : '') + '; today ' + (E.above ? 'closed above both of their opens' : 'did not close above both red opens') + '.';
    var lg = (E.log || []).map(function (d) { return f(d); }).join(' · ');
    return '<br><span class="' + (E.active ? 'pos' : 'muted') + '"><b>19. Candle re-entry</b> (default since Nov 5, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> After SPY has fallen ' + Math.round(E.drop * 100) + '% or more' + (E.cap ? ' (but no more than ' + Math.round(E.cap * 100) + '%, since Nov 7, 2026)' : '') + ' under its highest close of the last year, two red days (close under open) that make a fresh ' + E.low + '-day closing low, then a day that closes above the opens of both, put the plan in the Boost list for ' + E.hold + ' sessions (two weeks) whatever the other rules say, the price-break rule included; then the plan goes back to its usual rules. One day undoing two days of selling at a fresh low, well into a drop, has marked the turns of Oct 2002, Nov 2011, Mar 2020 and Oct 2022 (it also fired three times in 2008, when the drop went on). ' +
      'On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 59.1% without it, 61.9% vs 60.0% from 2010, 82.0% vs 79.7% from 2016 and 122.5% vs 118.1% from 2020, worst drop −25% vs −27%, ahead in 6 years and behind in 2 (t-stat 1.1); 20 of 27 nearby settings (an 8–12% drop, a 15- to 30-day low, 1 to 3 weeks held) were ahead from every start, all 9 at 12%. It fired about 20 times since 2000 and October 2022 carries most of the gain; at a 10% drop it also fired in April 2025 and lost. Looser versions (any such day in a 10–15% drop, or under the 150-day average) bought back into the 2008 crash and lost 4–7 points a year: on probation. The mirror image (two green days, then a red day closing below both, at a lower high) and a long-wicked red day near a high followed by a lower close were tested as exits and lost 7–25 points a year. ' +
      'The 30% cap (Nov 7, 2026): replayed in six markets abroad (UK, Germany, France, Canada, Australia, Hong Kong, 2005–2026) the rule cost points in all six, mostly by buying back in during the 2008 crash 30–50% down. Of 9 stricter versions only the cap was ahead both in the US (54.3% a year from 2000 vs 54.1%, the same from 2010 / 2016 / 2020, worst drop −26%; it skips Jul 2002 and Mar 24, 2020) and abroad (+0.5 points a year on average, ahead in 4 markets, behind in none). Abroad the rule is still a little worse than none, so it stays on probation.' + rd +
      (lg ? ' Signals: ' + lg + ' (' + E.n + ' since ' + SINCE + ').' : ' No signal since ' + SINCE + '.') + '</span>';
  }
  function crashCandleNote(RT) {   // the crash-bottom candle (rule 26)
    var E = RT && RT.candle && RT.candle.r26;
    if (!E) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var on = E.left != null && RT.candle.active;
    var st = on ? '<b>ON: the plan holds the Boost list</b> over the other rules (' + E.left + ' more session' + (E.left === 1 ? '' : 's') + ')' : E.left != null ? 'in force, but the plan holds stocks anyway' : 'off';
    var rd = E.dd == null ? '' : ' Now: SPY is ' + (E.dd * 100).toFixed(1) + '% under its 1-year high (needs ' + Math.round(E.drop * 100) + '%+); of the last three days ' + (E.reds ? 'two or more were red' : 'fewer than two were red') + (E.fresh ? ', at a fresh ' + E.freshN + '-day low' : ', not at a fresh ' + E.freshN + '-day low') + '; today ' + (E.green ? (E.longer ? 'was green and longer than each' : 'was green but not longer than each') : 'was not green') + ' and ' + (E.above ? 'closed above all three highs' : 'did not close above all three highs (it needs a close over ' + E.need.toFixed(2) + ')') + '.';
    var lg = (E.log || []).map(function (d) { return f(d); }).join(' · ');
    return '<br><span class="' + (on ? 'pos' : 'muted') + '"><b>26. Crash-bottom candle</b> (default since Nov 20, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> After SPY has fallen ' + Math.round(E.drop * 100) + '% or more under its highest close of the last year (no upper limit), three setup days with at least two red ones that make a fresh 10-day closing low, then a green day whose body is longer than each of theirs and that closes above all three of their highs (wicks included), put the plan in the Boost list for ' + E.hold + ' sessions (one week) whatever the other rules say, like rule 19; then the plan goes back to its usual rules. ' +
      'Your reversal shape from the charts you pasted (Nov 20, 2026), tightened by you to a longer green day closing above all three. On the real S&amp;P 500 member lists the plan made 60.3% a year from 2000 with it vs 59.1% without (to Nov 20, 2026, with complete volume data), the same −25% worst drop, no year worse. On SPY since 2000 it came 12 times after an 8% drop, up 67% of the time two weeks later (+2.8% on average). But the gain is one trade, the Mar 10, 2009 bottom, which rule 19’s 30% cap skips; the other signals came while the plan already held stocks. Closing above the bodies instead of the highs, or holding two weeks, took bad 2002, 2007 and 2022 entries; replacing rule 19 with it lost 2011 and 2022: on probation.' + rd +
      (lg ? ' Signals: ' + lg + ' (' + E.n + ' since ' + SINCE + ').' : ' No signal since ' + SINCE + '.') + '</span>';
  }
  var EARN_AUDIT = '59.1% a year from 2000 with rules 23 and 24 vs 56.4% without both, 59.9% vs 56.9% from 2010, 76.1% vs 73.8% from 2016 and 116.3% vs 111.5% from 2020, worst drop −25% vs −29%, ahead in 12 years and behind in 7 (to Nov 20, 2026, with complete volume data; the first run, on data missing volumes for 148 former members, said 64.4% vs 61.5%)';
  function earnsellNote(RT) {   // the near-high earnings sell (rule 23)
    var E = RT && RT.earnsell;
    if (!E) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var held = E.held || {}, names = Object.keys(held);
    var sells = names.filter(function (t) { return held[t].sell; }), watch = names.filter(function (t) { return !held[t].sell; });
    var st = sells.length ? '<b>sell at the next close: ' + sells.map(esc).join(', ') + '</b>' : watch.length ? '<b>on watch: ' + watch.map(function (t) { return esc(t) + ' (' + (held[t].chg * 100).toFixed(1) + '% on ' + f(held[t].date) + ', until ' + (held[t].until ? f(held[t].until) : '–') + ')'; }).join(', ') + '</b>' : 'no holding on watch';
    return '<br><span class="' + (sells.length ? 'neg' : watch.length ? 'pos' : 'muted') + '"><b>23. Near-high earnings sell</b> (default since Nov 14, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> A holding that went into its earnings report within ' + Math.round(E.near * 100) + '% of its highest close of the last year and closed ' + Math.round(E.drop * 100) + '% or more down on the report (the session the market first trades it) is on watch for ' + E.window + ' sessions; if it then closes ' + Math.round(E.confirm * 100) + '% or more down on a day, or under its lowest close since the report, it is sold at the next close (and can’t be bought back for 4 weeks). A stock near its high that falls on its report and keeps falling has usually started a longer slide (Apple in Jan 2006 fell 22% more after the sale), while one that dips on a report from lower down usually bounces. ' +
      'Your idea from the plan’s 2006 holdings (Nov 14, 2026). On the real S&amp;P 500 member lists the plan made ' + EARN_AUDIT + '; rule 23 alone 63.9% on the earlier data. A plain sell on any 3%+ earnings drop lost 2–4 points a year, and without the near-the-high condition it was behind from 2010; all 14 nearby settings tried (6-month or 2-year high, within 3–15%, a 2–5% drop, a 2–4% confirming day, 5–20 sessions) were ahead. Only 21 sales since 2005 (earnings dates start in 2004), US only: on probation.</span>';
  }
  function fallgroupNote(RT) {   // the falling stock-and-industry skip (rule 24)
    var G2 = RT && RT.fallgroup;
    if (!G2) return '';
    var bl = G2.blocked || [], ps = G2.passed || {}, pn = Object.keys(ps);
    var st = bl.length ? '<b>not buyable now: ' + bl.map(esc).join(', ') + '</b>' : 'no stock near the top of the list is skipped';
    return '<br><span class="' + (bl.length ? 'pos' : 'muted') + '"><b>24. Falling stock-and-industry skip</b> (default since Nov 14, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> No new buy of a stock whose daily chart makes lower highs and lower lows while its industry (an equal-weight index of its S&amp;P 500 peers) does the same and is down over 2 months, unless the stock is at an extreme low (14-day RSI under 30, or 10%+ under its 20-day average), at its channel low (the line through its last two swing lows), or has closed above its down channel (the line through its last two swing highs); the next stock in the ranking is bought instead. A stock already held is kept. ' +
      'Your reading of the plan’s losing buys (AMD 2001, NVDA 2022) and of the ones that should still be bought (Wells Fargo in Mar 2009 after it broke its down channel; Royal Caribbean in Jan 2023 at a low). See rule 23 for the figures with both; alone it was 62.0% vs 61.5% from 2000 with only 13 skips: on probation.' + (pn.length ? ' Near the top of the list, falling but buyable: ' + pn.map(function (t) { return esc(t) + ' (' + esc(ps[t]) + ')'; }).join(' · ') + '.' : '') + '</span>';
  }
  function volsellNote(RT) {   // the heavy-volume selling rule (rule 18)
    var V = RT && RT.volsell;
    if (!V) return '';
    var held = V.held || {}, names = Object.keys(held);
    var pc = function (x) { return x == null ? '–' : (x >= 0 ? '+' : '−') + Math.abs(x * 100).toFixed(1) + '%'; };
    var sells = names.filter(function (t) { return held[t].sell; });
    var st = sells.length ? '<b>sell at the next close: ' + sells.map(esc).join(', ') + '</b>' : 'no holding hit';
    var gate = V.ma ? ' Since Nov 3, 2026 the sell acts only while SPY closes at or above its ' + V.ma + '-day average (in a falling market a heavy-volume drop is often panic near a bottom): 50.5% a year from 2000 vs 50.0% without the limit, 55.1% vs 53.6% from 2010, 72.4% vs 71.0% from 2016 and 105.1% vs 104.4% from 2020, the same −27% worst drop; the 100- and 200-day averages agreed, but the t-stat is only 0.6, so on probation. Tonight SPY is ' + (V.spyGap == null ? 'not known against its average' : pc(V.spyGap) + ' against it') + ': the sell part is <b>' + (V.rising === false ? 'paused' : 'on') + '</b>. ' : '';
    var by = names.map(function (t) { var h = held[t]; return '<b>' + esc(t) + '</b> ' + pc(h.chg) + ' on ' + (h.ratio == null ? '–' : h.ratio.toFixed(1) + '×') + ' volume' + (h.heavyDown ? ' (heavy-volume down close ' + esc(h.heavyDown) + ')' : ''); }).join(' · ');
    return '<br><span class="' + (sells.length ? 'pos' : 'muted') + '"><b>18. Heavy-volume selling</b> (default since Nov 3, 2026, on probation): ' + st + '.</span>' +
      '<span class="muted"> A holding that closes ' + Math.round(V.drop * 100) + '% or more down on ' + V.k + '× or more its average volume of the 50 sessions before is sold at the next close (and can’t be bought back for 4 weeks), and no stock is bought within ' + V.win + ' sessions of a down close on ' + V.k + '×+ volume: heavy selling on big volume is often big holders leaving. On the real S&amp;P 500 member lists (Nov 3, 2026) the plan made 60.4% a year from 2000 vs 56.9% without it, 61.9% vs 59.7% from 2010, 82.0% vs 78.9% from 2016 and 122.5% vs 121.2% from 2020, worst drop −25% vs −27% (ahead in 14 years, behind in 10). 10 of 12 nearby settings were ahead from 2000, but the t-stat is only 1.2, a few trades in 2005, 2007, 2013 and 2025 carry it, and it was the best of 30 combinations tried: on probation.' + gate +
      (by ? ' Tonight: ' + by + '.' : '') + (V.blocked && V.blocked.length ? ' Not buyable now near the top of the list: ' + V.blocked.map(esc).join(', ') + '.' : '') + '</span>';
  }
  function vwCard(C, f, pc, vs) {   // the weighting's probation check: weighted vs equal parts at each trade
    if (!C) return '';
    vs = vs || 'equal weights';
    var rows = (C.rows || []).slice(0, 6).map(function (r) { return f(r.d) + (r.open ? ' (open)' : '') + ': ' + pc(r.w) + ' vs ' + pc(r.eq) + (vs === 'equal weights' ? ' equal' : ' without it'); }).join(' · ');
    var v = C.verdict === 'review: remove' ? '<b class="neg">It trails ' + vs + ' by more than the backtest’s 1-in-10 worst year: review it for removal.</b>' :
      C.verdict === 'keep' ? 'A year in, it is within the backtest’s range: keep.' :
      'Too early: it is judged after a year (' + C.days + ' days so far); trailing ' + vs + ' by more than the backtest’s 1-in-10 worst year (' + (C.past && C.past.p10 != null ? pc(C.past.p10) : '–') + ') → review it for removal.';
    var bt = C.past && C.past.years ? ' This scanner’s own replay before the start: the weighting was ahead over ' + C.past.aheadYears + ' of ' + C.past.years + ' one-year spans (median ' + pc(C.past.median) + ').' : '';
    return '<br><span class="muted"><b>Probation check</b> (since ' + f(C.since) + '): ' + C.trades + ' trade' + (C.trades === 1 ? '' : 's') + (C.trades ? ', ahead ' + C.won + ', behind ' + C.lost + ', ' + pc(C.edge) + ' vs ' + vs + ' so far' : '') + (rows ? ' (' + rows + ')' : '') + '. ' + v + bt + '</span>';
  }
  function feddayCard(C, f) {   // the hold's probation check: did waiting pay on each decision day?
    if (!C) return '';
    var pc = function (x) { return (x >= 0 ? '+' : '−') + Math.abs(x * 100).toFixed(2) + '%'; };
    var rows = (C.live || []).map(function (r) {
      return f(r.d) + ' (decision ' + (r.decision ? f(r.decision) : 'ahead') + '): ' + (r.won == null ? 'waiting' :
        'stocks ' + pc(r.stocks) + ' vs ' + esc(r.haven || 'haven') + ' ' + pc(r.havenRet) + ' → <b class="' + (r.won ? 'pos">paid' : 'neg">cost') + '</b>');
    }).join(' · ');
    var v = C.verdict === 'review: remove' ? '<b class="neg">Lost ' + C.lost + ' of its first ' + C.first + ': review it for removal.</b>' :
      C.verdict === 'keep' ? 'Passed its first ' + C.first + ' (' + C.won + ' paid, ' + C.lost + ' cost).' :
      'Too early: it is judged once its first ' + C.first + ' live cases are in (' + C.limit + ' or more losses → review it for removal).';
    var bt = C.past && C.past.n ? ' This scanner’s own replay (on the stocks it tracks today, not the member lists at each date): waiting paid ' + C.past.won + ' of ' + C.past.n + ' times, ' + pc(C.past.avg) + ' on average' +
      ((C.past.rows || []).length ? ' (' + C.past.rows.map(function (r) { return f(r.decision) + ' ' + pc(r.edge); }).join(' · ') + ')' : '') + '.' : '';
    return '<br><span class="muted"><b>Probation check</b> (since ' + f(C.since) + '): ' + (rows || 'it has not acted yet') + '. ' + v + bt + '</span>';
  }
  function whyOut(RT, W, out) {   // short bullet reasons for the out-of-stocks pick on the plan card
    var li = [], f = function (d) { return fmtDate(d, { weekday: 'short', month: 'short', day: 'numeric' }); };
    var nm = { TLT: 'Treasuries (TLT)', GLD: 'gold (GLD)', CASH: 'cash', DBMF: 'managed futures (DBMF)', BIL: 'T-bills' };
    if (RT.mode === 'boost' && W && W.half) {
      if (W.n != null) li.push('<b>Choppy market:</b> ' + W.lost + ' of the last ' + W.n + ' stock sales (6 months) lost money, ' + Math.round((W.share || 0) * 100) + '%; ' + Math.round(W.loss * 100) + '% or more turns the whipsaw switch on.');
      var bad = (W.sales || []).slice(0, 8).filter(function (r) { return r[4] != null && r[4] < 0; }).sort(function (a, b) { return a[4] - b[4]; }).slice(0, 3);
      if (bad.length) li.push('<b>Recent losers:</b> ' + bad.map(function (r) { return esc(r[1]) + ' <span class="neg">' + pct(r[4]) + '</span>'; }).join(', ') + '.');
      if (W.chg) li.push('<b>Why ' + esc(out) + ':</b> over 3 months ' + W.assets.map(function (t) { return esc(t) + ' ' + (W.chg[t] == null ? '–' : pct(W.chg[t])) + (W.weekly && W.weekly[t] === 'down' ? ' (downtrend)' : ''); }).join(', ') +
        (out === 'DBMF' ? ': neither is up, so ' + nm.DBMF + ', which can make money in a trend either way, instead of cash (no T-bills).' : out === 'CASH' ? ': none is up, so cash.' : ': ' + esc(out) + ' is the strongest one that is up.'));
      li.push('<b>Back to stocks:</b> when a Friday check finds under ' + Math.round(W.loss * 100) + '% of recent sales lost money' + (W.previewOn === false ? ' (it would already today)' : '') + '.');
    } else {
      var last = (RT.log || [])[0], why = { rotate: 'SPY is in a daily downtrend and ' + esc(RT.mode) + ' has been leading', exit: 'SPY is below its 150-day average in a weekly downtrend', 'switch': 'SPY is below its 150-day average in a weekly downtrend', pricebreak: 'SPY broke below a falling 100-day average', stretchwarn: 'warning signs while SPY is stretched far above its trend', jobwarn: 'unemployment is rising while SPY is under its 150-day average', resist: 'SPY was turned back at a falling resistance line' };
      li.push('<b>Out of stocks:</b> ' + (last && why[last[3]] || 'the rotation rules say so') + '.');
      var B = RT.noBills;
      if (B && B.pct && (out === 'DBMF' || out === 'CASH')) li.push('<b>Why ' + esc(out) + ':</b> over 3 months ' + B.assets.map(function (t) { return esc(t) + ' ' + pct(B.pct[t]); }).join(', ') + '; bonds or gold only if up, else ' + nm.DBMF + ', never T-bills.');
      li.push('<b>Back to stocks:</b> when that rule ends.');
    }
    var td = (W && W.trade) || RT.trade;
    if (td) li.push('<b>Trade:</b> ' + f(td) + ', 3:30–4:00 pm ET, at the close.');
    return '<details class="why"><summary>Why ' + esc(out) + '? (' + li.length + ' reasons)</summary><ul>' + li.map(function (x) { return '<li>' + x + '</li>'; }).join('') + '</ul></details>';
  }
  function whipNote(RT) {   // the whipsaw switch: rule, reading now, recent sales, log
    var W = RT && RT.whip;
    if (!W) return '';
    var full = (W.part == null ? 0.5 : W.part) >= 1;
    var nm = { TLT: 'Treasuries', GLD: 'gold', SPY: 'SPY', BIL: 'T-bills', CASH: 'cash', DBMF: 'DBMF (managed futures)' };
    var chg = W.assets.map(function (t) { return esc(t) + ' ' + (W.chg[t] == null ? '–' : pct(W.chg[t])) + (W.weekly[t] === 'down' ? ' <span class="muted">(weekly downtrend, skipped)</span>' : ''); }).join(' · ');
    var lg = (W.log || []).map(function (r) { return fmtDate(r[0], { month: 'short', day: 'numeric', year: 'numeric' }) + (r[1] !== r[0] ? '–' + fmtDate(r[1], { month: 'short', day: 'numeric', year: 'numeric' }) : '') + (r[2] ? ' (' + esc(r[2]) + ')' : ''); }).join(' · ');
    var sl = (W.sales || []).slice(0, 8).map(function (r) { return esc(r[1]) + ' <span class="' + (r[4] < 0 ? 'neg' : 'pos') + '">' + (r[4] == null ? '–' : pct(r[4])) + '</span>' + (r[5] ? ' <span class="muted">(skipped by the filter, counted)</span>' : ''); }).join(' · ');
    var G = W.regime || {};
    var now = W.on ? (RT.mode !== 'boost' ? 'on, but the plan is out of stocks, so it has nothing to split'
      : W.half ? (full ? '100% <b>' + esc(W.half) + '</b> (' + esc(nm[W.half] || W.half) + ')' : 'half the Boost list, half <b>' + esc(W.half) + '</b> (' + esc(nm[W.half] || W.half) + ')')
      : G.on ? '100% the Boost list: the check is on, but rates and gold are both rising, so the switch stands aside' : '100% the Boost list') : '100% the Boost list';
    var reg = G.rate != null ? ' <b>Rate/gold regime:</b> 10-year yield ' + G.rate.toFixed(2) + '% (' + (G.rate0 != null ? G.rate0.toFixed(2) + '% ' + G.look + ' sessions ago' : 'no earlier reading') + '), gold ' + (G.goldChg == null ? '–' : pct(G.goldChg)) + ' over the same 3 months → ' +
      (G.on ? '<span class="pos">both rising</span>: the switch stands aside and the plan stays fully in the Boost list (bonds tend to lose while rates climb)' : 'not both rising: the switch works as usual') +
      '. <span class="muted">Added Oct 10, 2026. On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 60.5% without it, 61.9% vs 61.2% from 2010, 82.0% vs 80.8% from 2016 and 122.5% vs 119.7% from 2020; the same worst drop from 2000 (t-stat −0.2 on monthly returns from 2000). Level from 2000, a small gain from later starts, on probation until live results back it. Both rising on ' + G.daysOn + ' of ' + G.days + ' sessions since ' + SINCE + '.</span>' : '';
    return '<br><b>3. Whipsaw switch ' + (W.on ? '<span class="neg">ON</span>' : 'off') + ':</b> at each week’s last close, of the stocks the Boost list sold in the last ' + W.look + ' sessions (6 months; at least ' + W.need + ' sales), if ' + Math.round(W.loss * 100) + '% or more were sold below their buy price, momentum is whipsawing: until a later week’s check finds otherwise, ' + (full ? 'the whole account' : 'half of it (the rest stays in the Boost list)') + ' goes into whichever of ' + W.assets.join(', ') + ' is up most over the last ' + W.pctLook + ' sessions (3 months), skipping any in a weekly downtrend (if none is up, the stronger of TLT / GLD over 3 months if it is up, else cash). ' +
      (full ? '<span class="muted">Until Oct 16, 2026 only half the account moved. On the old member lists moving all of it made 42.9% a year from 2000 vs 42.0% (worst drop −34% either way), 45.6% vs 44.1% from 2010, 54.6% vs 53.8% from 2016 and 80.5% vs 78.1% from 2020 (−23% vs −27%); most of the gain came in 2011 and 2016 (and it gave back 6 points in 2015), month by month it is not proven (t 0.9), and in Japan, the UK, Germany, India and Hong Kong it was up in two and down in three (within about a point), so it is on probation.</span> ' : '') +
      'Since Oct 16, 2026 the check counts the Boost list with the fading-energy filter off: a stock the filter skipped counts as if it had been bought and later sold, and an empty slot is not a sale, so the filter changes which stocks are bought, never when the switch steps out. ' +
      '<b>Now:</b> ' + now + (W.trade ? ' — <b>trade at the close on ' + fmtDate(W.trade, { weekday: 'short', month: 'short', day: 'numeric' }) + '</b>' : '') + '. ' +
      'Boost-list sales in the last ' + W.look + ' sessions: ' + W.n + ', ' + W.lost + ' at a loss' + (W.share != null ? ' (' + Math.round(W.share * 100) + '%; ' + Math.round(W.loss * 100) + '% switches it on)' : '') + (W.previewOn !== W.on ? ' — if the week ended today it would turn <b>' + (W.previewOn ? 'on' : 'off') + '</b>' : '') + '. ' +
      '3-month change: ' + chg + (W.pick ? ' → it would go into <b>' + esc(W.pick) + '</b>' : '') + '. ' +
      (sl ? 'Recent sales: ' + sl + '. ' : '') +
      'On ' + W.daysOn + ' of ' + W.days + ' sessions since ' + SINCE + (lg ? '. Recent stretches: ' + lg : '') + '. ' +
      reg + ' ' +
      '<span class="muted">It is on about 5% of the time (late 2008, late 2011, late 2015, late 2018, 2022). On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 60.1% without it, 61.9% vs 61.2% from 2010, 82.0% vs 79.5% from 2016 and 122.5% vs 117.5% from 2020; the same worst drop from 2000 (t-stat 0.1 on monthly returns from 2000). So it adds a little from every start, but month by month that is not proven. About 100 chop filters were tried before this one, so treat the small gain as luck and the smaller drops as the point.</span>';
  }
  function warnNote(RT) {   // information only: SPY falling below its average while bonds or gold rise
    if (!RT) return '';
    var lg = (RT.warnLog || []).map(function (r) { return fmtDate(r[0], { month: 'short', day: 'numeric', year: 'numeric' }) + (r[1] !== r[0] ? '–' + fmtDate(r[1], { month: 'short', day: 'numeric' }) : '') + ' (' + esc(r[2]) + ')'; }).join(' · ');
    return '<br><span class="' + (RT.warn ? 'neg' : 'muted') + '"><b>Downtrend warning ' + (RT.warn ? 'ON' : 'off') + '</b></span><span class="muted"> (information only, not traded): SPY’s daily chart in a downtrend (lower highs, lower lows), SPY below its ' + RT.ma + '-day average, and TLT or GLD rising' +
      (RT.warn ? ' — now: <b>' + esc(RT.warn) + '</b> is rising (up most over 6 months). The rule itself waits for its 15-session confirmation before switching; stepping aside earlier is your call.' : '.') +
      ' Tested as an automatic switch (straight into the rising asset) it fixed late 2018 (−3% instead of −15%) but cost about 2 points a year over 2000–2026, because most of these warnings were short dips. On ' + RT.warnDays + ' sessions since ' + SINCE + (lg ? '. Recent: ' + lg : '') + '.</span>' + breadthNote(RT) + warnCallNote(RT) + rsiNote(RT.rsiWarn) + trendNote(RT.trendWatch) + chopNote(RT.chop) + creditNote(RT.credit);
  }
  var WC_KEY = 'nibii-warncalls';
  function wcLoad() { try { return JSON.parse(localStorage.getItem(WC_KEY) || '{}') || {}; } catch (e) { return {}; } }
  function wcSave(o) { try { localStorage.setItem(WC_KEY, JSON.stringify(o)); } catch (e) {} }
  function warnCallNote(RT) {   // your own out / stay call on a warning day, scored 3 months later
    var WC = RT && RT.warnCalls, rec = (WC && WC.calls) || [], local = wcLoad(), day = D.asOf, mine = local[day] || null;
    var inRepo = {}; rec.forEach(function (r) { inRepo[r.d] = r.c; });
    var h = '<br><span id="warn-call"><b>Your call on the warning</b> <span class="muted">(recorded, not traded; scored 3 months later: “stay” earns what the plan made, “out” what half bonds, half gold made):</span> ';
    if (RT.warn) {
      var cur = (mine && mine.c) || inRepo[day];
      h += '<button type="button" class="wc-btn" data-wcall="out" aria-pressed="' + (cur === 'out') + '">Out: half bonds, half gold</button> ' +
           '<button type="button" class="wc-btn" data-wcall="stay" aria-pressed="' + (cur === 'stay') + '">Stay in stocks</button> ';
      var todo = {}; Object.keys(local).forEach(function (k) { if (inRepo[k] !== local[k].c) todo[k] = local[k]; });
      if (Object.keys(todo).length) {
        var body = 'Downtrend-warning call from the Top 5 dashboard. Leave the block below as-is: the Calls intake workflow records it in docs/my_calls.json and closes this issue.\n\n```json\n' + JSON.stringify({ warn: todo }) + '\n```\n';
        h += '<a class="wc-sub" target="_blank" rel="noopener" href="https://github.com/danreed001-droid/NIBII/issues/new?title=' + encodeURIComponent('calls warn ' + day) + '&body=' + encodeURIComponent(body) + '">Save it to the repo</a> <span class="muted">(opens a GitHub issue; press Submit)</span>';
      } else if (inRepo[day]) h += '<span class="muted">Recorded: <b>' + esc(inRepo[day]) + '</b>.</span>';
    } else h += '<span class="muted">The buttons appear on days the warning is on.</span>';
    if (WC && WC.n) h += ' <span class="muted">Your record: ' + WC.right + ' of ' + WC.n + ' scored calls right; $1 → ' + pct(WC.me, 0) + ' on your calls vs ' + pct(WC.stay, 0) + ' always staying in the plan and ' + pct(WC.out, 0) + ' always out.</span>';
    if (rec.length) h += ' <span class="muted">Calls: ' + rec.slice(0, 8).map(function (r) {
      return fmtDate(r.d, { month: 'short', day: 'numeric', year: 'numeric' }) + ' <b>' + esc(r.c) + '</b> ' + (r.done ? '(' + (r.right ? '✓' : '✗') + ' plan ' + pct(r.plan != null ? r.plan : r.spy) + ', bonds + gold ' + pct(r.duo) + ', SPY ' + pct(r.spy) + ')'
        : '(scored ' + fmtDate(r.due, { month: 'short', day: 'numeric' }) + '; so far plan ' + pct(r.plan != null ? r.plan : r.spy) + ', bonds + gold ' + pct(r.duo) + ')');
    }).join(' · ') + '.</span>';
    return h + '</span>';
  }
  function breadthNote(RT) {   // how broad the selloff is: a clue for your call, not a rule
    var B = RT && RT.breadth;
    if (!B || B.down == null) return '';
    var broad = B.down >= B.broad, cut = Math.round(-B.cut * 100), sh = Math.round(B.broad * 100);
    return '<br><span class="' + (RT.warn && broad ? 'neg' : 'muted') + '"><b>Breadth: ' + Math.round(B.down * 100) + '% of stocks</b> (of ' + B.n + ') are down ' + cut + '% or more over the last month' +
      (B.prev != null ? ' (' + Math.round(B.prev * 100) + '% yesterday)' : '') + ' — ' + (broad ? '<b>a broad selloff</b>' : 'a narrow one') + ' by the ' + sh + '% line.</span>' +
      '<span class="muted"> A clue for your call, not a rule: at the 32 warnings since 2001, broad selloffs favoured going out (bonds + gold beat the plan in 10 of 15) and narrow ones favoured staying (the plan won 13 of 17); March 2020 was the broadest and still rebounded hard. As an automatic rule it cost 1–7 points a year, so it stays information only.</span>';
  }
  __g("L515 document.addEventListener(click, function (e) { var b = e.", function () { document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-wcall]');
    if (!b) return;
    var o = wcLoad(); o[D.asOf] = { c: b.getAttribute('data-wcall'), note: '', at: new Date().toISOString() }; wcSave(o);
    var el = document.getElementById('warn-call'), RT = D.plan && D.plan.auto && D.plan.auto.rotation;
    if (el && RT) el.outerHTML = warnCallNote(RT);
  });
  });
  function rsiNote(W) {   // RSI(14) support-line break (information only)
    if (!W) return '';
    var lg = (W.log || []).map(function (r) { return fmtDate(r[0], { month: 'short', day: 'numeric', year: 'numeric' }) + ' <span class="muted">(SPY ' + (r[2] == null ? '–' : pct(r[2])) + ' vs 150-day)</span>'; }).join(' · ');
    return '<br><span class="' + (W.on ? 'neg' : 'muted') + '"><b>RSI support-line warning ' + (W.on ? 'ON' : 'off') + '</b></span><span class="muted"> (information only): SPY’s 14-day RSI closed below a support line drawn through its swing lows (at least 4 touching it, none clearly below) in the last 20 sessions, with SPY below or within 2% of its 150-day average' +
      (W.on ? ' — broke on ' + fmtDate(W.date, { month: 'short', day: 'numeric' }) + ' (line ' + W.line + ', RSI now ' + W.rsi + ', SPY ' + pct(W.gap) + ' vs its 150-day)' : (W.date ? '; last break ' + fmtDate(W.date, { month: 'short', day: 'numeric', year: 'numeric' }) : '')) +
      '. It fired before the August 2015 and October 2018 drops; as an automatic exit it made about 2 points a year less from 2000 (2018 −7% instead of −15%, but 2015 −15% instead of −6%), so it is a heads-up, not a trade.' + (lg ? ' Recent breaks: ' + lg + '.' : '') + '</span>';
  }
  function chopNote(C) {   // choppy-market watch: the plan moved the whole account 3+ times in the last 40 sessions (information only)
    if (!C) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var nm = function (h) { return h === 'boost' ? 'stocks' : h; };
    var mv = (C.moves || []).map(function (m) { return f(m[0]) + ' ' + esc(nm(m[1])) + '→' + esc(nm(m[2])); }).join(' · ');
    var sp = (C.spells || []).filter(function (s) { return s[1]; }).slice(-3).map(function (s) { return f(s[0]) + '–' + f(s[1]); }).join(' · ');
    return '<br><span class="' + (C.on ? 'neg' : 'muted') + '"><b>Choppy-market watch ' + (C.on ? 'ON' : 'off') + '</b></span><span class="muted"> (information only' + (C.on && C.since ? ', since ' + f(C.since) : '') + '): the default plan moved the whole account ' + C.n + ' time' + (C.n === 1 ? '' : 's') + ' in the last ' + C.look + ' sessions (on at ' + C.need + ')' + (mv ? ': ' + mv : '') + '.' +
      ' Flipping like this is how the plan loses in a sideways market: in late 2015 it made 17 moves in four months and lost 12% while SPY rose 7%. Tested as rules (Oct 20, 2026): holding at least 5 to 15 sessions after a move, holding the strongest of SPY, gold or bonds, holding the stocks, or sitting in cash or DBMF while all three move little; none beat simply following the plan, because the same flipping also starts real crashes (2008, 2020, 2022). So the plan keeps following its rules; this tells you when a run of small losses is likely. In the 2000–2026 backtest it was on about 30% of sessions; here, ' + C.daysOn + ' of ' + C.days + ' sessions since ' + SINCE + '.' + (sp ? ' Recent spells: ' + sp + '.' : '') + '</span>';
  }
  function creditNote(C) {   // credit watch: banks and junk bonds cracking before SPY (information only, mtl/credit.py)
    if (!C) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var p = function (x) { return (x * 100).toFixed(1) + '%'; };
    var sp = function (L) { return (L || []).slice(-3).map(function (s) { return f(s[0]) + '–' + (s[1] ? f(s[1]) : 'now'); }).join(' · '); };
    var st = C.on ? 'ON' : C.early ? 'early read ON' : 'off';
    return '<br><span class="' + (C.on || C.early ? 'neg' : 'muted') + '"><b>Credit watch ' + st + '</b></span><span class="muted"> (information only' + (C.on && C.since ? ', since ' + f(C.since) : C.early && C.earlySince ? ', since ' + f(C.earlySince) : '') + '): banks (' + esc(C.tickers[0]) + ') are ' + p(-C.banks) + ' under their 1-year high, junk bonds (' + esc(C.tickers[1]) + ', Vanguard’s high-yield fund) ' + p(-C.junk) + ', SPY ' + p(-C.spy) + '.' +
      ' It is on when banks are ' + Math.round(C.main.banks * 100) + '%+ and junk bonds ' + Math.round(C.main.junk * 100) + '%+ under their highs; the early read is ' + Math.round(C.earlyAt.banks * 100) + '% and ' + Math.round(C.earlyAt.junk * 100) + '% while SPY is still within ' + Math.round(C.spyNear * 100) + '% of its own high (they crack first).' +
      ' In 2007 banks and junk bonds topped in June, four months before the S&amp;P 500, and the early read came on Jul 24, 2007. Tested as rules (Oct 26, 2026): stepping out of stocks on it made 32–42% a year from 2000 against the plan’s 46%, because the plan’s own stocks often keep rising (energy into mid-2008), credit heals slowly (it stayed on through the 2009 and 2020 rebounds) and it also fires in 2001, 2011, 2016 and 2022. So it is a heads-up, not a trade. On ' + C.daysOn + ' of ' + C.days + ' sessions since 2000.' +
      (sp(C.spells) ? ' Recent spells: ' + sp(C.spells) + '.' : '') + (sp(C.earlySpells) ? ' Early read: ' + sp(C.earlySpells) + '.' : '') + '</span>';
  }
  function trendNote(T) {   // SPY trendline watch: a rising weekly line touched 3 or 4 times about evenly (information only)
    if (!T) return '';
    var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var tp = function (L) { return L.touches.map(function (t) { return f(t[0]); }).join(', '); };
    var L = T.line, B = T.last;
    var st = T.on ? 'ON' : 'off';
    var brk = B ? (T.on ? ' — SPY closed under its line on ' + f(B.date) + ' (line ' + B.level.toFixed(2) + ', close ' + B.close.toFixed(2) + '; the line ran through the ' + f(B.a[0]) + ' and ' + f(B.b[0]) + ' weekly lows, touched ' + tp(B) + ')' : '; last break ' + f(B.date)) : '';
    var now = L ? ' Line watched now: through the ' + f(L.a[0]) + ' and ' + f(L.b[0]) + ' weekly lows, touched ' + tp(L) + '; at ' + L.level.toFixed(2) + ' this week, SPY ' + T.close.toFixed(2) + ' (' + pct(L.gap) + ' vs the line).' : ' No line qualifies right now.';
    var lg = (T.log || []).map(function (r) { return f(r[0]); }).join(' · ');
    return '<br><span class="' + (T.on ? 'neg' : 'muted') + '"><b>SPY trendline warning ' + st + '</b></span><span class="muted"> (information only)' + brk + '. A rising line on SPY’s weekly chart through two swing lows at least ' + T.span + ' weeks (6 months) apart, touched 3 or 4 times about evenly: weeks whose low sits within 1% of the line, starting at its first point and reaching its second, the shortest gap at least half the longest. It fires on the first close under the line and stays on for ' + T.days + ' sessions; each line breaks once.' + now +
      ' As a two-week step out of stocks on top of Boost + rotation (old member lists) it fired 5 times since 2000 and made 37.4% a year from 2000 vs 37.8% for the plan (39.3% vs 39.2% from 2010, 46.1% vs 47.3% from 2016): it caught October 2014 (that year +11.5% instead of −3.6%) but cost 2000 and 2018, and stepping out again on a second break of the same line did worse, so it is a heads-up, not a trade.' + (lg ? ' Recent breaks: ' + lg + '.' : '') + '</span>';
  }
  function rotNote(RT, P) {   // the Boost + rotation explainer with today's readings
    var arw = function (l) { return l && l[0] ? (l[0] === 'up' ? 'up ▲' : l[0] === 'down' ? 'down ▼' : 'choppy') : '–'; };
    var gr = function (l) { return l && l[1] != null ? ' (gradient ' + l[1].toFixed(2) + ')' : ''; };
    var S = RT.spy, LH = S.lastHigh, why = { rotate: 'rotation', 'rotate-end': 'its uptrend broke', exit: 'downtrend exit', 'switch': 'best asset changed', above: 'SPY back above its average', steeper: 'SPY’s higher lows steeper', narrow: 'narrow-market cash week', 'narrow-end': 'cash week over', lowerhigh: 'lower-high exit', 'lowerhigh-end': 'two weeks out over', nobills: 'no T-bills: stronger of TLT / GLD, or cash', rebound: 'rebound rule: back in stocks', 'rebound-end': 'rebound rule over', reentry: 'break re-entry rule: back in stocks', 'reentry-end': 'break re-entry stay over', pricebreak: 'price-break rule: SPY broke its 100-day average', 'pricebreak-end': 'price-break stay over', stretchwarn: 'stretched-and-warned exit: dominoes down, SPY stretched', 'stretchwarn-end': 'stretched-and-warned stay over', jobwarn: 'unemployment step-aside: unemployment rising, SPY under its 150-day average', 'jobwarn-end': 'unemployment step-aside over', candle: 'candle re-entry (12–30% drop): back in stocks for two weeks', 'candle-end': 'candle re-entry stay over', resist: 'resistance-line exit: SPY closed under its falling line', 'resist-end': 'resistance-line exit over' };
    var Wn = RT.whip, wn = RT.mode === 'boost' && Wn && Wn.on && Wn.half ? (Wn.part == null ? 0.5 : Wn.part) : 0;
    var now = RT.mode !== 'boost' ? 'out of stocks, in <b>' + esc(RT.mode) + '</b> (' + esc(ROTN[RT.mode] || '') + ')'
      : wn >= 1 ? 'out of stocks by the whipsaw switch, the whole account in <b>' + (ROTN[Wn.half] || esc(Wn.half)) + '</b>'
      : wn ? Math.round(wn * 100) + '% in <b>' + esc(Wn.half) + '</b> (whipsaw switch), the rest in the <b>Boost 100% stock list</b>'
      : 'in the <b>Boost 100% stock list</b>';
    return '<b>Boost + rotation (the default):</b> the Boost 100% stock list (with its blow-off and surge exits), moved out of stocks when the charts say so; decided at any close and traded at the next close. ' +
      '<b>1. Rotation:</b> while SPY’s daily chart makes lower highs and lower lows, if TLT or GLD makes higher highs and higher lows with a steeper gradient than SPY (the line through its last two higher lows, scaled by its volatility), switch into whichever of them is up more over the last 6 months once it has led on more than ' + RT.confirm + ' of SPY’s downtrend sessions (counted only while SPY is in its downtrend; the count starts over once SPY has been out of its downtrend for more than ' + (RT.confirmGap || 10) + ' sessions); back to stocks the day its uptrend breaks. ' +
      '<b>2. Downtrend exit:</b> out of stocks when SPY’s weekly chart is in a downtrend whose last lower high sat below the ' + RT.ma + '-day average, SPY is below the average too, and the line through its last two weekly lower lows falls slowly (a grinding bear market, not a crash); then hold whichever of TLT / GLD is in an uptrend and up more over the last 6 months (if neither, the one up more over 3 months if it is up at all, else T-bills, which rule 6 swaps for gold, bonds or DBMF). The exit ends when SPY closes above its ' + RT.ma + '-day average, or SPY’s daily higher lows are steeper than TLT’s and GLD’s; then back to what rotation holds (usually stocks). ' +
      '<br><b>Now:</b> ' + now + (RT.trade ? ' — <b>switch at the close on ' + fmtDate(RT.trade, { weekday: 'short', month: 'short', day: 'numeric' }) + '</b> (from ' + esc(rotName(RT.held)) + ')' : '') + '. ' +
      'SPY daily ' + arw(S.daily) + gr(S.daily) + ', weekly ' + arw(S.weekly) + ', ' + pct(S.gap) + ' vs its ' + RT.ma + '-day average' +
      (LH ? '; last weekly swing high ' + LH.px.toFixed(2) + ' (' + esc(LH.label || '') + ', ' + fmtDate(LH.d) + (LH.ma ? ', average then ' + LH.ma.toFixed(2) : '') + ')' : '') + '. ' +
      RT.assets.map(function (t) { var c6 = RT.pickPct && RT.pickPct[t]; return t + ' daily ' + arw(RT.legs[t]) + gr(RT.legs[t]) + (c6 != null ? ', 6-month ' + pct(c6) : ''); }).join(' · ') + '.' +
      (RT.cand && RT.mode === 'boost' && RT.streak ? ' ' + esc(RT.cand) + ' has led for ' + RT.streak + ' sessions (more than ' + RT.confirm + ' needed).' : '') +
      ' Out of stocks on ' + RT.daysOut + ' of ' + RT.days + ' sessions since ' + SINCE + ', ' + RT.switches + ' switches. ' + (bt('rotation') && bt('boost100') ? 'Backtest since ' + TSINCE + ' (stocks in the S&amp;P 500 at the time): ' + pct(bt('rotation').annual, 1) + ' a year, worst drop ' + pct(bt('rotation').maxDD, 0) + ' vs ' + pct(bt('boost100').annual, 1) + ' and ' + pct(bt('boost100').maxDD, 0) + ' for Boost 100%. ' : '') +
      'Since Oct 26, 2026 the backtest uses the real day-by-day S&amp;P 500 member lists, with prices for former members (a few series that belonged to other companies left out). On them the current plan makes 64.4% a year from 2000 (39.9% after tax), worst drop −25%, Sharpe 1.67; 67.2% from 2010, 85.9% from 2016 and 128.9% from 2020 (Nov 14, 2026, with rules 22–24; 60.4% from 2000 on Nov 9, 2026, with all of the Nov 2–9 rules). The with-and-without figures in the rule notes are on these lists unless they say otherwise. ' +
      'In the 2000–2026 audit on the real member lists (0.15% slippage, 37%/20% tax; TLT / GLD spliced onto a Treasury fund / gold futures before they existed) $100,000 grew to about $793.7M after tax: 64.4% a year before tax (39.9% after), worst drop −25% (Nov 14, 2026, with the near-high earnings sell and the falling stock-and-industry skip, rules 23 and 24; $582.2M and 61.5% before them, with the resistance-line exit as reworked; $515.2M and 60.4% before it, Nov 9, 2026, with the Fed-day hold and all of the Nov 2–9 rules; $257.8M and 54.9% before the crash-rebound ranking, $240.1M and 54.3% with the 40% cap per stock, $235.6M and 54.1% before rule 19’s 30% cap, $195.7M and 52.6% before the run-up skip, $169.7M and 51.4% before the candle re-entry rule; $42.8M and 40.4% in the Oct 26 audit before them). On the old member lists (before Oct 26, 2026) it showed $58.9M after tax vs $5.17M for Boost 100%: 42.9% a year before tax (27.0% after) vs 24.5% (15.9%), worst drop −34% vs −63%; from 2010 45.6% vs 26.2%, from 2016 54.6%, from 2020 80.5% vs 53.3% (all with the surge exit below, the whipsaw switch with its rate/gold regime, TLT / GLD picked by their 6-month gain, the narrow-market cash week, the lower-high exit into gold or bonds on both its triggers, no T-bills (gold or bonds by their 3-month gain, else DBMF managed futures), the rebound rule and the fading-energy filter, whose skipped stocks the whipsaw check counts as if bought, and the whole account in the whipsaw switch’s asset; with plain cash instead of DBMF (the default until Oct 20, 2026) 42.4% and $54.9M; with half of it there 42.0% and $53.0M; without the filter 40.6% and $43.4M; without the rebound rule 41.1% and $47.0M; with T-bills 38.8% and $34.4M, worst drop −32%; with plain cash instead of T-bills 38.3% and $32.2M; with one stretch per lower high 37.9% and $30.4M; with T-bills in the lower-high exit 37.5% and $28.9M; without the lower-high exit 36.7% and $26.4M, worst drop −35%. Earlier steps, measured before the rebound rule: without the cash week as well 30.6% and $11.9M; with the old dip add 30.4% and $11.7M, so it was dropped; picking the steepest gradient instead 29.9% and $10.8M, without the regime 29.7% and $10.5M, without the half-switch 29.0% and $9.7M, before the surge exit 27.4% and $7.8M). Corrected Oct 13, 2026: two tickers (EP, CPWR) had been priced with the histories of other companies that reuse the symbols and are now left out, which took about 5 points a year off the 2000 figures. Since Oct 14, 2026 the cash week reads the equal-weight index from 2003, so the audit includes three 2006–07 cash weeks the first run missed (37.0% before). The thresholds were picked on that same history, so expect less: an overfitting test across 599 tested versions (run before the lower-high exit was added) puts a realistic plan at about 18–25% a year before tax. The 6-month pick also did better than the gradient pick when replayed in Japan, the UK, Germany, India and Hong Kong (UK 13.1% vs 11.2% a year).' +
      (RT.log && RT.log.length ? '<br><b>Switch log</b> (newest first): ' + RT.log.map(function (r) { return fmtDate(r[0], { month: 'short', day: 'numeric', year: 'numeric' }) + ' ' + esc(rotName(r[1])) + ' → <b>' + esc(rotName(r[2])) + '</b> <span class="muted">(' + esc(why[r[3]] || r[3] || '') + ')</span>'; }).join(' · ') + '. ' : '');
  }
  function familiesNote(RT, A) {   // every rule note, in the plan's five groups (Nov 3, 2026); numbers = the order the rules were added
    var fam = function (t, sub, body) { return '<br><br><b>' + t + '</b> <span class="muted">' + sub + '</span>' + body; };
    return '<br><br><b>The plan’s rules in five groups</b> <span class="muted">(each rule’s number is the order it was added; nothing here changes what the plan does)</span>' +
      fam('A. Pick', 'the strongest S&amp;P 500 stocks by their 6-month gain (leaving out the last month), checked each week: bought when in the top 5 and kept while they stay in the top 10 (the Boost list above); right after a crash, the stocks most likely to rebound first (rule 21).', crashrankNote(RT)) +
      fam('B. Weight', 'how the money is split among the five: more for strong buying volume, an earnings jump, or a stock near its high in a rising market; no stock above 50% (40% until Nov 7, 2026).', vwNote(RT) + earnNote(RT) + nearNote(RT)) +
      fam('C. Don’t buy', 'filters on new buys only (a stock already held is kept): fading runs, buy freezes, overheated commodity themes, stocks just hit by heavy selling (rule 18, below), in a falling market stocks that just shot up (rule 20), and stocks falling with their whole industry (rule 24).', fadeNote(A) + fractalNote(RT) + hotcommNote(RT) + runupNote(RT) + fallgroupNote(RT)) +
      fam('D. Sell early', 'a held stock sold before it drops out of the top 10: the blow-off and surge exits (the Boost list above), heavy-volume selling, and a confirmed earnings drop near the high (rule 23).', volsellNote(RT) + earnsellNote(RT)) +
      fam('E. Step out of stocks', 'when the market turns, the plan moves out of stocks into gold, bonds or managed futures, never T-bills, and back (rules 1 and 2 above, and these).', whipNote(RT) + narrowNote(RT) + lowerhighNote(RT) + noBillsNote(RT) + reboundNote(RT) + pricebreakNote(RT) + reentryNote(RT) + feddayNote(RT) + stretchwarnNote(RT) + jobwarnNote(RT) + candleNote(RT) + crashCandleNote(RT) + resistNote(RT));
  }
  function fadeNote(A) {   // the fading-energy filter on new buys (rule 8)
    var X = A && A.boostx, F = X && X.fade;
    if (!F) return '';
    var sk = F.skipped || [];
    var now = sk.length ? '<b>now: ' + sk.map(function (s) { return esc(s.t) + ' (#' + s.rank + ', volume ' + Math.round(s.vol * 100) + '%, swings ' + Math.round(s.swing * 100) + '%)'; }).join(', ') + ' not bought, ' + (sk.length === 1 ? 'its slot' : 'their slots') + ' in cash</b>'
      : 'none of the top 5 is fading now';
    return '<br><span class="' + (sk.length ? 'pos' : 'muted') + '"><b>8. Fading-energy filter</b> (default since Oct 16, 2026, on probation): ' + now + '.</span>' +
      '<span class="muted"> A top-5 stock isn’t bought while its trading volume over the last month is under ' + Math.round(F.vol * 100) + '% of the 5 months before and its daily swings are under ' + Math.round(F.swing * 100) + '% of its normal: a run that has gone quiet. Its slot stays in cash, not the next-ranked stock, until it drops out of the top 5 or picks up again; a stock already held is kept. ' +
      'In a study of the plan’s 1,384 buys since 2000, quiet picks trailed SPY by 10%+ about twice as often as the rest; skipping them for the next-ranked stock did not help (37.6% vs 37.8% a year), leaving the slot in cash did. ' +
      'The whipsaw switch reads the same list with the filter off: a skipped stock counts as if it had been bought and later sold, and an empty slot is never a sale, so the filter changes which stocks are bought, never when the switch steps out (counting the empty slot as a sale that did not lose had kept the switch off through most of the 2020 crash in a backtest started that January: −40% instead of −27%). ' +
      'On the real S&amp;P 500 member lists (Nov 9, 2026, against the current plan) the plan made 60.4% a year from 2000 vs 58.5% without it, 61.9% vs 59.3% from 2010, 82.0% vs 78.9% from 2016 and 122.5% vs 122.4% from 2020, the same worst drop (t-stat 0.8 on monthly returns from 2000). ' +
      'It did better in 7 of 10 separate test periods (worse in 2010–2013) and with every volume threshold from 60% to 100%, but did nothing in Japan, the UK, Germany, India and Hong Kong, and month by month the gain is not proven once the ~55 versions tried that day are counted, so treat it as on probation.</span>';
  }
  function bxNote(A) {   // the blow-off exit line under Boost 100% / Boost + cushion
    var X = A && A.boostx, m = X ? X.mult : 2;
    if (!X) return '';
    var on = (X.armed ? 'It is <b>on</b> now: SPY ' : 'It is <b>off</b> now: SPY ') + X.spy.toFixed(2) + ' vs its ' + X.ma + '-day average ' + X.spyMa.toFixed(2) + (X.since ? ' (' + (X.armed ? 'below' : 'above') + ' since ' + esc(X.since) + ')' : '') + (X.armed ? '.' : ', so holdings are kept through blow-offs.');
    return '<br><span class="muted">Blow-off exit: a holding is sold when its last month’s gain is more than ' + m + '× its gain over the 5 months before (it tends to give that back), and the slot goes to the next-ranked stock; it can come back after 4 weeks. ' +
      'It is switched on only in a weak market: while SPY closes below its ' + X.ma + '-day average (on in ' + X.armedWeeks + (A.cushion ? ' of ' + A.cushion.weeks : '') + ' weeks since ' + SINCE + '). In weak markets and rebounds, blow-offs fade; in steady uptrends selling them cost money. ' + on +
      ' Each holding now (last month ÷ prior 5 months, sells at ' + m + (X.armed ? '' : ' when on') + '): ' + X.holdings.map(function (t) { var r = X.ratio[t]; return esc(t) + ' ' + (r == null ? '–' : r.toFixed(2)); }).join(' · ') +
      (X.blown.length ? ' · this week it sells <b>' + X.blown.map(esc).join(', ') + '</b> on the exit' : '') + '.</span>' + surgeNote(X) + callNote(X);
  }
  function surgeNote(X) {   // the surge exit: a 5%+ up day on 4x+ volume -> sold a week later
    var G = X && X.surge;
    if (!G) return '';
    var md = { month: 'short', day: 'numeric' }, wd = { weekday: 'short', month: 'short', day: 'numeric' };
    function ev(e) { return esc(e.t) + ' ' + fmtDate(e.d, md) + ' (' + pct(e.up, 0) + ' on ' + e.x.toFixed(1) + '× volume)'; }
    var pend = (G.pending || []).map(function (e) { return '<b>' + ev(e) + ' → sells at the close on ' + fmtDate(e.sell, wd) + '</b>'; });
    return '<br><span class="muted">Surge exit (always on): a holding that closes ' + Math.round(G.up * 100) + '%+ up on at least ' + G.vol + '× its 50-day average volume is sold at the close ' + (G.delay + 1) +
      ' trading days later (decided ' + G.delay + ' sessions after the surge day), and the slot goes to the next-ranked stock. In the 2000–2026 audit it added about 1.6 points a year before tax (29.0% vs 27.4%; 2000–2024 alone 24.1% vs 23.2%; corrected data); ' +
      'selling the same day sold too early (2020), waiting 2–3 weeks gave the gain back. ' +
      (pend.length ? 'Scheduled: ' + pend.join(' · ') + '. ' : 'Nothing scheduled now. ') +
      (X.surged && X.surged.length ? 'Sold on it at this close: <b>' + X.surged.map(esc).join(', ') + '</b>. ' : '') +
      (G.log && G.log.length ? 'Recent surges while held: ' + G.log.slice(0, 6).map(ev).join(' · ') + '.' : '') + '</span>';
  }
  function callNote(X) {   // optional call sleeve: best-case pricing only, ~10% of the account split across the calls held
    var C = X.calls || {}, ts = X.holdings.filter(function (t) { return C[t]; });
    if (!ts.length) return '';
    var mo = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
    var bud = Math.round((X.callBudget || 0.1) * 100), sl = Math.round((X.callSleeve || 0.2) * 100);
    function q(c) {
      var Q = c.quote;
      if (!Q) return ' · live quote: none';
      if (Q.ok == null) return ' · live quote: no bid/ask right now (check at the open)';
      return ' · live: bid ' + Q.bid.toFixed(2) + ' / ask ' + Q.ask.toFixed(2) + ', IV ' + Math.round(Q.iv * 100) + '%, spread ' + Math.round(Q.spread * 100) + '% → ' + (Q.ok ? '<b>best case: yes</b>' : '<b>not best case: skip</b>');
    }
    return '<br><span class="muted"><b>Call sleeve</b> (' + sl + '% of the account; the cash part in T-bills): when a stock enters, buy a ~6-month call 20% above its price, sell it when the plan sells the stock. ' +
      '<b>Only at best-case pricing</b>: implied volatility at or below the max IV shown and bid/ask no wider than ' + Math.round((X.callSpread || 0.04) * 100) + '% of the mid; limit order at the mid, otherwise skip. ' +
      'Size: about ' + bud + '% of the account split across the calls you hold (1 call ' + bud + '%, 2 calls ' + bud / 2 + '% each, 5 calls ' + bud / 5 + '% each). ' +
      ts.map(function (t) { var c = C[t]; return '<b>' + esc(t) + '</b> $' + c.strike + ' call, ' + mo(c.expiry) + ': max $' + c.maxPrice.toFixed(2) + ' ($' + Math.round(c.maxPrice * 100).toLocaleString() + ' a contract), max IV ' + Math.round(c.maxIv * 100) + '%' + q(c); }).join(' · ') +
      '. The max price is modeled from the stock’s own volatility; the live check uses the option chain at the last update.</span>';
  }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function pct(x, dp) { if (x == null) return '–'; var v = x * 100, d = dp == null ? (Math.abs(v) >= 100 ? 0 : 1) : dp; return (v > 0 ? '+' : v < 0 ? '−' : '') + Math.abs(v).toFixed(d) + '%'; }
  function tone(x) { return x > 0 ? 'pos' : x < 0 ? 'neg' : ''; }
  function fmtDate(s, opts) { return new Date(s + 'T12:00:00Z').toLocaleDateString(undefined, opts || { month: 'short', day: 'numeric', year: 'numeric' }); }
  function el(tag, a) { var e = document.createElementNS(NS, tag); for (var k in a) e.setAttribute(k, a[k]); return e; }
  var ARW = { up: '▲', down: '▼', chop: '◆' };
  function trend(tr) { if (!tr) return '<span class="muted">–</span>'; return '<span class="tr" title="weekly / daily structure"><span>W <i class="' + (tr[0] || 'chop') + '">' + (ARW[tr[0]] || '·') + '</i></span><span>D <i class="' + (tr[1] || 'chop') + '">' + (ARW[tr[1]] || '·') + '</i></span></span>'; }
  function delta(n) { if (n == null) return '<span class="muted">new</span>'; if (n === 0) return '<span class="muted">–</span>'; return '<span class="' + (n > 0 ? 'pos' : 'neg') + '">' + (n > 0 ? '▲' : '▼') + Math.abs(n) + '</span>'; }
  var held = {}; __g("L648 D.holdings.forEach(function (h) { held[h.t] = 1; });", function () { D.holdings.forEach(function (h) { held[h.t] = 1; });
  });

  // masthead meta + freshness
  var gen; __g("L651 var gen = new Date(D.generatedAt);", function () { gen = new Date(D.generatedAt); });
  function ago() { var m = Math.floor((Date.now() - gen) / 60000), h = m / 60; return m < 60 ? m + ' min ago' : h < 48 ? Math.floor(h) + 'h ago' : Math.floor(h / 24) + ' days ago'; }
  function meta() {
    var h = (Date.now() - gen) / 3600000;
    $('meta').innerHTML = '<span><i class="dot ' + (h < 30 ? '' : h < 80 ? 'aging' : 'stale') + '"></i>Updated <b>' + ago() + '</b></span>' +
      '<span>Prices as of <b>' + fmtDate(D.asOf) + '</b></span>' +
      '<span>Last trade day <b>' + fmtDate(D.lastRebalance, { month: 'short', day: 'numeric' }) + '</b></span>' +
      (D.signalDay ? '<span>Trade <b>' + fmtDate(D.tradeDate, { weekday: 'short', month: 'short', day: 'numeric' }) + '</b>, 3:30–4:00 pm ET</span>'
        : '<span>Next signal <b>' + fmtDate(D.signalDate, { weekday: 'short', month: 'short', day: 'numeric' }) + '</b> → trade <b>' + fmtDate(D.tradeDate, { weekday: 'short', month: 'short', day: 'numeric' }) + '</b></span>') +
      '<span>Picks from the <b>' + (D.universe.sp || D.universe.total) + '</b> S&amp;P 500 stocks</span>' +
      marketPill() +
      (D.nextUpdateBy && Date.now() > Date.parse(D.nextUpdateBy) ? '<div class="data-issues neg" role="alert"><b>Not updated:</b> this page is from ' + fmtDate(D.asOf) +
        '’s close and the next nightly run is overdue (it failed, or GitHub skipped or paused it). Don’t trade on it until it updates; see Issues at the bottom.</div>' : '') +
      ((D.dataIssues || []).length ? '<div class="data-issues neg" role="alert"><b>Data problem:</b> ' + D.dataIssues.map(esc).join(' ') + '</div>' : '');
  }
  // the installed app keeps this page open in the background and shows it again as it was: when it comes back into
  // view (and every 15 minutes while open), look for a newer build of the page and reload to it
  function checkNewer() {
    if (!window.fetch || location.protocol === 'file:') return;
    fetch(location.pathname, { cache: 'no-cache' }).then(function (r) { return r.ok ? r.text() : ''; }).then(function (t) {
      var m = /"generatedAt":\s*"([^"]+)"/.exec(t);
      if (m && Date.parse(m[1]) > Date.parse(D.generatedAt)) location.reload();
    }).catch(function () {});
  }
  __g("L675 document.addEventListener(visibilitychange, function () { ", function () { document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'visible') checkNewer(); });
  });
  __g("L676 window.addEventListener(pageshow, function (e) { if (e.per", function () { window.addEventListener('pageshow', function (e) { if (e.persisted) checkNewer(); });
  });
  __g("L677 setInterval(function () { if (document.visibilityState === ", function () { setInterval(function () { if (document.visibilityState === 'visible') checkNewer(); }, 15 * 60000);
  });
  // market phase: bull run / correction / bear market (information only; no rule reads it)
  function marketPill() {
    var M = D.market; if (!M || !M.phase) return '';
    var tone = { 'bull run': 'pos', 'new bull run': 'pos', 'correction': 'warn', 'recovering': 'warn', 'bear market': 'neg' }[M.phase] || '';
    var name = M.phase.charAt(0).toUpperCase() + M.phase.slice(1);
    var bull = M.phase === 'bull run' || M.phase === 'new bull run';
    var tip = bull ? 'SPY ' + (M.dd < -0.0005 ? Math.abs(M.dd * 100).toFixed(1) + '% below its high, ' : 'at its high, ') + 'up ' + Math.round(M.up * 100) + '% from that bear-market low'
      : M.phase === 'correction' ? 'SPY ' + Math.abs(M.dd * 100).toFixed(1) + '% below its ' + fmtDate(M.high) + ' high'
      : 'SPY ' + Math.abs(M.dd * 100).toFixed(1) + '% below its ' + fmtDate(M.high) + ' high, up ' + Math.round(M.up * 100) + '% from its ' + fmtDate(M.low) + ' low';
    var since = M.since ? ' since <b>' + fmtDate(M.since, { month: 'short', day: 'numeric', year: 'numeric' }) + '</b>' : '';
    var signs = (M.signs || []).length ? '<div class="market-signs"><b>Early signs of a bottom</b> (information only; in backtests they also fired in bear-market rallies): ' +
      M.signs.map(function (x) { return esc(x.what) + ' (' + fmtDate(x.d, { month: 'short', day: 'numeric' }) + ')'; }).join('; ') + '</div>' : '';
    return '<span title="' + esc('Bear market: SPY 20%+ below its high. New bull run: up 20% from a bear-market low, until a new high. Correction: 10-20% below the high. Information only; the plan does not use it.') + '">Market <b class="' + tone + '">' + name + '</b>' + since + ' · ' + tip + '</span>' + signs;
  }
  __g("L692 meta();", function () { meta();
  }); __g("L692 setInterval(meta, 60000);", function () { setInterval(meta, 60000);
  });
  __g("L693 $(gen).textContent = built  + gen.toLocaleString();", function () { $('gen').textContent = 'built ' + gen.toLocaleString();
  });
  __g("L694 if (TRK && TRK.end) $(trk-end).textContent = fmtDate(TRK.e", function () { if (TRK && TRK.end) $('trk-end').textContent = fmtDate(TRK.end);
  });

  // rebalance banner
  __g("Lmine your holdings now (live)", function () { (function () {   // owner's ask, Dec 13, 2026: how what you actually hold did today (live), the session before, and pre-market / after hours
    var box = $('mine');
    if (!box || !window.fetch) return;
    // live prices: live.json on the `live` branch, written by .github/workflows/live-quotes.yml (Tiingo, Yahoo for the
    // pre-market and after hours). The job runs only when this page asks: on opening and every 5 minutes while it stays
    // open, if the prices are stale, with the GitHub token saved in this browser (the same one the calls sync uses)
    var L3 = D.last3, P = {}, X = {}, FU = null, qAt = 0, hold = null, label = '', updating = false, askErr = 0, tokOk = false, BUY = null, SOLD = null, MVD = '', MVT = '', SOLDT = '';   // BUY / SOLD: the move's buy and sale prices; MVD its date
    var LIVE = 'https://raw.githubusercontent.com/danreed001-droid/NIBII/live/live.json', GHA = 'https://api.github.com/repos/danreed001-droid/NIBII/';
    var TK = 'nibii-gh-token', DK = 'nibii-live-asked';
    function tok() { try { return localStorage.getItem(TK) || ''; } catch (e) { return ''; } }
    var A = D.plan && D.plan.auto, RT = A && A.rotation, BX = A && A.boostx;
    var NM = { TLT: 'Treasuries', GLD: 'gold', DBMF: 'managed futures', SPY: 'S&P 500' };
    var wd = { weekday: 'short', month: 'short', day: 'numeric' }, md = { month: 'short', day: 'numeric' };
    function planHold() {   // what the default plan holds now
      var W = RT && RT.whip;
      if (W && W.held) return [[W.held, 1]];
      if (RT && RT.mode && RT.mode !== 'boost' && /^[A-Z]{2,5}$/.test(String(RT.held || ''))) return [[RT.held, 1]];
      var st = BX && BX.vw && BX.vw.stocks;
      if (st && st.length) return st.map(function (x) { return [x.t, +x.w || 0]; });
      var h = (BX && BX.holdings) || [];
      return h.map(function (t) { return [t, 1 / h.length]; });
    }
    function nyDate(ms) { return new Date(ms).toLocaleDateString('en-CA', { timeZone: 'America/New_York' }); }
    function nyMin(ms) { var p = new Date(ms).toLocaleTimeString('en-GB', { timeZone: 'America/New_York', hour12: false }).split(':'); return (+p[0] % 24) * 60 + +p[1]; }
    function etMs(d, mins) {   // the instant of New York clock time `mins` after midnight on date d
      var g = Date.parse(d + 'T00:00:00Z') + (mins + 300) * 60000;
      return g - (nyMin(g) - mins) * 60000;
    }
    var CAL = D.mktCal || {}, OFF = CAL.off || [], EARLY = CAL.early || [];   // weekdays without trading and 1 pm closes (mtl/early_close.py)
    function tdg(d) { var w = new Date(d + 'T12:00:00Z').getUTCDay(); return w > 0 && w < 6 && OFF.indexOf(d) < 0; }
    function phase() {   // 'pre' 4:00-9:30, 'reg' 9:30-16:00 (13:00 on an early close), 'post' to 20:00 New York time on a trading day, 'night' 20:00-4:00 before one, else 'off'
      var n = Date.now(), m = nyMin(n), d = nyDate(n);
      if (m >= 1200) return tdg(new Date(Date.parse(d + 'T12:00:00Z') + 86400000).toISOString().slice(0, 10)) ? 'night' : 'off';   // the evening before a trading day
      if (m < 240) return tdg(d) ? 'night' : 'off';
      if (!tdg(d)) return 'off';
      return m < 570 ? 'pre' : m < (EARLY.indexOf(d) >= 0 ? 780 : 960) ? 'reg' : 'post';
    }
    function closes(t) {   // {date: regular close} from the nightly data, plus today's (live price or close) from live.json
      var o = {}, c = L3 && L3.c[t];
      if (c) L3.d.forEach(function (d, i) { o[d] = { p: c[i] }; });
      if (P[t]) Object.keys(P[t]).forEach(function (d) { if (!o[d] || P[t][d].live === false) o[d] = P[t][d]; });
      return o;
    }
    function pc(x) { return x == null || !isFinite(x) ? '<small>–</small>' : '<span class="' + (x > 0.00005 ? 'up' : x < -0.00005 ? 'dn' : '') + '">' + (x > 0 ? '+' : x < 0 ? '−' : '') + Math.abs(x * 100).toFixed(2) + '%</span>'; }
    function draw() {
      if (!hold) return;
      var CMP = ['SPY', 'QQQ'], ts = hold.map(function (h) { return h[0]; }).concat(CMP), cur = null, prev = null, xk = null;
      ts.forEach(function (t) { Object.keys(closes(t)).forEach(function (d) { if (!cur || d > cur) cur = d; }); });
      ts.forEach(function (t) { Object.keys(closes(t)).forEach(function (d) { if (d < cur && (!prev || d > prev)) prev = d; }); });
      var xo = function (x) { return x.d + (x.k === 'post' ? '2' : x.k === 'pre' ? '1' : '0'); };   // overnight, then pre-market, then after hours
      ts.forEach(function (t) { var x = X[t]; if (x && (!xk || xo(x) > xo(xk))) xk = x; });
      var early = function (x) { return x.k === 'pre' || x.k === 'night'; };   // before the session it leads into: against the last close
      if (xk && !((xk.k === 'post' && xk.d === cur) || (early(xk) && xk.d > cur))) xk = null;   // only the latest session's
      function row(t) {
        var o = closes(t), a = o[cur], b = o[prev], x = X[t], r = { t: t, px: a ? a.p : null, today: a && b ? a.p / b.p - 1 : null, prior: null, ext: null };
        var ds = Object.keys(o).sort(), i = ds.indexOf(prev);
        if (i > 0) r.prior = o[prev].p / o[ds[i - 1]].p - 1;
        if (xk && x && x.k === xk.k && x.d === xk.d) {
          var ref = xk.k === 'post' ? a : o[ds[ds.length - 1]];   // after hours: against that day's close; pre-market: against the last close
          if (ref) { r.ext = x.p / ref.p - 1; r.xpx = x.p; }
        } else if (xk && early(xk) && ds.length) {   // no trade yet this session: its latest price (after hours, else the close) vs the last close
          var lc = o[ds[ds.length - 1]], lp = x && x.k === 'post' && x.d === ds[ds.length - 1] ? x.p : lc && lc.p;
          if (lc && lp) { r.ext = lp / lc.p - 1; r.xpx = lp; r.old = 1; }
        }
        var now_ = r.xpx || r.px;   // its latest price: an extended-hours trade, else today's (or the last close)
        r.buy = BUY && BUY[t] > 0 && now_ ? now_ / BUY[t] - 1 : null;
        return r;
      }
      var rows = hold.map(function (h) { var r = row(h[0]); r.w = h[1]; return r; });
      var cmp = CMP.filter(function (t) { return !(hold.length === 1 && hold[0][0] === t); }).map(row);   // SPY and QQQ to compare
      var tw = 0; rows.forEach(function (r) { tw += r.w; });
      function tot(k) { var s = 0, w = 0; rows.forEach(function (r) { if (r[k] != null) { s += r.w * r[k]; w += r.w; } }); return w > 0 ? s / w : null; }
      var today = nyDate(Date.now()), ph = phase(), liveNow = cur === today && ph === 'reg' && rows.concat(cmp).some(function (r) { var o = closes(r.t)[cur]; return o && o.live; });
      var curL = !cur ? 'Latest close' : cur === today ? (liveNow ? 'Today · live' : 'Today') : fmtDate(cur, wd) + (ph === 'pre' ? ' close' : ' (last close)');
      var xL = xk ? (xk.k === 'night' ? 'Overnight' : (xk.k === 'pre' ? 'Pre-market' : 'After hours') + (xk.d === today ? '' : ' ' + fmtDate(xk.d, { weekday: 'short' }))) : '';
      // the time of the newest extended-hours trade shown: the check can be minutes old and the trade from the evening before
      var xt = 0; if (xk) ts.forEach(function (t) { var x = X[t]; if (x && x.k === xk.k && x.d === xk.d && x.t > xt) xt = x.t; });
      var xAt = xt ? new Date(xt * 1000).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).toLowerCase() : '';
      if (xL && xAt) xL += ', ' + xAt;
      var st = qAt ? '<span class="dot"></span>' + (liveNow ? 'Live as of ' : 'Checked ') + fmtDate(nyDate(qAt * 1000), { weekday: 'short' }) + ' ' + new Date(qAt * 1000).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })
        : cur ? 'Closing prices through ' + fmtDate(cur, wd) : '';
      var h = '<div class="mine-h"><b>Your holdings now: ' + esc(label) + '</b><span class="mine-st">' + st + '</span></div>';
      // S&P 500 futures, always (owner's ask, Dec 24, 2026): the last price the hourly fetch saved, measured from the stock market's
      // last close before it, with its own time; the day is named when it isn't today, and a price over 90 minutes old says so
      var fut = '';
      if (FU) {
        var fd = nyDate(FU.t * 1000), fold = Date.now() / 1000 - FU.t > 5400;
        fut = '<p class="mine-key mine-fut">S&amp;P 500 futures: <b>' + pc(FU.p / FU.base - 1) + '</b> since ' + (FU.d === today ? 'today’s' : fmtDate(FU.d, { weekday: 'short' }) + '’s') + ' close<br><small>' + (fold ? 'Last price we have: ' : 'As of ') +
          (fd === today ? '' : fmtDate(fd, wd) + ', ') + new Date(FU.t * 1000).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).toLowerCase() + '</small></p>';
      } else if (qAt) fut = '<p class="mine-key mine-fut">S&amp;P 500 futures: no price saved yet</p>';
      var inCash = !rows.length;   // in cash: no totals, but SPY and QQQ still show (owner's ask, Dec 29, 2026)
      if (inCash) h += '<p class="mine-key">In cash: nothing you hold moves with the market.</p>' + fut;
      else {
        var boxes = [[curL, tot('today')], [prev ? fmtDate(prev, wd) : 'Day before', tot('prior')]];
        if (xk) boxes.splice(early(xk) ? 0 : 1, 0, [xL, tot('ext')]);
        if (BUY) boxes.push(['Since you bought', tot('buy')]);
        var dayNote = '';
        if (SOLD && BUY && cur === MVD && prev) {   // the day of the move: what you sold up to the sale, then the new holdings from the buy
          var ss = 0, sn = 0, sl = [];
          Object.keys(SOLD).forEach(function (t) { var b = closes(t)[prev]; if (b && b.p > 0) { ss += SOLD[t] / b.p - 1; sn++; sl.push(t + ' at $' + SOLD[t].toFixed(2) + ' (' + pc(SOLD[t] / b.p - 1) + ')'); } });
          var sb = tot('buy');
          if (sn && sb != null) { boxes.push(['Your day', (1 + ss / sn) * (1 + sb) - 1]); dayNote = 'Sold ' + sl.join(', ') + (SOLDT ? ' at ' + SOLDT : '') + ', bought the stocks' + (MVT ? ' at ' + MVT : '') + '. Your day counts each part only while you held it.'; }
        }
        h += '<div class="mine-tot' + (boxes.length === 3 ? ' three' : boxes.length >= 4 ? ' four' : '') + '">' + boxes.map(function (b) { return '<div><span>' + esc(b[0]) + '</span><b>' + pc(b[1]) + '</b></div>'; }).join('') + '</div>';
        if (dayNote) h += '<p class="mine-key">' + dayNote + '</p>';
        h += fut;
      }
      if (!inCash || cur) {
        if (ph === 'pre' && (!xk || xk.k !== 'pre')) h += '<p class="mine-key"><b>No pre-market prices for this morning yet.</b> ' + (xk && xk.k === 'post' ? '“After” is ' + (Date.parse(today) - Date.parse(xk.d) < 129600000 ? 'last night’s' : fmtDate(xk.d, { weekday: 'long' }) + '’s after-hours') + ' move' + (xAt ? ', last trade ' + xAt : '') + '.' : xk ? '“Night” is the overnight move' + (xAt ? ', last trade ' + xAt : '') + '.' : 'These are the last closes.') + '</p>';
        else if (xk && early(xk) && rows.concat(cmp).some(function (r) { return r.old; })) h += '<p class="mine-key">* No trade yet this session: its last price from before.</p>';
        var cols = [['today', cur ? (cur === today ? 'Today' : fmtDate(cur, md)) : 'Today'], ['prior', prev ? fmtDate(prev, md) : 'Before']];
        if (xk) cols.splice(early(xk) ? 0 : 1, 0, ['ext', xk.k === 'night' ? 'Night' : xk.k === 'pre' ? 'Pre' : 'After']);
        if (BUY) cols.push(['buy', 'Since buy']);
        h += '<div class="mine-tw"><table><thead><tr><th>' + (inCash ? 'Market' : 'Holding') + '</th>' + (inCash ? '' : '<th>Share</th>') + '<th class="px">Price</th>' + cols.map(function (c) { return '<th>' + esc(c[1]) + '</th>'; }).join('') + '</tr></thead><tbody>' +
          rows.map(function (r) { return '<tr><td><b>' + esc(r.t) + '</b>' + (NM[r.t] ? ' <small class="nm">' + NM[r.t] + '</small>' : '') + '</td><td>' + Math.round(r.w / (tw || 1) * 100) + '%</td><td class="px">' + ((r.xpx || r.px) ? (r.xpx || r.px).toFixed(2) : '–') + '</td>' + cols.map(function (c) { return '<td>' + pc(r[c[0]]) + (c[0] === 'ext' && r.old ? '*' : '') + '</td>'; }).join('') + '</tr>'; }).join('') +
          cmp.map(function (q) { return '<tr><td><small>' + q.t + ' <span class="nm">' + (inCash ? { SPY: 'S&amp;P 500', QQQ: 'Nasdaq 100' }[q.t] : '(compare)') + '</span></small></td>' + (inCash ? '' : '<td></td>') + '<td class="px"><small>' + ((q.xpx || q.px) ? (q.xpx || q.px).toFixed(2) : '–') + '</small></td>' + cols.map(function (c) { return '<td>' + pc(q[c[0]]) + (c[0] === 'ext' && q.old ? '*' : '') + '</td>'; }).join('') + '</tr>'; }).join('') +
          '</tbody></table></div>';
      }
      var tk = tok();
      if (updating) h += '<div class="mine-key">' + (tokOk ? '<b>Your token works:</b> GitHub started the price job. ' : '') + '<b>Updating prices…</b> GitHub is fetching them (about a minute).</div>';
      else if (tk && askErr) h += '<div class="mine-key"><b>Your GitHub token can’t start the price job</b> (GitHub said ' + askErr + '). Give it <b>Actions: Read and write</b> on NIBII, or paste a new one below.</div>';
      if (!tk) h += '<div class="mine-key">Prices update hourly from 5 am to 8 pm New York time on trading days, and every 4 hours overnight. To update them each time you open this page, paste a GitHub token with <b>Actions</b> and <b>Contents: Read and write</b> on NIBII. It stays in this browser only.</div>';
      if (!tk || askErr) h += '<div class="mine-key"><input id="mine-tk" type="password" autocomplete="off" placeholder="github_pat_…" aria-label="GitHub token"> <button type="button" id="mine-tks">Save</button></div>';
      else h += '<div class="mine-key">Prices update when you open this page, every 5 minutes while it stays open in the day, hourly from 5 am to 8 pm New York time on trading days, and every 4 hours overnight.' + (updating ? '' : ' <button type="button" id="mine-up">Update now</button>') + '</div>';
      box.innerHTML = h; box.hidden = false;
      var tks = $('mine-tks'), up = $('mine-up');
      if (up) up.onclick = function () { askErr = 0; refresh(true); };
      if (tks) tks.onclick = function () { var v = ($('mine-tk').value || '').trim(); if (!v) return; try { localStorage.setItem(TK, v); localStorage.removeItem(DK); } catch (e) {} askErr = 0; qAt = 0; refresh(); };
    }
    function readLive() {   // with a token through GitHub's API (never a cached copy), else the public file
      var tk = tok(), pub = function () { return fetch(LIVE + '?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }); };
      if (!tk) return pub();
      return fetch(GHA + 'contents/live.json?ref=live&t=' + Date.now(), { cache: 'no-store', headers: { Authorization: 'Bearer ' + tk, Accept: 'application/vnd.github.raw+json' } })
        .then(function (r) { return r.ok ? r.json() : pub(); }).catch(pub);
    }
    function apply(j) {
      if (!j || !j.q) return false;
      var at = +j.at || 0;
      if (Date.now() / 1000 - at > 4 * 86400 || at <= qAt) return false;   // an old file, or nothing new
      P = {}; X = {};
      Object.keys(j.q).forEach(function (t) {
        var e = j.q[t];
        if (!e || !(e.reg > 0) || !e.day) return;
        P[t] = {}; P[t][e.day] = { p: e.reg, live: !e.closed };
        if (e.ext && e.ext.p > 0) X[t] = { k: e.ext.k, d: e.ext.d, p: e.ext.p, t: +e.ext.t || 0 };
      });
      FU = j.fut && j.fut.p > 0 && j.fut.base > 0 ? j.fut : null;
      qAt = at;
      return true;
    }
    function stale() { var age = Date.now() / 1000 - qAt; return !qAt || (phase() === 'off' ? age > 12 * 3600 : age > 300); }
    function ask(force) {   // start the price job (on its own at most once every 2.5 minutes from this browser; Update now always asks)
      var tk = tok(), last = 0;
      if (!tk) return Promise.resolve(false);
      try { last = +localStorage.getItem(DK) || 0; } catch (e) {}
      if (!force && Date.now() - last < 150000) return Promise.resolve(true);
      try { localStorage.setItem(DK, String(Date.now())); } catch (e) {}
      return fetch(GHA + 'actions/workflows/live-quotes.yml/dispatches', { method: 'POST', headers: { Authorization: 'Bearer ' + tk, Accept: 'application/vnd.github+json', 'Content-Type': 'application/json' }, body: JSON.stringify({ ref: 'main' }) })
        .then(function (r) { askErr = r.ok ? 0 : r.status; tokOk = r.ok; if (r.status >= 500) { try { localStorage.removeItem(DK); } catch (e) {} } return r.ok; })
        .catch(function () { return false; });
    }
    function refresh(force) {
      if (!hold) return;
      readLive().then(apply).catch(function () {}).then(function () {
        draw();
        if ((!force && !stale()) || updating || askErr === 401 || askErr === 403 || askErr === 404) return;   // a refused token waits for a new one
        ask(force).then(function (ok) {
          if (!ok) return draw();
          updating = true; draw();
          var n = 0, poll = setInterval(function () {   // the job takes about a minute
            readLive().then(function (j) { if (apply(j) || ++n >= 12) { clearInterval(poll); updating = false; draw(); } }).catch(function () {});
          }, 15000);
        });
      });
    }
    fetch('my_calls.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; }).then(function (j) {
      var mv = (j && j.moves) || {}, ks = Object.keys(mv).filter(function (k) { return mv[k] && mv[k].m !== 'del' && mv[k].to; }).sort(), m = ks.length ? mv[ks[ks.length - 1]] : null;
      if (!m) return;
      var since = ' (since ' + fmtDate(ks[ks.length - 1], md) + (m.px && m.at ? ', ' + new Date(m.at).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).toLowerCase() : '') + ')';
      var tm = function (iso) { return iso ? new Date(iso).toLocaleTimeString('en-US', { timeZone: 'America/New_York', hour: 'numeric', minute: '2-digit' }).toLowerCase() : ''; };
      MVD = ks[ks.length - 1]; MVT = m.px ? tm(m.at) : '';
      if (m.sold && typeof m.sold === 'object') { SOLD = {}; Object.keys(m.sold).forEach(function (t) { var v = +m.sold[t]; if (v > 0) SOLD[String(t).toUpperCase()] = v; }); SOLDT = tm(m.soldAt); }
      if (m.px && typeof m.px === 'object') { BUY = {}; Object.keys(m.px).forEach(function (t) { var v = +m.px[t]; if (v > 0) BUY[String(t).toUpperCase()] = v; }); }   // your buy prices: a Since you bought box and column
      if (m.to === 'mix' && m.mix) { hold = Object.keys(m.mix).map(function (t) { return [String(t).toUpperCase(), +m.mix[t] || 0]; }); label = 'your mix' + since; }
      else if (m.to === 'cash') { hold = []; label = 'cash' + since; }
      else if (m.to === 'plan' || m.to === 'stocks') {
        hold = planHold();
        if (m.to === 'stocks') {   // your own stock list (the latest "calls" entry with stocks), else the plan's
          var cl = (j && j.calls) || {}, ck = Object.keys(cl).filter(function (k) { return cl[k] && cl[k].stocks && cl[k].stocks.length; }).sort();
          if (ck.length) { var sl = cl[ck[ck.length - 1]].stocks; hold = sl.map(function (t) { return [t, 1 / sl.length]; }); }
        }
        label = (m.to === 'plan' ? 'what the plan holds' : 'your stocks') + since;
      } else { hold = [[String(m.to).toUpperCase(), 1]]; label = '100% ' + m.to + (NM[m.to] ? ' (' + NM[m.to] + ')' : '') + since; }
      refresh();
      draw();
      setInterval(function () { var f = phase(); if (document.visibilityState === 'visible' && f !== 'off' && f !== 'night') refresh(); }, 300000);   // overnight: hourly, and on opening
      document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'visible' && stale()) refresh(); });
    }).catch(function () {});
  })(); });
  var ch; __g("L697 var ch = D.changes;", function () { ch = D.changes; });
  var SLb, md, wd; __g("L698 var SLb = D.sleeve, md = { month: short, day: numeric },", function () { SLb = D.sleeve; md = { month: 'short', day: 'numeric' }; wd = { weekday: 'short', month: 'short', day: 'numeric' }; });
  var tags; __g("L699 var tags = ch.sell.map(function (t) { return <span class=\"t", function () { tags = ch.sell.map(function (t) { return '<span class="tag sell">sell ' + esc(t) + '</span>'; }).join('') +
    ch.buy.map(function (t) { return '<span class="tag buy">buy ' + esc(t) + '</span>'; }).join(''); });
  __g("L701 if (D.signalDay) { var PA = D.plan && D.plan.auto, pm = (D.p", function () { if (D.signalDay) {
    var PA = D.plan && D.plan.auto, pm = (D.plan && D.plan['default']) || 'auto';
    try { pm = localStorage.getItem('nibii-plan-mix5') || pm; } catch (e) {}
    var BO = PA && PA.boost, BXb = PA && (PA.boostx || PA.boost);
    var PM = PA && (pm === 'steps' ? PA.steps : pm === 'boost' ? BO : pm === 'auto' || pm === 'guard' ? PA : null);
    var mixTag = PM && PM.split !== PM.prevSplit ? '<span class="tag ' + (PM.split === '100/0' ? 'buy' : 'sell') + '">' + (pm === 'steps' ? 'steps' : 'auto') + ' mix → ' + PM.split + '</span>' : '';
    if (pm === 'boost100' || pm === 'rotation') mixTag = '';
    var CUb = PA && PA.cushion;
    if (pm === 'cushion') mixTag = CUb && CUb.split !== CUb.prevSplit ? '<span class="tag ' + (CUb.split === '100/0' ? 'buy' : 'sell') + '">cushion → ' + CUb.split + '</span>' : '';
    if ((pm === 'boost' || pm === 'boost100' || pm === 'cushion' || pm === 'rotation') && BO) {   // the boosted rules trade their own lists
      var BL = pm === 'boost' ? BO : BXb;
      tags = BL.sell.map(function (t) { return '<span class="tag sell">sell ' + esc(t) + ((BL.blown || []).indexOf(t) >= 0 ? ' (blow-off exit)' : (BL.surged || []).indexOf(t) >= 0 ? ' (surge exit)' : '') + '</span>'; }).join('') +
        BL.buy.map(function (t) { return '<span class="tag buy">buy ' + esc(t) + (BL.boosted.indexOf(t) >= 0 ? ' (news boost)' : '') + '</span>'; }).join('');
    }
    var RTb = PA && PA.rotation;
    if (pm === 'rotation' && RTb && RTb.mode !== 'boost') tags = '<span class="muted">Boost + rotation is out of stocks (' + esc(RTb.mode) + '): the stock list changes don’t apply.</span>';
    if (pm === 'rotation' && RTb && (RTb.trade || (RTb.whip && RTb.whip.trade))) mixTag = rotTag(RTb);
    if (RTb && RTb.rsiWarn && RTb.rsiWarn.on) mixTag += '<span class="tag sell">RSI support-line break (info only)</span>';
    if (RTb && RTb.trendWatch && RTb.trendWatch.on) mixTag += '<span class="tag sell">SPY broke its trendline (info only)</span>';
    if (RTb && RTb.chop && RTb.chop.on) mixTag += '<span class="tag sell">choppy market: the plan is whipsawing (info only)</span>';
    if (RTb && RTb.credit && (RTb.credit.on || RTb.credit.early)) mixTag += '<span class="tag sell">credit watch: banks and junk bonds cracking (info only)</span>';
    if ((pm === 'boost100' || pm === 'cushion' || pm === 'rotation') && BXb && BXb.surge && !(pm === 'rotation' && RTb && RTb.mode !== 'boost'))
      (BXb.surge.pending || []).forEach(function (e) { mixTag += '<span class="tag sell">' + esc(e.t) + ' sells ' + fmtDate(e.sell, { weekday: 'short', month: 'short', day: 'numeric' }) + ' (surge exit)</span>'; });
    if (RTb && RTb.warn) mixTag += '<span class="tag sell">downtrend warning: SPY below its 150-day, ' + esc(RTb.warn) + ' rising (info only)</span>';
    var GD = PA && PA.guard;
    if (pm === 'guard' && GD && GD.bear !== GD.prevBear) mixTag += '<span class="tag ' + (GD.bear ? 'sell' : 'buy') + '">bear guard ' + (GD.bear ? 'ON → ' + Math.round(GD.share * 100) + '% of stocks into SPY' : 'OFF → back to the top 5') + '</span>';
    // a sleeve switch only matters to a mix that holds the sleeve now: Auto, Steps, Boost and Boost + cushion while their
    // split gives the sleeve money, a fixed split with a sleeve part, or your own mix; the default plan (Boost + rotation),
    // Boost 100% and Guard never hold it
    var slPart = function (sp) { var q = String(sp || '').split('/'); return q.length > 1 ? (+q[1] || 0) : 0; };
    var sleeveOn = pm === 'auto' || pm === 'steps' ? slPart(PM && PM.split) > 0 : pm === 'boost' ? slPart(BO && BO.split) > 0
      : pm === 'cushion' ? slPart(CUb && CUb.split) > 0 : pm === 'mine' ? true : String(pm).indexOf('/') > 0 ? slPart(pm) > 0 : false;
    var sw = sleeveOn && SLb && SLb.held !== SLb.prevHeld ? '<span class="tag sell">sell ' + esc(SLb.prevHeld) + ' (sleeve)</span><span class="tag buy">buy ' + esc(SLb.held) + ' (sleeve)</span>' : '';
    $('banner').innerHTML = '<b>Trade ' + fmtDate(D.tradeDate, wd) + ', 3:30–4:00 pm ET</b><span class="muted">signal from ' + fmtDate(D.asOf, wd) + '’s close:</span>' +
      (tags || sw || mixTag ? tags + sw + mixTag : '<span>No stock, sleeve or mix changes — just reset to your mix.</span>') + callWhy(pm);
  } else {
    var RTm = D.plan && D.plan.auto && D.plan.auto.rotation, pm2 = (D.plan && D.plan['default']) || 'auto';
    try { pm2 = localStorage.getItem('nibii-plan-mix5') || pm2; } catch (e) {}
    var BXm = D.plan && D.plan.auto && D.plan.auto.boostx;   // the boosted lists preview Friday from their own holdings, not the base plan's
    if ((pm2 === 'boost100' || pm2 === 'cushion' || pm2 === 'rotation') && BXm && Array.isArray(BXm.preview) && Array.isArray(BXm.holdings))
      tags = BXm.holdings.filter(function (t) { return BXm.preview.indexOf(t) < 0; }).map(function (t) { return '<span class="tag sell">sell ' + esc(t) + '</span>'; }).join('') +
        BXm.preview.filter(function (t) { return BXm.holdings.indexOf(t) < 0; }).map(function (t) { return '<span class="tag buy">buy ' + esc(t) + '</span>'; }).join('');
    var noBoost = 'all five holdings still rank in the top ' + D.rule.keepRank;
    if ((pm2 === 'boost100' || pm2 === 'cushion' || pm2 === 'rotation') && BXm && Array.isArray(BXm.preview)) {
      var nbT = (BXm.gaps || []).filter(function (g) { return g.held && BXm.preview.indexOf(g.t) >= 0; }).map(function (g) { return g.t; }).filter(function (v, i, a) { return a.indexOf(v) === i; });
      if (nbT.length) noBoost = 'the list keeps all five: ' + nbT.map(esc).join(nbT.length > 2 ? ', ' : ' and ') + (nbT.length > 1 ? ' as news-boost picks (kept 4 weeks after a news gap)' : ' as a news-boost pick (kept 4 weeks after a news gap)') + ', the rest still in the top ' + D.rule.keepRank;
    }
    $('banner').innerHTML = (RTm && RTm.rsiWarn && RTm.rsiWarn.on ? '<span class="tag sell">RSI support-line break, SPY near or below its 150-day (info only)</span>' : '') + (RTm && RTm.trendWatch && RTm.trendWatch.on ? '<span class="tag sell">SPY closed under its rising trendline (info only)</span>' : '') + (RTm && RTm.chop && RTm.chop.on ? '<span class="tag sell">choppy-market watch ON: the plan moved ' + RTm.chop.n + ' times in ' + RTm.chop.look + ' sessions (info only)</span>' : '') + (RTm && RTm.credit && (RTm.credit.on || RTm.credit.early) ? '<span class="tag sell">credit watch ' + (RTm.credit.on ? 'ON' : 'early read ON') + ': banks ' + Math.round(-RTm.credit.banks * 100) + '% and junk bonds ' + (-RTm.credit.junk * 100).toFixed(1) + '% under their highs (info only)</span>' : '') + (RTm && RTm.warn ? '<span class="tag sell">downtrend warning: SPY below its 150-day in a daily downtrend, ' + esc(RTm.warn) + ' rising (info only)</span>' : '') + (pm2 === 'rotation' && RTm && (RTm.trade || (RTm.whip && RTm.whip.trade)) ? '<b>Boost + rotation — trade at the close ' + fmtDate(RTm.trade || RTm.whip.trade, wd) + ':</b>' + rotTag(RTm) + '<br>' : '') + (tags ? '<b>Preview — if Friday’s signal were ' + fmtDate(D.asOf, wd) + '’s close:</b>' + tags
        : '<b>No changes so far</b><span class="muted">At ' + fmtDate(D.asOf, wd) + '’s close ' + noBoost + '.</span>') +
      '<span class="muted">Signal ' + fmtDate(D.signalDate, wd) + ' → trade ' + fmtDate(D.tradeDate, wd) + ' before the close.</span>' + callWhy(pm2);
  }
  });
  __g("banner: the default plan when another plan is picked", function () {   // the box above follows the plan picked on this device: say so, and never hide the default plan's trade
    var dflt = D.plan && D.plan['default'], RTd = D.plan && D.plan.auto && D.plan.auto.rotation, pick = dflt;
    try { pick = localStorage.getItem('nibii-plan-mix5') || dflt; } catch (e) {}
    if (dflt !== 'rotation' || !RTd || pick === dflt) return;
    var names = { auto: 'Auto', boost: 'Boost', boost100: 'Boost 100%', cushion: 'Boost + cushion', guard: 'Guard', steps: 'Steps', mine: 'Mine' };
    var when = RTd.trade || (RTd.whip && RTd.whip.trade), box = document.createElement('div');
    box.className = 'otherplan' + (when ? ' on' : '');
    box.innerHTML = (when ? '<b>The default plan (Boost + rotation) trades at the close ' + fmtDate(when, wd) + ':</b> ' + rotTag(RTd)
        : '<b>The default plan (Boost + rotation)</b> has no switch to trade; it holds ' + esc(rotName(RTd.mode)) + '.') +
      '<span class="muted">The rest of this box is for “' + esc(names[pick] || pick) + '”, the plan picked on this device.</span>' +
      '<button type="button" id="use-default">Show the default plan</button>';
    $('banner').insertBefore(box, $('banner').firstChild);
    $('use-default').onclick = function () { try { localStorage.setItem('nibii-plan-mix5', dflt); } catch (e) {} location.reload(); };
  });

  // a small line chart for your record and the paper record: every line ends in a label (a colour swatch, its name and its value in $)
  // and the labels are pushed apart so none overprint, with room on the right for the longest; a dashed line marks the $100 start
  function miniLines(ser, label) {
    var all = []; ser.forEach(function (x) { x[1].forEach(function (p) { all.push(p[1]); }); });
    var lo = Math.min.apply(null, all), hi = Math.max.apply(null, all), W = 600, H = 200, R = 210, FS = 13;
    if (hi - lo < 0.004) { lo -= 0.002; hi += 0.002; }
    var xs = function (i, len) { return (i / Math.max(1, len - 1)) * (W - R - 8) + 4; }, ys = function (v) { return H - 20 - (v - lo) / ((hi - lo) || 1) * (H - 40); };
    var svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(label) + '">', labs = [];
    if (lo <= 1 && hi >= 1) svg += '<line x1="4" x2="' + (W - R - 4) + '" y1="' + ys(1).toFixed(1) + '" y2="' + ys(1).toFixed(1) + '" style="stroke:var(--muted);stroke-width:1;stroke-dasharray:3 4;opacity:.6"/>' +
      '<text x="4" y="' + (ys(1) - 4).toFixed(1) + '" font-size="11" style="fill:var(--muted)">$100</text>';
    // drawn back to front: the first line (yours) sits on top as a thin line, the others are wider and fainter underneath so a line that
    // matches yours exactly (you and the default plan hold the same stocks) still shows
    ser.slice().reverse().forEach(function (x, ri) {
      if (!x[1].length) return;
      var top = ri === ser.length - 1;
      svg += '<polyline style="fill:none;stroke:' + x[2] + ';stroke-width:' + (top ? 2 : 4.5) + ';opacity:' + (top ? 1 : 0.55) + '" points="' + x[1].map(function (p, i) { return xs(i, x[1].length).toFixed(1) + ',' + ys(p[1]).toFixed(1); }).join(' ') + '"/>';
      var lp = x[1][x[1].length - 1], ex = xs(x[1].length - 1, x[1].length);
      svg += '<circle cx="' + ex.toFixed(1) + '" cy="' + ys(lp[1]).toFixed(1) + '" r="3.5" style="fill:' + x[2] + '"/>';
      labs.push({ y: ys(lp[1]), x: ex, name: x[0], v: '$' + (lp[1] * 100).toFixed(1), c: x[2] });
    });
    labs.sort(function (a, b) { return a.y - b.y; });
    for (var i = 0; i < labs.length; i++) { labs[i].y = Math.max(labs[i].y, FS); if (i && labs[i].y - labs[i - 1].y < FS + 3) labs[i].y = labs[i - 1].y + FS + 3; }
    for (var j = labs.length - 1; j >= 0; j--) { labs[j].y = Math.min(labs[j].y, H - 4 - (labs.length - 1 - j) * (FS + 3)); }
    labs.forEach(function (l) {
      svg += '<rect x="' + (l.x + 9).toFixed(1) + '" y="' + (l.y - 8).toFixed(1) + '" width="10" height="4" rx="2" style="fill:' + l.c + '"/>' +
        '<text x="' + (l.x + 24).toFixed(1) + '" y="' + (l.y + 1).toFixed(1) + '" font-size="' + FS + '" style="fill:var(--ink)"><tspan>' + esc(l.name) + '</tspan><tspan dx="6" font-weight="600">' + l.v + '</tspan></text>';
    });
    return svg + '</svg>';
  }

  // Your record: what you actually did (mtl/myrecord.py; docs/my_calls.json "moves")
  __g("L775 (function () { if (!$(myrecord)) return; var Y = D.plan && D.p", function () { (function () {
    if (!$('myrecord')) return;
    var Y = D.plan && D.plan.record;
    var hn = { stocks: 'your stocks', cash: 'cash', CASH: 'cash', DBMF: 'DBMF (managed futures)', TLT: 'TLT (Treasuries)', GLD: 'GLD (gold)', BIL: 'T-bills' };
    function hname(h) { if (!h) return '–'; if (h.indexOf('stocks+') === 0) return 'half your stocks, half ' + (hn[h.slice(7)] || h.slice(7)); return hn[h] || h; }
    function today() { try { return new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' }); } catch (e) { return new Date().toISOString().slice(0, 10); } }
    if (Y) {
      var last = function (c) { return c && c.length ? c[c.length - 1][1] : null; };
      var pv = last(Y.plan), sv = last(Y.spy), qv = last(Y.qqq), mvv = last(Y.mine);
      var mv = Y.moves || [], lm = mv.length ? mv[mv.length - 1] : null;
      $('y2-now').innerHTML = Y.mine && Y.mine.length ? '<p><b>You</b>: in <b>' + esc(hname(Y.mineHolds)) + '</b>' + (lm && lm[1] !== 'plan' ? ' since ' + fmtDate(lm[0], { month: 'short', day: 'numeric' }) : '') +
        (mvv != null ? '; ' + pct(mvv - 1) + ' since Oct 14, 2026 (the default plan ' + pct(pv != null ? pv - 1 : null) + ', SPY ' + pct(sv != null ? sv - 1 : null) + (qv != null ? ', QQQ ' + pct(qv - 1) : '') + ')' : '') + '.</p>' : '';
      var C = Y.mine && Y.mine.length ? Y.mine : [];
      if (C.length < 2) $('y2-chart').innerHTML = '<p class="note">The chart starts after the first closes.</p>';
      else (function () {   // a date range (each line restarts at $100 on its first day) and lines to hide, remembered in this browser
        var SER = [['You (actual)', C, 'var(--s-boost)']]
          .concat([['Default plan', Y.plan || [], 'var(--s-rot)'], ['SPY', Y.spy || [], 'var(--s-spy)']])
          .concat(Y.qqq && Y.qqq.length ? [['QQQ', Y.qqq, 'var(--s-b100)']] : []);
        var first = C[0][0], lastD = C[C.length - 1][0], VK = 'nibii-y2-view', V = { from: first, to: lastD, off: {}, r: 'all', u: 'w', fit: 0 };
        try { var sv = JSON.parse(localStorage.getItem(VK) || 'null'); if (sv && typeof sv === 'object') { V.off = sv.off || {}; V.r = sv.r || 'all'; V.u = sv.u === 'd' || sv.u === 'm' ? sv.u : 'w'; V.fit = sv.fit ? 1 : 0; if (sv.r === 'custom') { V.from = sv.from || first; V.to = sv.to || lastD; } } } catch (e) {}
        var fi = $('y2-from'), ti = $('y2-to'), lb = $('y2-lines');
        fi.min = ti.min = first; fi.max = ti.max = lastD;
        function back(days) { var d = new Date(lastD + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() - days); var x = d.toISOString().slice(0, 10); return x < first ? first : x; }
        function save() { try { localStorage.setItem(VK, JSON.stringify(V)); } catch (e) {} }
        function slice(pts) {   // the points in the range, scaled so the day before the range (or its first day) is $100
          var base = null, out = [];
          pts.forEach(function (p) { if (p[0] <= V.from) base = p[1]; if (p[0] >= V.from && p[0] <= V.to) out.push(p); });
          if (!out.length) return [];
          if (!(base > 0)) base = out[0][1];
          if (out[0][0] > V.from || base !== out[0][1]) out.unshift([V.from, base]);
          return out.map(function (p) { return [p[0], p[1] / base]; });
        }
        var UN = { d: ['day', 4], w: ['week', 6], m: ['month', 8] };   // the view's name and the least room for one point, in pixels
        function bucket(d) {   // the day, the week (its Monday) or the month a date is in
          if (V.u === 'd') return d;
          if (V.u === 'm') return d.slice(0, 7);
          var x = new Date(d + 'T12:00:00Z'); x.setUTCDate(x.getUTCDate() - (x.getUTCDay() + 6) % 7); return x.toISOString().slice(0, 10);
        }
        function axis(pts) {   // the start, then the last close of each day / week / month
          var out = [pts[0][0]], prev = null;
          pts.slice(1).forEach(function (p) { var b = bucket(p[0]); if (b === prev) out[out.length - 1] = p[0]; else out.push(p[0]); prev = b; });
          return out;
        }
        function at(pts, A) {   // a line's value at each axis date: its last close by then
          var j = 0, v = null;
          return A.map(function (d) { while (j < pts.length && pts[j][0] <= d) v = pts[j++][1]; return v; });
        }
        function usd(v) { v *= 100; return '$' + (v >= 1e6 ? (v / 1e6).toFixed(2) + 'M' : v >= 1000 ? Math.round(v).toLocaleString('en-US') : v.toFixed(1)); }
        var wDrawn = 0;
        // the chart: lines that scroll sideways once they are too long to fit, next to a fixed column with each line's value at the
        // right edge of what is on screen. Scrolling redraws the heights to fit the stretch on screen, so an old quiet year isn't flat
        function chart(A, L, label) {
          var box = $('y2-chart'), full = box.clientWidth || 340, H = 220, LW = 104, FS = 12, n = A.length, B = 22, TOP = 8;
          wDrawn = box.clientWidth;
          var room = Math.max(120, full - LW), need = Math.ceil((n - 1) * UN[V.u][1]) + 14, over = need > room, W = over && !V.fit ? need : room, long = W > room;
          var u = UN[V.u][0], o = { month: 'short', day: 'numeric', year: 'numeric' }, mark = null, log = false;
          var xs = function (i) { return 5 + i / Math.max(1, n - 1) * (W - 12); }, idx = function (x) { return Math.max(1, Math.min(n - 1, Math.round((x - 5) / (W - 12) * (n - 1)))); };
          // dates along the bottom: every month, quarter, half-year, year or few years, whichever fits
          var months = Math.max(1, (Date.parse(A[n - 1]) - Date.parse(A[0])) / 2629800000), pm = W / months, step = [1, 3, 6, 12, 24, 60, 120].filter(function (k) { return pm * k >= 44; })[0] || 240, ticks = [], g0 = '';
          A.forEach(function (d, i) { if (i && d.slice(0, 7) !== A[i - 1].slice(0, 7) && (+d.slice(0, 4) * 12 + +d.slice(5, 7) - 1) % step === 0) ticks.push([i, d.slice(5, 7) === '01' ? d.slice(0, 4) : fmtDate(d, { month: 'short' })]); });
          if (ticks.length < 2) ticks = [[0, fmtDate(A[0], { month: 'short', day: 'numeric' })], [n - 1, fmtDate(A[n - 1], { month: 'short', day: 'numeric' })]];
          ticks.forEach(function (t) {
            var x = xs(t[0]), a = x < 24 ? 'start' : x > W - 24 ? 'end' : 'middle';
            g0 += '<line x1="' + x.toFixed(1) + '" x2="' + x.toFixed(1) + '" y1="6" y2="' + (H - B) + '" style="stroke:var(--hairline)"/><text x="' + (a === 'start' ? 1 : a === 'end' ? W - 1 : x).toFixed(1) + '" y="' + (H - 6) + '" text-anchor="' + a + '" font-size="11" style="fill:var(--muted)">' + esc(t[1]) + '</text>';
          });
          box.innerHTML = '<div class="rc"><div class="rc-scroll"' + (long ? ' tabindex="0" role="region" aria-label="Your record chart, scrolls sideways"' : '') + '><svg width="' + W + '" height="' + H + '" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(label) + '">' + g0 + '<g></g></svg></div>' +
            '<svg width="' + LW + '" height="' + H + '" aria-hidden="true"></svg></div>' + (over ? '<div class="y2-rng"><button type="button" id="y2-fit" aria-pressed="' + !!V.fit + '">' + (V.fit ? 'Zoom in and scroll' : 'Fit it all on one screen') + '</button></div>' : '');
          var sc = box.querySelector('.rc-scroll'), sv = sc.firstChild, G = sv.querySelector('g'), side = sc.nextSibling, fb = $('y2-fit');
          if (fb) fb.addEventListener('click', function () { V.fit = V.fit ? 0 : 1; save(); draw(); });
          sc.scrollLeft = sc.scrollWidth;   // the latest closes first; older ones to the left
          function paint() {
            var x0 = sc.scrollLeft, i0 = Math.max(0, idx(x0) - 1), i1 = idx(x0 + room), lo = Infinity, hi = -Infinity;
            if (x0 + room >= W - 2) i1 = n - 1;
            L.forEach(function (x) { for (var i = i0; i <= i1; i++) { var v = x.v[i]; if (v > 0) { lo = Math.min(lo, v); hi = Math.max(hi, v); } } });
            if (!(hi > 0)) return i1;
            log = hi / lo > 4;   // years of growth: equal steps for equal % moves
            if (hi - lo < 0.004) { lo -= 0.002; hi += 0.002; }
            var g = log ? Math.log : function (v) { return v; }, ys = function (v) { return H - B - 8 - (g(v) - g(lo)) / (g(hi) - g(lo)) * (H - B - 8 - TOP); };
            var h = '', labs = [], pad = Math.ceil(room / Math.max(1, xs(1) - xs(0))), a = Math.max(0, i0 - pad), b = Math.min(n - 1, i1 + pad);
            if (lo <= 1 && hi >= 1) { h += '<line x1="0" x2="' + W + '" y1="' + ys(1).toFixed(1) + '" y2="' + ys(1).toFixed(1) + '" style="stroke:var(--muted);stroke-dasharray:3 4;opacity:.6"/>'; labs.push({ y: ys(1) + 4, name: '$100 start' }); }
            L.slice().reverse().forEach(function (x, ri) {   // the first line (yours) on top, thin; the others wider and fainter underneath
              var top = ri === L.length - 1, pt = [], e = x.v[i1];
              for (var i = a; i <= b; i++) if (x.v[i] > 0) pt.push(xs(i).toFixed(1) + ',' + ys(x.v[i]).toFixed(1));
              h += '<polyline style="fill:none;stroke:' + x.c + ';stroke-width:' + (n > room * 1.5 && !long ? 1.5 : top ? 2 : 4) + ';opacity:' + (top ? 1 : 0.6) + ';stroke-linejoin:round" points="' + pt.join(' ') + '"/>';
              if (!(e > 0)) return;
              h += '<circle cx="' + xs(i1).toFixed(1) + '" cy="' + ys(e).toFixed(1) + '" r="3.5" style="fill:' + x.c + '"/>';
              labs.push({ y: ys(e) + 4, name: x.n === 'You (actual)' ? 'You' : x.n === 'Default plan' ? 'Plan' : x.n, v: usd(e), c: x.c });
            });
            if (mark != null) h += '<line class="rc-x" x1="' + xs(mark).toFixed(1) + '" x2="' + xs(mark).toFixed(1) + '" y1="6" y2="' + (H - B) + '" style="stroke:var(--ink);opacity:.55"/>';
            G.innerHTML = h;
            labs.sort(function (p, q) { return p.y - q.y; });
            for (var i = 0; i < labs.length; i++) { labs[i].y = Math.max(labs[i].y, FS + 2); if (i && labs[i].y - labs[i - 1].y < FS + 5) labs[i].y = labs[i - 1].y + FS + 5; }
            for (var j = labs.length - 1; j >= 0; j--) labs[j].y = Math.min(labs[j].y, H - B - (labs.length - 1 - j) * (FS + 5));
            side.innerHTML = labs.map(function (l) {
              return (l.c ? '<rect x="4" y="' + (l.y - 6).toFixed(1) + '" width="8" height="4" rx="2" style="fill:' + l.c + '"/>' : '') + '<text x="16" y="' + l.y.toFixed(1) + '" font-size="' + (l.c ? FS : 11) + '" style="fill:var(' + (l.c ? '--ink' : '--muted') + ')">' + esc(l.name) + (l.v ? '<tspan dx="5" font-weight="600">' + l.v + '</tspan>' : '') + '</text>';
            }).join('');
            return i1;
          }
          function read(i) {
            $('y2-read').innerHTML = '<p>' + (V.u === 'd' ? fmtDate(A[i], o) : 'The ' + u + ' to ' + fmtDate(A[i], o)) + ' · tap the chart to read any ' + u + (long ? ', scroll sideways for older ones' : '') + '</p>' +
              '<table><tr><th></th><th>That ' + u + '</th><th>Since ' + fmtDate(A[0], o) + '</th></tr>' + L.map(function (x) {
                var a = x.v[i - 1], b = x.v[i], ch = a > 0 && b > 0 ? b / a - 1 : null, c = function (q) { return q > 0.00005 ? 'pos' : q < -0.00005 ? 'neg' : ''; };
                return '<tr><td><i style="background:' + x.c + '"></i>' + esc(x.n) + '</td><td class="' + c(ch) + '">' + pct(ch) + '</td><td class="' + c(b - 1) + '">' + pct(b - 1) + '</td></tr>';
              }).join('') + '</table>' + (log ? '<p>Long view: equal heights are equal % changes.</p>' : '');
          }
          var hit = function (ev) { mark = idx(ev.clientX - sv.getBoundingClientRect().left); paint(); read(mark); }, busy = false, seen = sc.scrollLeft;
          sv.addEventListener('click', hit);
          sv.addEventListener('pointermove', function (ev) { if (ev.pointerType === 'mouse') hit(ev); });
          sc.addEventListener('scroll', function () {
            if (busy || Math.abs(sc.scrollLeft - seen) < 1) return; busy = true;
            requestAnimationFrame(function () { busy = false; seen = sc.scrollLeft; mark = null; read(paint()); });
          }, { passive: true });
          read(paint());
        }
        function draw() {
          if (V.r !== 'custom') { V.to = lastD; V.from = V.r === 'all' ? first : back(+V.r); }
          if (V.from < first) V.from = first; if (V.to > lastD) V.to = lastD; if (V.from >= V.to) V.from = first;
          var snap = first; C.forEach(function (q) { if (q[0] <= V.from) snap = q[0]; }); V.from = snap;   // a weekend or holiday: the close before it
          fi.value = V.from; ti.value = V.to;
          [].forEach.call($('y2-ctl').querySelectorAll('[data-r]'), function (b) { b.classList.toggle('on', b.getAttribute('data-r') === V.r); });
          lb.innerHTML = SER.map(function (x) { var on = !V.off[x[0]]; return '<button type="button" class="' + (on ? 'on' : '') + '" aria-pressed="' + on + '" data-n="' + esc(x[0]) + '"><i style="background:' + x[2] + '"></i>' + esc(x[0]) + '</button>'; }).join('');
          [].forEach.call($('y2-ctl').querySelectorAll('[data-u]'), function (b) { var on = b.getAttribute('data-u') === V.u; b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); });
          var A = axis(slice(C)), show = SER.filter(function (x) { return !V.off[x[0]]; }).map(function (x) { return { n: x[0], v: at(slice(x[1]), A), c: x[2] }; }).filter(function (x) { return x.v[x.v.length - 1] > 0; });
          var f = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
          $('y2-csub').textContent = '$100 on ' + f(V.from) + (V.to === lastD ? ' to the latest close (' + f(V.to) + ')' : ' to ' + f(V.to)) + ': you vs the default plan, SPY and QQQ (Nasdaq-100)';
          if (show.length) chart(A, show, 'You vs the default plan, SPY and QQQ (Nasdaq-100) from ' + f(V.from) + ' to ' + f(V.to) + ', one point a ' + UN[V.u][0]);
          else { $('y2-chart').innerHTML = '<p class="note">Every line is hidden: tap a name above to show it.</p>'; $('y2-read').innerHTML = ''; }
        }
        $('y2-ctl').hidden = false;
        $('y2-ctl').addEventListener('click', function (ev) {
          var b = ev.target.closest('button'); if (!b) return;
          if (b.hasAttribute('data-r')) V.r = b.getAttribute('data-r');
          else if (b.hasAttribute('data-u')) V.u = b.getAttribute('data-u');
          else if (b.hasAttribute('data-n')) { var n = b.getAttribute('data-n'); if (V.off[n]) delete V.off[n]; else V.off[n] = 1; }
          save(); draw();
        });
        function pick() { if (fi.value) V.from = fi.value; if (ti.value) V.to = ti.value; V.r = 'custom'; if (V.from > V.to) { var t = V.from; V.from = V.to; V.to = t; } save(); draw(); }
        fi.addEventListener('change', pick); ti.addEventListener('change', pick);
        draw();
        if (window.ResizeObserver) new ResizeObserver(function () { var w = $('y2-chart').clientWidth; if (w && Math.abs(w - wDrawn) > 1) draw(); }).observe($('y2-chart'));   // drawn to the card's real width: when its tab opens, or the phone turns
      })();
      (function () {   // only the latest move (every one stays in docs/my_calls.json)
        var fd = function (d) { return fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }); };
        var mo = function (e) { return fd(e[0]) + ': ' + esc(e[1] === 'plan' ? 'back to the plan’s timing' : hname(e[1] === 'cash' ? 'CASH' : e[1])) + (e[2] ? ' <i>(“' + esc(e[2]) + '”)</i>' : ''); };
        var M = Y.moves || [], h = '';
        if (M.length) h += 'Your latest move: ' + mo(M[M.length - 1]);
        $('y2-log').innerHTML = h;
      })();
    }
    // your actual moves: saved as docs/my_calls.json "moves" (mtl/myrecord.py)
    var md_ = $('y2-mv-date'), mt = $('y2-mv-to'), mn = $('y2-mv-note'), ms = $('y2-mv-submit');
    if (md_ && mt && ms) {
      md_.max = today(); md_.min = (Y && Y.start) || '2026-10-14'; md_.value = today();
      var mx = $('y2-mv-mix');
      var mixOf = function () {   // "TLT 50, MRNA 50" (or "TLT, MRNA" for equal shares) -> {TLT: 50, MRNA: 50}
        var w = {}, n = 0;
        (mx.value || '').toUpperCase().split(/[,;\n]+/).forEach(function (part) {
          var m = part.trim().match(/^([A-Z][A-Z0-9.\-]{0,9})\s*(?:[:=]?\s*(\d+(?:\.\d+)?)\s*%?)?$/);
          if (m && n < 10 && !w[m[1]]) { w[m[1]] = m[2] ? parseFloat(m[2]) : 1; n++; }
        });
        return n ? w : null;
      };
      var mixText = function (w) {
        var tot = 0, k; for (k in w) tot += w[k];
        return Object.keys(w).map(function (t) { return Math.round(w[t] / tot * 100) + '% ' + t; }).join(' + ');
      };
      var mvUpdate = function () {
        var d = md_.value, to = mt.value, ok = /^\d{4}-\d{2}-\d{2}$/.test(d) && d <= today() && d >= md_.min;
        mx.hidden = to !== 'mix';
        var w = to === 'mix' ? mixOf() : null;
        if (to === 'mix' && !w) ok = false;
        var b = {}; b[d] = { to: to, note: (mn.value || '').trim().slice(0, 300), at: new Date().toISOString() };
        if (w) b[d].mix = w;
        var body = 'Your actual move from the Top 5 dashboard. Leave the block below as-is: the Calls intake workflow records it in docs/my_calls.json and closes this issue.\n\n```json\n' + JSON.stringify({ moves: b }) + '\n```\n';
        ms.href = 'https://github.com/danreed001-droid/NIBII/issues/new?title=' + encodeURIComponent('calls moves ' + d) + '&body=' + encodeURIComponent(body);
        $('y2-mv-status').textContent = ok ? fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }) + ': ' + (w ? mixText(w) : mt.options[mt.selectedIndex].text)
          : to === 'mix' && !w ? 'Type the mix, e.g. TLT 50, MRNA 50' : 'Pick a date from ' + fmtDate(md_.min, { month: 'short', day: 'numeric' }) + ' to today';
        ms.style.pointerEvents = ok ? '' : 'none'; ms.style.opacity = ok ? '' : '0.5';
      };
      [md_, mt, mn, mx].forEach(function (x) { x.addEventListener('input', mvUpdate); x.addEventListener('change', mvUpdate); });
      mvUpdate();
      // "I followed the plan": fills the move with what the default plan holds after its latest decision
      var planNow = function () {   // [[ticker, share]]
        var A = D.plan && D.plan.auto, RT = A && A.rotation, X = A && A.boostx, W = RT && RT.whip;
        var stocks = function (k) {
          var h = (X && X.holdings) || [], st = ((X && X.vw && X.vw.stocks) || []).filter(function (s) { return h.indexOf(s.t) >= 0 && +s.w > 0; });
          var w = st.length ? st.map(function (s) { return [s.t, +s.w]; }) : h.map(function (t) { return [t, 1 / h.length]; });
          return w.map(function (x) { return [x[0], x[1] * k]; });
        };
        if (RT && RT.mode && RT.mode !== 'boost') return [[RT.mode, 1]];
        var hv = W ? (W.trade ? W.half : W.held) : null;
        if (hv) { var p = W.part == null ? 0.5 : W.part; return [[hv, p]].concat(p < 1 ? stocks(1 - p) : []); }
        return stocks(1);
      };
      var P = planNow(), pb = $('y2-mv-plan'), pr = function (x) { return Math.round(x * 1000) / 10; };
      if (pb && P.length) {
        pb.hidden = false;
        $('y2-mv-plan-what').textContent = 'Fills in today’s close: ' + P.map(function (x) { return x[0] === 'CASH' || x[0] === 'BIL' ? 'cash' : x[0] + ' ' + pr(x[1]) + '%'; }).join(', ');
        pb.addEventListener('click', function () {
          md_.value = today();
          var one = P.length === 1 ? P[0][0] : null;
          if (one === 'CASH' || one === 'BIL') mt.value = 'cash';
          else if (one === 'GLD' || one === 'TLT' || one === 'DBMF') mt.value = one;
          else { mt.value = 'mix'; mx.value = P.map(function (x) { return x[0] + ' ' + pr(x[1]); }).join(', '); }
          if (!(mn.value || '').trim()) mn.value = 'followed the plan at the ' + fmtDate(today(), { month: 'short', day: 'numeric' }) + ' close';
          mvUpdate();
          $('y2-mv-status').textContent += ' · now tap Save move';
        });
      }
      // with the GitHub token saved in this browser, Save move writes docs/my_calls.json straight away; else it opens the issue
      ms.addEventListener('click', function (ev) {
        var tk = ''; try { tk = localStorage.getItem('nibii-gh-token') || ''; } catch (e) {}
        if (!tk || ms.style.pointerEvents === 'none') return;
        ev.preventDefault();
        var d = md_.value, to = mt.value, w = to === 'mix' ? mixOf() : null, tot = 0, k;
        var e = { to: to, note: (mn.value || '').trim().slice(0, 300), at: new Date().toISOString() };
        if (w) { for (k in w) tot += w[k]; e.mix = {}; for (k in w) e.mix[k] = Math.round(w[k] / tot * 10000) / 10000; }
        var API = 'https://api.github.com/repos/danreed001-droid/NIBII/contents/docs/my_calls.json', H = { Authorization: 'Bearer ' + tk, Accept: 'application/vnd.github+json' };
        var st = $('y2-mv-status'), link = ms.href;
        var fail = function (why) { st.innerHTML = esc(why) + ' <a href="' + esc(link) + '" target="_blank" rel="noopener">Save it on GitHub instead ↗</a>'; };
        var b64e = function (t) { return btoa(unescape(encodeURIComponent(t))); }, b64d = function (t) { return decodeURIComponent(escape(atob(String(t).replace(/\s/g, '')))); };
        var save = function (tries) {
          return fetch(API + '?ref=main&t=' + Date.now(), { headers: H, cache: 'no-store' }).then(function (r) {
            if (!r.ok) throw new Error(r.status === 401 || r.status === 403 || r.status === 404 ? 'GitHub refused the token (it needs Contents: Read and write on NIBII).' : 'GitHub error ' + r.status + '.');
            return r.json();
          }).then(function (j) {
            var doc = JSON.parse(b64d(j.content));
            doc.moves = doc.moves || {}; doc.moves[d] = e;   // everything else in the file is kept as it is
            return fetch(API, { method: 'PUT', headers: { Authorization: H.Authorization, Accept: H.Accept, 'Content-Type': 'application/json' },
              body: JSON.stringify({ message: 'My move: ' + d + ' ' + (w ? mixText(w) : to), branch: 'main', sha: j.sha, content: b64e(JSON.stringify(doc, null, 1) + '\n') }) });
          }).then(function (r) {
            if ((r.status === 409 || r.status === 422) && tries < 2) return save(tries + 1);
            if (!r.ok) throw new Error('GitHub refused the save (' + r.status + ').');
            st.textContent = 'Saved to the repo: ' + fmtDate(d, { month: 'short', day: 'numeric', year: 'numeric' }) + ', ' + (w ? mixText(w) : mt.options[mt.selectedIndex].text) + '. The You (actual) line picks it up at the next scan.';
          });
        };
        st.textContent = 'Saving…';
        save(0).catch(function (x) { fail(x && x.message || 'Couldn’t reach GitHub.'); });
      });
    }
  })();
  });

  // My plans: the viewer's named stock lists (mtl/myplans.py; docs/my_calls.json "plans")
  __g("L853 (function () { if (!$(myplans)) return; var MP = (D.plan &", function () { (function () {
    if (!$('myplans')) return;
    var MP = (D.plan && D.plan.myPlans) || {}, names = Object.keys(MP);
    var pick = $('mp-pick'), nm = $('mp-name'), inp = $('mp-in'), note = $('mp-note'), sub = $('mp-submit');
    var md = { month: 'short', day: 'numeric', year: 'numeric' }, COL = ['var(--s-ccalls)', 'var(--s-boost)', 'var(--s-b100)', 'var(--s-cush)', 'var(--s-qqq)', 'var(--s-monb)', 'var(--s-strat)', 'var(--s-mon)', 'var(--s-spmo)', 'var(--s-calls)'];
    var hn = { stocks: 'its stocks', cash: 'cash', CASH: 'cash', DBMF: 'DBMF (managed futures)', TLT: 'TLT (Treasuries)', GLD: 'GLD (gold)', BIL: 'T-bills' };
    function hname(h) { if (!h) return '–'; if (h.indexOf('stocks+') === 0) return 'half its stocks, half ' + (hn[h.slice(7)] || h.slice(7)); return hn[h] || h; }
    function today() { try { return new Date().toLocaleDateString('en-CA', { timeZone: 'America/New_York' }); } catch (e) { return new Date().toISOString().slice(0, 10); } }
    function tickers() { return (inp.value || '').toUpperCase().split(/[\s,;]+/).filter(function (t) { return /^[A-Z][A-Z0-9.\-]{0,9}$/.test(t); }).filter(function (t, i, a) { return a.indexOf(t) === i; }).slice(0, 10); }
    pick.innerHTML = names.map(function (n) { return '<option value="' + esc(n) + '">' + esc(n) + '</option>'; }).join('') + '<option value="">＋ New plan</option>';
    function plan() { return pick.value; }
    function name() { return plan() || (nm.value || '').trim(); }
    function load() {
      var p = MP[plan()];
      nm.style.display = plan() ? 'none' : '';
      inp.value = p ? (p.stocks || []).join(', ') : '';
      note.value = '';
      update();
    }
    function update() {
      var t = tickers(), day = today(), n = name(), okName = /^[A-Za-z0-9][A-Za-z0-9 _&'\-]{0,29}$/.test(n);
      var full = !plan() && names.length >= 10;
      var block = {}; block[n] = {}; block[n][day] = { stocks: t, note: (note.value || '').trim().slice(0, 300), at: new Date().toISOString() };
      var body = 'My plans list from the Top 5 dashboard. Leave the block below as-is: the Calls intake workflow records it in docs/my_calls.json and closes this issue.\n\n```json\n' + JSON.stringify({ plans: block }) + '\n```\n';
      sub.href = 'https://github.com/danreed001-droid/NIBII/issues/new?title=' + encodeURIComponent('calls plans ' + n + ' ' + day) + '&body=' + encodeURIComponent(body);
      var cur = MP[plan()], same = cur && (cur.stocks || []).join(',') === t.join(',') && !note.value.trim();
      var msg = full ? 'You have 10 plans: change one of them' : !okName ? 'Give the plan a name (letters, digits, spaces)' : !t.length ? 'Enter at least one ticker' : same ? 'Same as this plan’s current list' : n + ': ' + t.join(', ');
      $('mp-status').textContent = msg;
      var ok = !full && okName && t.length && !same;
      sub.style.pointerEvents = ok ? '' : 'none';
      sub.style.opacity = ok ? '' : '0.5';
    }
    pick.addEventListener('change', load); [nm, inp, note].forEach(function (x) { x.addEventListener('input', update); });
    load();
    var last = function (c) { return c && c.length ? c[c.length - 1][1] : null; };
    $('mp-list').innerHTML = names.length ? names.map(function (n, i) {
      var P = MP[n], yv = last(P.curve), pv = last(P.plan), sv = last(P.spy), C = P.curve || [];
      return '<div class="mp-one"><p><b>' + esc(n) + '</b> · since ' + fmtDate(P.start, md) + ' · holds <b>' + esc(hname(P.holds)) + '</b>' + (P.next && P.next !== P.holds ? ' (after the next close: ' + esc(hname(P.next)) + ')' : '') +
        ' · stocks: ' + esc((P.stocks || []).join(', ') || '–') +
        (yv != null ? '<br>' + esc(n) + ' ' + pct(yv - 1) + ', the default plan ' + pct(pv != null ? pv - 1 : null) + ', SPY ' + pct(sv != null ? sv - 1 : null) + ' over the same time' : '') +
        (P.missing && P.missing.length ? ' <span class="neg">No price for ' + esc(P.missing.join(', ')) + ': check the ticker.</span>' : '') + '</p>' +
        (C.length >= 2 ? miniLines([[n, C, COL[i % COL.length]], ['Default plan', P.plan || [], 'var(--s-rot)'], ['SPY', P.spy || [], 'var(--s-spy)']], n + ' vs the default plan and SPY') : '<p class="note">Its chart starts after the first closes.</p>') + '</div>';
    }).join('') : '<p class="note">No plans yet. Pick ＋ New plan, give it a name, its stocks and why, and save it.</p>';
  })();
  });

  // Your plans and why: every weekly call and named-plan list with the viewer's reason
  __g("L899 (function () { if (!$(mylog)) return; var md = { month: s", function () { (function () {
    if (!$('mylog')) return;
    var md = { month: 'short', day: 'numeric', year: 'numeric' }, rows = [];
    var CL = { rotation: 'Follow the default plan', gold: '100% gold', bonds: '100% bonds', mf: '100% managed futures', auto: 'Auto mix', boost: 'Auto + news boost', boost100: 'Boost 100% (all stocks)', cushion: 'Boost + cushion', steps: 'Steps mix', cash: 'Cash', custom: 'Custom mix' };
    var C = (D.plan && D.plan.myCalls) || [];
    C.forEach(function (c, i) { rows.push({ d: c[0], plan: 'Your weekly call', what: CL[c[1]] || c[1], why: c[2], since: i + 1 < C.length ? 'in force until ' + fmtDate(C[i + 1][0], md) : 'in force now' }); });
    function lists(label, P) {
      (P && P.entries || []).forEach(function (e) {
        rows.push({ d: e[0], plan: label, what: e[1].join(', '), why: e[2], since: e[3] == null ? 'not traded yet' : pct(e[3]) + ' (default plan ' + pct(e[4]) + ')', good: e[3] != null && e[4] != null ? e[3] >= e[4] : null });
      });
    }
    var MP = (D.plan && D.plan.myPlans) || {};
    Object.keys(MP).forEach(function (n) { lists(n, MP[n]); });
    rows.sort(function (a, b) { return a.d < b.d ? 1 : a.d > b.d ? -1 : 0; });
    $('mylog-body').innerHTML = rows.map(function (r) {
      return '<tr><td class="num" data-l="Date">' + fmtDate(r.d, md) + '</td><td data-l="Plan">' + esc(r.plan) + '</td><td data-l="What">' + esc(r.what) + '</td><td class="why" data-l="Why">' + (r.why ? '“' + esc(r.why) + '”' : '<span class="muted">no note</span>') + '</td><td class="num' + (r.good == null ? '' : r.good ? ' pos' : ' neg') + '" data-l="Since then">' + r.since + '</td></tr>';
    }).join('') || '<tr><td colspan="5" class="muted">Nothing yet.</td></tr>';
    var nn = rows.filter(function (r) { return !r.why; }).length;
    $('mylog-note').textContent = 'A stock list’s “since then” runs from the close after you saved it to your next list for that plan (or today), with the default plan over the same days. Weekly calls are saved under Your calls above.' + (nn ? ' ' + nn + ' of ' + rows.length + ' have no note yet: add your reason when you save the next one.' : '');
  })();
  });

  // Paper record: the default plan's frozen, time-stamped forward test (mtl/paper.py; data/paper_ledger.json)
  __g("L922 (function () { var P = D.plan && D.plan.paper; if (!P || !$(", function () { (function () {
    var P = D.plan && D.plan.paper;
    if (!P || !$('paper')) return;
    var md = { month: 'short', day: 'numeric', year: 'numeric' };
    var hn = { CASH: 'cash', DBMF: 'DBMF (managed futures)', TLT: 'TLT (Treasuries)', GLD: 'GLD (gold)', SPY: 'SPY', BIL: 'T-bills' };
    function what(e) {
      if (!e) return '–';
      if (e.mode !== 'boost') return hn[e.mode] || e.mode;
      var cash = e.w && e.w.CASH ? ' + ' + Math.round(e.w.CASH * 100) + '% cash' : '';
      var hp = e.half ? (e.w && e.w[e.half] != null ? e.w[e.half] : 0.5) : 0;
      if (hp >= 0.999) return 'all in ' + (hn[e.half] || e.half) + ' (whipsaw switch; the stock list on hold: ' + (e.list || []).join(', ') + ')';
      return (hp ? Math.round(hp * 100) + '% in ' + (hn[e.half] || e.half) + ', the rest in ' : '') + (e.list || []).join(', ') + cash;
    }
    var fr = P.frozen || {}, ch = (P.rulesChanged || [])[0], up = (P.updates || [])[(P.updates || []).length - 1];
    $('pp-sub').textContent = 'Started ' + fmtDate(P.start, md) + ' · ' + P.entries + ' decision' + (P.entries === 1 ? '' : 's') + ' logged · ' +
      (ch ? 'rule code changed on ' + fmtDate(ch, md) + ' without an update note'
        : up ? 'rules updated on ' + fmtDate(up.since, md) + ': ' + up.what
        : 'rules unchanged since ' + fmtDate(fr.since || P.start, md)) + ' (fingerprint ' + ((up || fr).fingerprint || '').slice(0, 8) + ')';
    var S = P.status || {}, html = '<p>';
    html += 'Latest decision, for the next close: <b>' + esc(what(P.tonight)) + '</b>. ';
    if (S.sessions > 0) html += 'Over ' + S.sessions + ' session' + (S.sessions === 1 ? '' : 's') + ': paper record <b>' + pct(S.ret) + '</b>, SPY ' + pct(S.spy) + ', worst drop ' + pct(S.dd) + '. ';
    else html += 'The record starts with the first fill. ';
    html += (S.band ? 'Judged on the ' + P.bands[String(S.band)].label + ' range. ' : 'Too early to judge against the ranges (3 months at the earliest). ');
    html += (S.flags && S.flags.length) ? '<span class="neg">Warning: ' + esc(S.flags.join('; ')) + '.</span> ' : '<span class="pos">No warnings.</span> ';
    html += P.checked ? (P.diffs && P.diffs.length
      ? '<span class="neg">Replay check: ' + P.diffs.length + ' of ' + P.checked + ' logged days differ: ' + esc(P.diffs.map(function (x) { return x.d + ' (' + x.what + ')'; }).join('; ')) + '.</span>'
      : (P.checked === 1 ? 'Replay check: the logged day matches.' : 'Replay check: all ' + P.checked + ' logged days match.'))
      : 'Replay check: starts once a logged day has passed.';
    $('pp-now').innerHTML = html + '</p>';
    var C = P.curve || [], Sp = P.spy || [];
    if (C.length < 2) $('pp-chart').innerHTML = '<p class="note">The chart starts after the first closes.</p>';
    else {
      $('pp-chart').innerHTML = miniLines([['Paper record', C, 'var(--s-rot)'], ['SPY', Sp, 'var(--s-spy)']], 'Paper record vs SPY since the start');
    }
    var B = P.bands || {}, rows = '<thead><tr><th class="l">After</th><th>1 in 20 bad</th><th>Typical</th><th>Beat SPY</th><th>Typical drop</th></tr></thead><tbody>';
    Object.keys(B).sort(function (a, b) { return a - b; }).forEach(function (h) {
      var b = B[h], on = String(S.band) === h;
      rows += '<tr' + (on ? ' style="font-weight:600"' : '') + '><td class="l">' + esc(b.label) + (on ? ' (now)' : '') + '</td><td>' + pct(b.p5) + '</td><td>' + pct(b.p50) + '</td><td>' + Math.round(b.ahead * 100) + '%</td><td>' + pct(b.dd50, 0) + '</td></tr>';
    });
    $('pp-bands').innerHTML = rows + '</tbody>';
    $('pp-log').innerHTML = '<p class="note">Warning signs: the latest 3, 6 or 12 months (the longest reached) below the 1-in-20 floor for that length, trailing SPY by more than the 1-in-10 margin, or a drop deeper than the backtest’s worst (' + pct(P.worstDD, 0) + '). Trailing SPY in a single year is not one: the backtest did that 1 year in 5.</p>' +
      '<p class="note">Latest decisions: ' + (P.last || []).map(function (e) {
        var t = e.at ? new Date(e.at).toLocaleString(undefined, { month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York' }) + ' ET' : '';
        return fmtDate(e.d, { month: 'short', day: 'numeric' }) + ': ' + esc(what(e)) + (t ? ' <span class="muted">(logged ' + esc(t) + ')</span>' : '');
      }).join(' · ') + '</p>';
  })();
  });

  function spark(vals, w, h) {
    if (!vals || vals.length < 2) return '';
    var lo = Math.min.apply(null, vals), hi = Math.max.apply(null, vals), n = vals.length;
    var d = vals.map(function (v, i) { return (i ? 'L' : 'M') + (i / (n - 1) * w).toFixed(1) + ' ' + (h - 3 - (v - lo) / (hi - lo || 1) * (h - 6)).toFixed(1); }).join('');
    var c = vals[n - 1] >= vals[0] ? 'var(--pos)' : 'var(--neg)';
    return '<svg class="spark" viewBox="0 0 ' + w + ' ' + h + '" preserveAspectRatio="none" aria-hidden="true"><path d="' + d + '" style="stroke:' + c + '" vector-effect="non-scaling-stroke"></path></svg>';
  }

  // the lookups the holding cards read (defined before the plan's holdings are drawn: a card drawn earlier
  // found them undefined and the script stopped, blanking every section after it)
  var ES_HELD; __g("L977 var ES_HELD = (D.plan && D.plan.auto && D.plan.auto.rotation", function () { ES_HELD = (D.plan && D.plan.auto && D.plan.auto.rotation && D.plan.auto.rotation.earnsell && D.plan.auto.rotation.earnsell.held) || {}; });
  var GR, GSEC; __g("L978 var GR = D.sectorRsi || null, GSEC = {Information Technolog", function () { GR = D.sectorRsi || null; GSEC = {'Information Technology': 'XLK', 'Technology': 'XLK', 'Communication Services': 'XLC', 'Consumer Discretionary': 'XLY',
    'Consumer Cyclical': 'XLY', 'Consumer Staples': 'XLP', 'Consumer Defensive': 'XLP', 'Energy': 'XLE', 'Financials': 'XLF', 'Financial Services': 'XLF',
    'Health Care': 'XLV', 'Healthcare': 'XLV', 'Industrials': 'XLI', 'Materials': 'XLB', 'Basic Materials': 'XLB', 'Real Estate': 'XLRE', 'Utilities': 'XLU'}; });
  var VB; __g("L981 var VB = D.volBreak || {};", function () { VB = D.volBreak || {}; });
  // holdings
  __g("L983 $(hold-hint).textContent = the basic ranking only, not yo", function () { $('hold-hint').textContent = 'the basic ranking only, not your plan (your plan’s stocks are above)' + (D.signalDay ? ' · after Monday’s trades' : '') + ' · 6-1m = return from 6 months to 1 month ago';
  });
  var PART; __g("L984 var PART = (function () { var RT0 = D.plan && D.plan.auto &&", function () { PART = (function () { var RT0 = D.plan && D.plan.auto && D.plan.auto.rotation, W0 = RT0 && RT0.whip; return W0 && W0.half && (W0.part == null ? 0.5 : W0.part) < 1 ? 1 - (W0.part == null ? 0.5 : W0.part) : 1; })(); });   // the stock part of the account
  __g("L985 (function () { // the default plans own holdings, with thei", function () { (function () {   // the default plan's own holdings, with their weights (rule 12), or where the account sits when out of stocks
    var RT = D.plan && D.plan.auto && D.plan.auto.rotation, W = RT && RT.whip, PH = D.planHoldings;
    var hint = $('plan-hold-hint'), box = $('plan-holdings');
    if (!PH) { $('plan-hold-label').hidden = true; box.hidden = true; return; }
    var out = RT && RT.mode && RT.mode !== 'boost' ? RT.mode : (W && W.half && (W.part == null ? 0.5 : W.part) >= 1 ? W.half : null);
    if (out) {
      hint.textContent = 'decided at the last close, traded at the next close';
      box.innerHTML = '<article class="hold"><div class="hold-top"><span class="rank">100%</span></div><div><div class="tk">' + esc(out) + '</div><div class="nm">' + (ROTN[out] || esc(out)) + '</div></div>' +
        '<p class="small" style="margin:8px 0 0">The default plan is out of stocks' + (RT.mode === 'boost' ? ' (whipsaw switch)' : '') + ': the whole account in ' + (ROTN[out] || esc(out)) + '.</p>' + whyOut(RT, W, out) + '</article>';
      return;
    }
    var tot = PH.reduce(function (a, h) { return a + (h.w || 0); }, 0) * PART, rest = Math.max(0, 1 - tot);
    hint.textContent = (D.signalDay ? 'after Monday’s trades · ' : '') + 'the default plan · % = share of the whole account (adds to 100%' + (rest > 0.001 ? ' with ' + Math.round(rest * 1000) / 10 + '% ' + (PART < 1 ? 'in the whipsaw switch’s asset or cash' : 'in cash or the haven pick') : '') + ') · 2× vol = rule 12, 2× earnings = rule 13 · dollar amounts in “Your plan” below';
    box.innerHTML = PH.map(function (h) { return holdCard(h, true); }).join('');
  })();
  });
  __g("L1000 (function () { var O = D.option; if (!O) return; var md = { ", function () { (function () {
    var O = D.option;
    if (!O) return;
    var md = { month: 'short', day: 'numeric' };
    var usd = function (x) { return '$' + (x >= 100 ? x.toFixed(0) : x.toFixed(2)); };
    $('optcheck').innerHTML =
      '<p class="chart-title">Option check · #1 ' + esc(O.t) + '</p>' +
      '<p class="chart-sub">Optional add-on: a 4-week at-the-money call on the #1 stock (strike ≈ ' + usd(O.price) + ', expiring ' + fmtDate(O.expiry, md) + '), sized at about 2% of the account. ' +
      'It only paid in testing when the call was cheap.</p>' +
      '<div class="stats" style="margin-top:8px">' +
      '<div class="stat"><span class="stat-label">Cheap: buy at or under</span><span class="stat-value pos">' + usd(O.cheap) + '</span><span class="stat-sub">' + pct(O.cheap / O.price, 1) + ' of the price</span></div>' +
      '<div class="stat"><span class="stat-label">Skip if over</span><span class="stat-value neg">' + usd(O.skip) + '</span><span class="stat-sub">' + pct(O.skip / O.price, 1) + ' of the price</span></div>' +
      '<div class="stat"><span class="stat-label">Usual 4-week move</span><span class="stat-value">' + pct(O.usual, 1) + '</span><span class="stat-sub">≈ ' + usd(O.usualUsd) + ' (last year)</span></div>' +
      '<div class="stat"><span class="stat-label">Swing (HV, 3 months)</span><span class="stat-value">' + pct(O.hv, 0) + '</span><span class="stat-sub">fair call ≈ ' + usd(O.fair) + '</span></div></div>' +
      '<p class="note" style="margin-top:8px">' + (O.earningsInside ? '<b class="neg">Earnings ' + fmtDate(O.earnings, md) + ' fall inside the 4 weeks — options are usually overpriced; skip this one.</b> ' :
        (O.earnings ? 'Next earnings ' + fmtDate(O.earnings, md) + ' (after expiry). ' : 'Check the earnings date before buying. ')) +
      'Compare your broker’s ask price for the call with the numbers above. Between them is borderline. A rough guide from a backtest with modelled option prices, not a recommendation.</p>';
    $('optcheck').hidden = false;
  })();
  });
  function revCell(v) {   // analyst estimate revisions: 90-day change in this year's EPS estimate, raised / cut in 30 days
    if (!v) return '<span class="muted">–</span>';
    var a = v.eps90 != null ? '<span class="' + tone(v.eps90) + '">' + pct(v.eps90, Math.abs(v.eps90) < 0.1 ? 1 : 0) + '</span>' : '–';
    var b = v.up30 != null ? '<span class="small muted"> ↑' + v.up30 + ' ↓' + v.down30 + '</span>' : '';
    return '<span style="white-space:nowrap">' + a + b + '</span>';
  }
  function earnIn(h) {   // whole days from the prices' date to the next earnings report, or null
    if (!h.earn || !D.asOf) return null;
    return Math.round((Date.parse(h.earn.slice(0, 10)) - Date.parse(D.asOf.slice(0, 10))) / 864e5);
  }
  function grpLines(h) {   // the stock's sector and theme: RSI tonight and 6-month return (Sector and theme RSI section)
    if (!GR || !GR.hist) return '';
    var H = GR.hist, e = H.dates.length - 1, out = '';
    function line(lab, name, rs, r6, title) {
      if (rs == null) return '';
      var rc = rs > 70 ? 'neg' : rs < 30 ? 'pos' : '';
      return '<div class="grp-line" title="' + esc(title) + '"><span class="muted">' + lab + '</span>' +
        '<span class="grp-v"><span class="' + rc + '">RSI ' + Math.round(rs) + '</span>' + (r6 == null ? '' : ' <span class="r6pill ' + (r6 >= 0 ? 'r6p' : 'r6n') + '">' + (r6 >= 0 ? '+' : '') + Math.round(r6 * 100) + '%</span>') + '</span></div>' + (lab === 'Theme' ? '<div class="grp-n">' + esc(name) + '</div>' : '');
    }
    var f = GSEC[h.sec];
    if (f && H.sectors[f]) out += line('Sector', h.sec, H.sectors[f][e], (H.r6s || {})[f] ? H.r6s[f][e] : null, h.sec + ' (' + f + '): 14-day RSI and 6-month return');
    var g = (GR.tickers || {})[h.t];
    if (g && H.themes[g]) out += line('Theme', g, H.themes[g][e], (H.r6t || {})[g] ? H.r6t[g][e] : null, g + ' (' + (H.n[g] || '?') + ' S&P 500 stocks): 14-day RSI and 6-month return of their equal-weight index');
    return out ? '<div class="grp-box">' + out + '</div>' : '';
  }
  function vbTag(t) {   // heavy-volume break warning (mtl/volbreak.py): information only, the plan does not act on it
    var v = VB[t];
    if (!v) return '';
    var x = v.vr.toFixed(1) + '× normal volume, down ' + Math.abs(Math.round(v.chg * 100)) + '% over 20 days';
    if (v.kind === 'break') return '<span class="tag sell" title="' + esc(x + ', while its sector (' + (v.sector || v.fund) + ') is falling and only ' + v.down + ' of 11 sectors are. Since 2000, plan picks in this spot kept falling over the next 4 weeks (the heavier the volume, the harder); the same dip on light volume bounced. Information only: the plan does not act on it.') + '">heavy-volume break</span> ';
    return '<span class="tag ndx" title="' + esc(x + ', while ' + v.down + ' of 11 sectors are falling: a market-wide dip. Since 2000, plan picks dipping on heavy volume in a market-wide dip bounced hardest (panic selling). Information only.') + '">panic volume</span> ';
  }
  function holdCard(h, plan) {
    var en = earnIn(h), soon = en != null && en >= 0 && en <= 7;
    var ew = plan ? ES_HELD[h.t] : null;
    var ewTag = ew ? (ew.sell ? '<span class="tag sell" title="Fell ' + (ew.chg * 100).toFixed(1) + '% on its earnings report near its 52-week high, then kept falling: sold at the next close (rule 23)">sell: earnings</span> ' : '<span class="tag earn" title="Fell ' + (ew.chg * 100).toFixed(1) + '% on its earnings report near its 52-week high: sold if it closes 3%+ down on a day or makes a new low by ' + esc(ew.until || '') + ' (rule 23)">earnings watch</span> ') : '';
    var tap = h.chart ? ' data-t="' + esc(h.t) + '" tabindex="0" role="button" aria-expanded="false" aria-controls="swpanel" aria-label="' + esc(h.t) + ': show swing chart"' : '';
    return '<article class="hold' + (soon ? ' earn-soon' : '') + '"' + tap + '><div class="hold-top"><span class="rank">#' + (h.rank || '–') + '</span><span>' + ewTag + vbTag(h.t) + (soon ? '<span class="tag earn" title="Earnings report within a week: the big move often comes on the report">' + (en === 0 ? 'Earnings today' : 'Earnings in ' + en + 'd') + '</span> ' : '') + (h.new ? '<span class="tag buy">buy Mon</span> ' : '') + (h.ndx ? '<span class="tag ndx" title="Nasdaq-100 only">NDX</span>' : '') + '</span></div>' +
      '<div><div class="tk">' + esc(h.t) + (plan && h.w ? ' <span class="small"><b>' + Math.round(h.w * PART * 1000) / 10 + '%</b></span>' + (h.buying ? ' <span class="tag buy" title="more buying than selling volume: twice the money (rule 12)">2× vol</span>' : '') + (h.earnHit ? ' <span class="tag buy" title="jumped 3%+ on its last earnings report within 3 months: twice the money (rule 13)">2× earnings</span>' : '') : '') + '</div><div class="nm" title="' + esc(h.n) + '">' + esc(h.n) + '</div></div>' +
      '<div><div class="big ' + tone(h.score) + '">' + pct(h.score, 0) + '</div><div class="small">6-1m · ' + pct(h.vsSpy, 0) + ' vs SPY</div></div>' +
      spark(h.spark, 200, 44) +
      '<div class="kv"><span>Held</span><b>' + (h.new ? 'new' : (h.weeks || 0) + ' wk') + '</b><span>Since buy</span><b class="' + tone(h.sinceRet) + '">' + pct(h.sinceRet) + '</b>' +
      '<span>1 month</span><b class="' + tone(h.r1m) + '">' + pct(h.r1m) + '</b><span>Off high</span><b>' + pct(h.offHigh) + '</b>' +
      '<span title="Analysts’ estimate of this year’s earnings: change over 90 days · raised / cut in the last 30 days">Estimates</span><b>' + revCell(h.rev) + '</b>' +
      '<span title="Next earnings report (Yahoo)">Earnings</span><b style="white-space:nowrap' + (soon ? ';color:var(--gold)' : '') + '">' + (en == null ? '–' : fmtDate(h.earn.slice(0, 10), { month: 'short', day: 'numeric' }) + ' · ' + en + 'd') + '</b></div>' +
      '<div style="display:flex;justify-content:space-between;align-items:center"><span class="small">' + esc(h.sec) + '</span>' + trend(h.trend) + '</div>' + grpLines(h) +
      (h.chart ? '<div class="chart-hint">Swing chart ›</div>' : '') + '</article>';
  }
  __g("L1067 $(holdings).innerHTML = D.holdings.slice().sort(function (", function () { $('holdings').innerHTML = D.holdings.slice().sort(function (a, b) { return (a.rank || 99) - (b.rank || 99); }).map(function (h) { return holdCard(h, false); }).join('');
  });

  // swing chart panel: tap a card to open it
  var HB = {}; __g("L1070 D.table.forEach(function (r) { if (r.chart) HB[r.t] = r; });", function () { D.table.forEach(function (r) { if (r.chart) HB[r.t] = r; });
  }); __g("L1070 D.holdings.concat(D.planHoldings || []).forEach(function (h)", function () { D.holdings.concat(D.planHoldings || []).forEach(function (h) { if (h.chart) HB[h.t] = h; });
  });
  var openT = {};   // panel id -> ticker shown
  function svgEl(tag, a, txt) { var e = el(tag, a); if (txt != null) e.textContent = txt; return e; }
  // candlestick patterns (mtl/candlepat.py) on the swing charts: a selector, the markers, and the candle-noise reading
  var PTN = { BE: 'Bullish engulfing', SE: 'Bearish engulfing', HM: 'Hammer', SS: 'Shooting star', DJ: 'Doji', MS: 'Morning star', ES: 'Evening star', WS: 'Three white soldiers', BC: 'Three black crows', RE: 'Re-entry (two red lows, then a close above both opens)' };
  var PTBULL = { BE: 1, HM: 1, MS: 1, WS: 1, RE: 1 }, PTBEAR = { SE: 1, SS: 1, ES: 1, BC: 1 };
  var PTSEL = 'all';
  __g("L1077 try { PTSEL = localStorage.getItem(nibii-pt) || all; } c", function () { try { PTSEL = localStorage.getItem('nibii-pt') || 'all'; } catch (e) {}
  });
  var SWN = 252;   // the swing chart's range in sessions: 63 / 126 / 252 (3M / 6M / 1Y), remembered in the browser
  __g("L1079 try { SWN = +(localStorage.getItem(nibii-swn) || 252) || 2", function () { try { SWN = +(localStorage.getItem('nibii-swn') || 252) || 252; } catch (e) {}
  });
  var WKC = true;   // weekly candles drawn hollow around their days on the daily swing charts (owner's ask, Nov 21, 2026)
  __g("L1081 try { WKC = localStorage.getItem(nibii-wkc) !== 0; } cat", function () { try { WKC = localStorage.getItem('nibii-wkc') !== '0'; } catch (e) {}
  });
  function ptShown(code) { return PTSEL === 'all' || (PTSEL === 'bull' && PTBULL[code]) || (PTSEL === 'bear' && PTBEAR[code]) || PTSEL === code; }
  function ptBar(C) {
    if (!C.pt) return '';
    var opts = [['all', 'All patterns'], ['bull', 'Bullish only'], ['bear', 'Bearish only'], ['none', 'None']].concat(Object.keys(PTN).map(function (k) { return [k, PTN[k]]; }));
    var cnt = {}; C.pt.forEach(function (p) { cnt[p[1]] = (cnt[p[1]] || 0) + 1; });
    var sel = '<select class="ptsel" aria-label="Candle patterns">' + opts.map(function (o) { return '<option value="' + o[0] + '"' + (o[0] === PTSEL ? ' selected' : '') + '>' + o[1] + (cnt[o[0]] ? ' (' + cnt[o[0]] + ')' : '') + '</option>'; }).join('') + '</select>';
    var N = C.nz, nz = '';
    if (N) {
      var hot = N.flips >= 0.65 || N.wick >= 0.6 || (N.eff != null && N.eff <= 0.08);
      nz = '<span class="nzread' + (hot ? ' hot' : '') + '" title="Last 21 sessions. Flips: share of days whose move reverses the day before (the choppiest tenth of S&amp;P 500 stocks read 65%+). Wick: share of each day\'s range that is wick (choppiest tenth 62%+). Net: the net move over the sum of daily moves (lowest tenth 4% or less).">Candle noise, 21 sessions: flips <b>' + Math.round(N.flips * 100) + '%</b> · wick <b>' + (N.wick == null ? '–' : Math.round(N.wick * 100) + '%') + '</b> · net <b>' + (N.eff == null ? '–' : Math.round(N.eff * 100) + '%') + '</b>' + (hot ? ' · choppy' : '') + '</span>';
    }
    return '<div class="swpat"><label>Candle patterns ' + sel + '</label>' + nz + '<span class="ptkey">Green dot under a candle: a bullish pattern; red over it: bearish; grey: doji. Hover a day for the names.</span></div>';
  }
  function drawSwing(t, pid) {
    var h = HB[t], C0 = h.chart, panel = $(pid || 'swpanel');
    var C = C0;
    if (SWN && C0.c.length > SWN) {   // zoomed in: the last SWN sessions; the Friday read in force at the window's start carries in
      var cs = C0.c.slice(-SWN), d0 = cs[0][0], fr = C0.fri.filter(function (f) { return f[0] >= d0; }), pre = C0.fri.filter(function (f) { return f[0] < d0; });
      if (pre.length) fr = [[d0].concat(pre[pre.length - 1].slice(1))].concat(fr);
      C = Object.assign({}, C0, { c: cs, fri: fr });
    }
    var READ = { up: ['up', 'Uptrend'], down: ['down', 'Downtrend'], chop: ['chop', 'Mixed'] };
    var rd = READ[C.now] || ['chop', 'No read'];
    var A = D.plan && D.plan.auto, counts = A && A.down.indexOf(t) >= 0;
    panel.innerHTML = '<div class="swhead"><div><h3>' + esc(t) + ' · daily swings <span class="swread ' + rd[0] + '">' + rd[1] + ' now</span></h3>' +
      '<p class="chart-sub">' + esc(h.n) + ' · last ' + C.c.length + ' sessions · ▼ swing high, ▲ swing low</p></div>' +
      '<button type="button" class="x">Close</button></div>' + ptBar(C) + '<div class="swrng" role="group" aria-label="Chart range">' + [[63, '3M'], [126, '6M'], [252, '1Y']].map(function (r) { return '<button type="button" data-n="' + r[0] + '" aria-pressed="' + (SWN === r[0]) + '">' + r[1] + '</button>'; }).join('') + '</div>' + '<label class="wkc"><input type="checkbox" class="wkcb"' + (WKC ? ' checked' : '') + '> Weekly candles (hollow: blue = week up, yellow = week down)</label><div class="swchart"></div>' +
      '<p class="swnote">A swing high is the highest high of 7 days (3 before, 3 after), so it is only known 3 days later; lows likewise. ' +
      '<b>HH/LH</b> = higher/lower than the previous swing high, <b>HL/LL</b> = vs the previous swing low. Down = the last two swings are both LH/LL; up = both HH/HL; otherwise mixed. ' +
      (counts ? '<b>This holding is in a downtrend at the signal close and counts toward the auto mix (each one down moves 20% to the sleeve: 1 → 80/20, 2 → 60/40, 3+ → 40/60).</b>' : 'The auto mix moves 20% to the sleeve for each holding that reads down at Friday’s close (1 → 80/20, 2 → 60/40, 3+ → 40/60).') + '</p>';
    panel.querySelector('.x').onclick = function () { closeSwing(panel.id); };
    var ps = panel.querySelector('.ptsel');
    if (ps) ps.onchange = function () { PTSEL = ps.value; try { localStorage.setItem('nibii-pt', PTSEL); } catch (e) {} drawSwing(t, panel.id); };
    panel.querySelectorAll('.swrng button').forEach(function (bt) { bt.onclick = function () { SWN = +bt.dataset.n; try { localStorage.setItem('nibii-swn', String(SWN)); } catch (e) {} drawSwing(t, panel.id); }; });
    var wb = panel.querySelector('.wkcb');
    if (wb) wb.onchange = function () { WKC = wb.checked; try { localStorage.setItem('nibii-wkc', WKC ? '1' : '0'); } catch (e) {} drawSwing(t, panel.id); };
    var box = panel.querySelector('.swchart'), W = Math.max(300, box.clientWidth), PH = Math.round(Math.min(340, Math.max(220, W * 0.42))), SH = 26, H = PH + SH + 26;
    var m = { l: 52, r: 10, t: 22, b: 8 }, n = C.c.length, step = (W - m.l - m.r) / n;
    var lo = Infinity, hi = -Infinity; C.c.forEach(function (b) { lo = Math.min(lo, b[3]); hi = Math.max(hi, b[2]); });
    var pad = (hi - lo) * 0.09; lo -= pad; hi += pad;
    function X(i) { return m.l + (i + 0.5) * step; }
    function Y(v) { return m.t + (1 - (v - lo) / (hi - lo)) * (PH - m.t - m.b); }
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': t + ' daily candles with swing labels' });
    var g = el('g', { class: 'grid axis' }); svg.appendChild(g);
    var span = hi - lo, raw = span / 4, mag = Math.pow(10, Math.floor(Math.log10(raw))), stp = [1, 2, 2.5, 5, 10].map(function (k) { return k * mag; }).find(function (v) { return v >= raw; });
    for (var v = Math.ceil(lo / stp) * stp; v <= hi; v += stp) {
      g.appendChild(el('line', { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }));
      g.appendChild(svgEl('text', { x: m.l - 6, y: Y(v) + 4, 'text-anchor': 'end' }, '$' + (v >= 100 ? Math.round(v) : v.toFixed(v >= 10 ? 0 : 1))));
    }
    var idx = {}; C.c.forEach(function (b, i) { idx[b[0]] = i; });
    if (WKC) {   // each week as a hollow candle spanning its days, behind the daily candles
      var wk = [], cw = null;
      C.c.forEach(function (b, i) {
        var dd = new Date(b[0] + 'T12:00:00Z'), mon = new Date(dd.getTime() - ((dd.getUTCDay() + 6) % 7) * 864e5).toISOString().slice(0, 10);
        if (!cw || cw.k !== mon) { cw = { k: mon, a: i, z: i, o: b[1], h: b[2], l: b[3], c: b[4] }; wk.push(cw); }
        else { cw.z = i; cw.h = Math.max(cw.h, b[2]); cw.l = Math.min(cw.l, b[3]); cw.c = b[4]; }
      });
      wk.forEach(function (w) {
        var col = w.c >= w.o ? 'var(--wkup)' : 'var(--wkdn)', x0 = X(w.a) - step * 0.46, x1 = X(w.z) + step * 0.46, xm = (X(w.a) + X(w.z)) / 2;
        var y0 = Y(Math.max(w.o, w.c)), y1 = Y(Math.min(w.o, w.c));
        svg.appendChild(el('line', { class: 'wkwick', x1: xm, x2: xm, y1: Y(w.h), y2: y0, style: 'stroke:' + col }));
        svg.appendChild(el('line', { class: 'wkwick', x1: xm, x2: xm, y1: y1, y2: Y(w.l), style: 'stroke:' + col }));
        svg.appendChild(el('rect', { class: 'wkbox', x: x0, y: y0, width: x1 - x0, height: Math.max(1, y1 - y0), rx: 2, style: 'stroke:' + col + ';fill:' + col }));
      });
    }
    var bw = Math.max(1.4, step * 0.62);
    C.c.forEach(function (b, i) {
      var col = b[4] >= b[1] ? 'var(--pos)' : 'var(--neg)', x = X(i);
      svg.appendChild(el('line', { class: 'wick', x1: x, x2: x, y1: Y(b[2]), y2: Y(b[3]), style: 'stroke:' + col }));
      var y0 = Y(Math.max(b[1], b[4])), y1 = Y(Math.min(b[1], b[4]));
      svg.appendChild(el('rect', { x: x - bw / 2, y: y0, width: bw, height: Math.max(1, y1 - y0), rx: Math.min(1.5, bw / 3), style: 'fill:' + col }));
    });
    if (C.pt && PTSEL !== 'none') {
      var ptAt = {};
      C.pt.forEach(function (p) { if (p[0] in idx && ptShown(p[1])) (ptAt[p[0]] = ptAt[p[0]] || []).push(p[1]); });
      Object.keys(ptAt).forEach(function (d) {
        var i = idx[d], b = C.c[i], x = X(i), cs = ptAt[d], bull = cs.filter(function (c) { return PTBULL[c]; }), bear = cs.filter(function (c) { return PTBEAR[c]; }), dj = cs.indexOf('DJ') >= 0;
        if (bull.length) { svg.appendChild(el('circle', { class: 'ptm', cx: x, cy: Y(b[3]) + 9, r: 3, style: 'fill:var(--pos)' })); if (step >= 6) svg.appendChild(svgEl('text', { class: 'ptl', x: x, y: Y(b[3]) + 21, 'text-anchor': 'middle', style: 'fill:var(--pos)' }, bull.join(' '))); }
        if (bear.length || dj) { var col = bear.length ? 'var(--neg)' : 'var(--muted)'; svg.appendChild(el('circle', { class: 'ptm', cx: x, cy: Y(b[2]) - 9, r: 3, style: 'fill:' + col })); if (step >= 6) svg.appendChild(svgEl('text', { class: 'ptl', x: x, y: Y(b[2]) - 15, 'text-anchor': 'middle', style: 'fill:' + col }, bear.concat(dj ? ['DJ'] : []).join(' '))); }
      });
    }
    var labelAll = step >= 7, sws = C.sw.filter(function (s) { return s.d in idx; });
    sws.forEach(function (s, j) {
      var x = X(idx[s.d]), isH = s.k === 'h', down = s.l === 'LH' || s.l === 'LL', col = down ? 'var(--neg)' : 'var(--pos)';
      var y = Y(s.p) + (isH ? -6 : 6), tri = isH ? 'M' + (x - 4) + ' ' + (y - 5) + 'L' + (x + 4) + ' ' + (y - 5) + 'L' + x + ' ' + y + 'Z' : 'M' + (x - 4) + ' ' + (y + 5) + 'L' + (x + 4) + ' ' + (y + 5) + 'L' + x + ' ' + y + 'Z';
      svg.appendChild(el('path', { d: tri, style: 'fill:' + col }));
      if (labelAll || j >= sws.length - 4) svg.appendChild(svgEl('text', { class: 'lbl', x: x, y: isH ? y - 8 : y + 16, 'text-anchor': 'middle' }, s.l));
    });
    // Friday reads
    var strip = el('g', { class: 'strip' }); svg.appendChild(strip);
    var SC = { up: 'var(--pos)', down: 'var(--neg)', chop: 'var(--muted)' }, ST = { up: 'up', down: 'DOWN', chop: 'mixed' };
    C.fri.forEach(function (f, j) {
      if (!(f[0] in idx)) return;
      var a = idx[f[0]], b = j + 1 < C.fri.length && C.fri[j + 1][0] in idx ? idx[C.fri[j + 1][0]] : n, x0 = m.l + (a + 0.5) * step, x1 = m.l + (b + 0.5) * step;
      x1 = Math.min(x1, W - m.r);
      strip.appendChild(el('rect', { x: x0 + 1, y: PH + 6, width: Math.max(1, x1 - x0 - 2), height: SH - 6, rx: 3, style: 'fill:' + (SC[f[1]] || 'var(--hairline)') + ';opacity:' + (f[1] === 'chop' || !f[1] ? 0.45 : 0.85) }));
      if (x1 - x0 > 34) strip.appendChild(svgEl('text', { x: (x0 + x1) / 2, y: PH + 6 + (SH - 6) / 2 + 3.5, 'text-anchor': 'middle', style: 'fill:' + (f[1] === 'chop' || !f[1] ? 'var(--ink)' : '#fff') }, ST[f[1]] || '–'));
    });
    svg.appendChild(svgEl('text', { x: m.l - 6, y: PH + 6 + (SH - 6) / 2 + 3.5, 'text-anchor': 'end', style: 'fill:var(--muted);font-size:10px' }, 'Fri read'));
    var ax = el('g', { class: 'axis' }); svg.appendChild(ax);
    C.c.forEach(function (b, i) { if (i && b[0].slice(5, 7) !== C.c[i - 1][0].slice(5, 7)) ax.appendChild(svgEl('text', { x: X(i), y: H - 4, 'text-anchor': 'middle' }, fmtDate(b[0], { month: 'short' }))); });
    var cross = el('line', { class: 'cross', y1: m.t, y2: PH, visibility: 'hidden' }); svg.appendChild(cross);
    var tip = document.createElement('div'); tip.className = 'tip'; tip.hidden = true;
    box.innerHTML = ''; box.appendChild(svg); box.appendChild(tip);
    svg.addEventListener('pointermove', function (e) {
      var r = svg.getBoundingClientRect(), sx = (e.clientX - r.left) / r.width * W, i = Math.max(0, Math.min(n - 1, Math.floor((sx - m.l) / step))), b = C.c[i];
      cross.setAttribute('x1', X(i)); cross.setAttribute('x2', X(i)); cross.setAttribute('visibility', 'visible');
      var sw = C.sw.filter(function (s) { return s.d === b[0]; }).map(function (s) { return s.l; }).join(' ');
      var pts = (C.pt || []).filter(function (p) { return p[0] === b[0]; }).map(function (p) { return PTN[p[1]] || p[1]; }).join(', ');
      if (pts) sw = (sw ? sw + ' · ' : '') + pts;
      tip.innerHTML = '<div style="margin-bottom:3px">' + fmtDate(b[0], { weekday: 'short', month: 'short', day: 'numeric' }) + (sw ? ' · <b>' + sw + '</b>' : '') + '</div>' +
        '<div class="row">O <b>' + b[1].toFixed(2) + '</b> H <b>' + b[2].toFixed(2) + '</b></div><div class="row">L <b>' + b[3].toFixed(2) + '</b> C <b>' + b[4].toFixed(2) + '</b></div>';
      tip.hidden = false; var bx = X(i) / W * r.width, left = bx + 12; if (left + tip.offsetWidth > r.width) left = bx - tip.offsetWidth - 12;
      tip.style.left = Math.max(0, left) + 'px'; tip.style.top = '8px';
    });
    svg.addEventListener('pointerleave', function () { tip.hidden = true; cross.setAttribute('visibility', 'hidden'); });
  }
  var SWSEL = { swpanel: '.hold[data-t]', swpanel2: '.dk[data-t]' };
  function closeSwing(pid) {
    openT[pid] = null; $(pid).hidden = true;
    document.querySelectorAll(SWSEL[pid]).forEach(function (c) { c.setAttribute('aria-expanded', 'false'); });
  }
  function openSwing(t, pid, cardEl) {
    pid = pid || 'swpanel';
    if (openT[pid] === t) { closeSwing(pid); return; }
    openT[pid] = t; $(pid).hidden = false;
    // drop the chart down right under the tapped card (full row in the grid)
    var card = cardEl || document.querySelector(SWSEL[pid] + '[data-t="' + t + '"]');
    if (card) {   // after the last card on the tapped card's row, so the row stays intact
      var panel = $(pid), grid = card.parentNode;
      panel.hidden = true;            // measure the rows without the panel in the way
      var row = card.offsetTop, last = card;
      Array.prototype.forEach.call(grid.children, function (c) { if (c !== panel && c.offsetTop === row) last = c; });
      if (last.nextSibling !== panel) grid.insertBefore(panel, last.nextSibling);
      panel.hidden = false;
    }
    document.querySelectorAll(SWSEL[pid]).forEach(function (c) { c.setAttribute('aria-expanded', String(c.getAttribute('data-t') === t)); });
    drawSwing(t, pid);
    $(pid).scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }
  __g("L1222 [holdings, plan-holdings].forEach(function (id) { $(id).", function () { ['holdings', 'plan-holdings'].forEach(function (id) {
    $(id).addEventListener('click', function (e) { var c = e.target.closest('.hold[data-t]'); if (c) openSwing(c.getAttribute('data-t'), null, c); });
    $(id).addEventListener('keydown', function (e) { var c = e.target.closest('.hold[data-t]'); if (c && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); openSwing(c.getAttribute('data-t'), null, c); } });
  });
  });
  __g("L1226 (function () { // the \"any stock\" chart at the bottom (docs/", function () { (function () {   // the "any stock" chart at the bottom (docs/ohlc.json from mtl/pickchart.py; owner's ask, Nov 21, 2026)
    var inp = $('pk-in');
    if (!inp) return;
    var PK = null, loading = false, waiters = [], pkN = 126, pkT = null;
    try { pkN = +(localStorage.getItem('nibii-pkn') || 126) || 126; pkT = localStorage.getItem('nibii-pkt'); } catch (e) {}
    var sub = $('pk-sub'), box = $('pk-chart'), wk = $('pk-wk');
    function load(cb) {
      if (PK) return cb();
      waiters.push(cb);
      if (loading) return;
      loading = true; sub.textContent = 'Loading prices…';
      steady('ohlc.json', { cache: 'no-cache' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (j) {
        PK = j; loading = false;
        $('pk-list').innerHTML = Object.keys(j.t).map(function (t) { return '<option value="' + esc(t) + '">' + esc((j.n && j.n[t]) || '') + '</option>'; }).join('');
        sub.textContent = Object.keys(j.t).length + ' tickers, daily bars through ' + fmtDate(j.dates[j.dates.length - 1], { month: 'short', day: 'numeric', year: 'numeric' }) + '.';
        var w = waiters; waiters = []; w.forEach(function (f) { f(); });
      }).catch(function () { loading = false; waiters = []; sub.textContent = 'The prices could not be loaded (docs/ohlc.json is written by the nightly scan).'; });
    }
    function rng() {
      var r = $('pk-rng');
      r.innerHTML = [[21, '1M'], [63, '3M'], [126, '6M'], [252, '1Y']].map(function (x) { return '<button type="button" data-n="' + x[0] + '" aria-pressed="' + (pkN === x[0]) + '">' + x[1] + '</button>'; }).join('');
      r.querySelectorAll('button').forEach(function (b) { b.onclick = function () { pkN = +b.dataset.n; try { localStorage.setItem('nibii-pkn', String(pkN)); } catch (e) {} rng(); if (pkT && PK) draw(); }; });
    }
    function go() {
      var t = inp.value.trim().toUpperCase();
      if (!t) return;
      load(function () {
        if (!PK.t[t]) { sub.textContent = t + ' isn’t in the list (S&P 500, Nasdaq-100, SPY, QQQ, RSP, GLD, TLT, IEF, UUP, DBC, BIL, DBMF).'; return; }
        pkT = t; try { localStorage.setItem('nibii-pkt', t); } catch (e) {}
        draw();
      });
    }
    function draw() {
      var rows = [];
      PK.t[pkT].forEach(function (b, i) { if (b) rows.push([PK.dates[i], b[0], b[1], b[2], b[3], b[4] == null ? null : b[4]]); });
      rows = rows.slice(-pkN);
      var n = rows.length;
      if (!n) { box.innerHTML = ''; return; }
      var chg = rows[n - 1][4] / rows[0][1] - 1;
      sub.innerHTML = '<b>' + esc(pkT) + '</b>' + (PK.n && PK.n[pkT] ? ' · ' + esc(PK.n[pkT]) : '') + ' · ' + n + ' sessions to ' + fmtDate(rows[n - 1][0], { month: 'short', day: 'numeric', year: 'numeric' }) +
        ' · <span class="' + (chg >= 0 ? 'pos' : 'neg') + '">' + (chg >= 0 ? '+' : '−') + Math.abs(chg * 100).toFixed(1) + '%</span> over the range';
      var hasV = rows.some(function (b) { return b[5]; }), VH = hasV ? 70 : 0;
      var W = Math.max(300, box.clientWidth), PH = Math.round(Math.min(360, Math.max(220, W * 0.42))), H = PH + VH + (hasV ? 8 : 0) + 24;
      var m = { l: 52, r: 10, t: 12, b: 8 }, step = (W - m.l - m.r) / n;
      var lo = Infinity, hi = -Infinity; rows.forEach(function (b) { lo = Math.min(lo, b[3]); hi = Math.max(hi, b[2]); });
      var pad = (hi - lo) * 0.06 || 1; lo -= pad; hi += pad;
      function X(i) { return m.l + (i + 0.5) * step; }
      function Y(v) { return m.t + (1 - (v - lo) / (hi - lo)) * (PH - m.t - m.b); }
      var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': pkT + ' daily candles' });
      var g = el('g', { class: 'grid axis' }); svg.appendChild(g);
      var span = hi - lo, raw = span / 4, mag = Math.pow(10, Math.floor(Math.log10(raw))), stp = [1, 2, 2.5, 5, 10].map(function (k) { return k * mag; }).find(function (v) { return v >= raw; });
      for (var v = Math.ceil(lo / stp) * stp; v <= hi; v += stp) {
        g.appendChild(el('line', { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }));
        g.appendChild(svgEl('text', { x: m.l - 6, y: Y(v) + 4, 'text-anchor': 'end' }, '$' + (v >= 100 ? Math.round(v) : v.toFixed(v >= 10 ? 0 : 2))));
      }
      if (wk.checked) {
        var wks = [], cw = null;
        rows.forEach(function (b, i) {
          var dd = new Date(b[0] + 'T12:00:00Z'), mon = new Date(dd.getTime() - ((dd.getUTCDay() + 6) % 7) * 864e5).toISOString().slice(0, 10);
          if (!cw || cw.k !== mon) { cw = { k: mon, a: i, z: i, o: b[1], h: b[2], l: b[3], c: b[4] }; wks.push(cw); }
          else { cw.z = i; cw.h = Math.max(cw.h, b[2]); cw.l = Math.min(cw.l, b[3]); cw.c = b[4]; }
        });
        wks.forEach(function (w) {
          var col = w.c >= w.o ? 'var(--wkup)' : 'var(--wkdn)', x0 = X(w.a) - step * 0.46, x1 = X(w.z) + step * 0.46, xm = (X(w.a) + X(w.z)) / 2;
          var y0 = Y(Math.max(w.o, w.c)), y1 = Y(Math.min(w.o, w.c));
          svg.appendChild(el('line', { class: 'wkwick', x1: xm, x2: xm, y1: Y(w.h), y2: y0, style: 'stroke:' + col }));
          svg.appendChild(el('line', { class: 'wkwick', x1: xm, x2: xm, y1: y1, y2: Y(w.l), style: 'stroke:' + col }));
          svg.appendChild(el('rect', { class: 'wkbox', x: x0, y: y0, width: x1 - x0, height: Math.max(1, y1 - y0), rx: 2, style: 'stroke:' + col + ';fill:' + col }));
        });
      }
      var bw = Math.max(1.4, step * 0.62);
      rows.forEach(function (b, i) {
        var col = b[4] >= b[1] ? 'var(--pos)' : 'var(--neg)', x = X(i);
        svg.appendChild(el('line', { class: 'wick', x1: x, x2: x, y1: Y(b[2]), y2: Y(b[3]), style: 'stroke:' + col }));
        var y0 = Y(Math.max(b[1], b[4])), y1 = Y(Math.min(b[1], b[4]));
        svg.appendChild(el('rect', { x: x - bw / 2, y: y0, width: bw, height: Math.max(1, y1 - y0), rx: Math.min(1.5, bw / 3), style: 'fill:' + col }));
      });
      if (hasV) {   // volume under the candles: bars coloured like the day, the 20-day average as a line
        var vt = PH + 8, vmax = 0; rows.forEach(function (b) { if (b[5] > vmax) vmax = b[5]; });
        var VY = function (v) { return vt + VH - v / vmax * (VH - 4); };
        var fv = function (v) { return v >= 1e9 ? (v / 1e9).toFixed(1) + 'B' : v >= 1e6 ? (v / 1e6).toFixed(1) + 'M' : v >= 1e3 ? Math.round(v / 1e3) + 'K' : String(v); };
        svg.appendChild(el('line', { x1: m.l, x2: W - m.r, y1: vt + VH, y2: vt + VH, style: 'stroke:var(--hairline)' }));
        svg.appendChild(svgEl('text', { x: m.l - 6, y: vt + 10, 'text-anchor': 'end', style: 'fill:var(--muted);font-size:10px' }, fv(vmax)));
        svg.appendChild(svgEl('text', { x: m.l - 6, y: vt + VH - 2, 'text-anchor': 'end', style: 'fill:var(--muted);font-size:10px' }, 'Vol'));
        rows.forEach(function (b, i) { if (!b[5]) return; svg.appendChild(el('rect', { x: X(i) - bw / 2, y: VY(b[5]), width: bw, height: Math.max(0.5, vt + VH - VY(b[5])), style: 'fill:' + (b[4] >= b[1] ? 'var(--pos)' : 'var(--neg)') + ';opacity:.55' })); });
        var allR = [], pd = '';
        PK.t[pkT].forEach(function (b) { if (b) allR.push(b[4]); });
        var off = allR.length - n;
        rows.forEach(function (b, i) { var w20 = allR.slice(Math.max(0, off + i - 19), off + i + 1).filter(function (x) { return x; }); if (w20.length >= 10) { var a = w20.reduce(function (x, y) { return x + y; }, 0) / w20.length; pd += (pd ? 'L' : 'M') + X(i).toFixed(1) + ' ' + VY(Math.min(a, vmax)).toFixed(1); } });
        if (pd) svg.appendChild(el('path', { d: pd, style: 'fill:none;stroke:var(--ink-2);stroke-width:1;opacity:.8' }));
      }
      var ax = el('g', { class: 'axis' }); svg.appendChild(ax);
      rows.forEach(function (b, i) {
        var lbl = n <= 30 ? (i % 5 === 0 ? fmtDate(b[0], { month: 'short', day: 'numeric' }) : null) : (i && b[0].slice(5, 7) !== rows[i - 1][0].slice(5, 7) ? fmtDate(b[0], { month: 'short' }) : null);
        if (lbl) ax.appendChild(svgEl('text', { x: X(i), y: H - 4, 'text-anchor': 'middle' }, lbl));
      });
      var cross = el('line', { class: 'cross', y1: m.t, y2: PH + VH + (hasV ? 8 : 0), visibility: 'hidden' }); svg.appendChild(cross);
      var tip = document.createElement('div'); tip.className = 'tip'; tip.hidden = true;
      box.innerHTML = ''; box.appendChild(svg); box.appendChild(tip);
      svg.addEventListener('pointermove', function (e) {
        var r = svg.getBoundingClientRect(), sx = (e.clientX - r.left) / r.width * W, i = Math.max(0, Math.min(n - 1, Math.floor((sx - m.l) / step))), b = rows[i];
        cross.setAttribute('x1', X(i)); cross.setAttribute('x2', X(i)); cross.setAttribute('visibility', 'visible');
        var p = function (x) { return '$' + (x >= 100 ? x.toFixed(2) : x.toFixed(x >= 10 ? 2 : 3)); };
        tip.innerHTML = '<b>' + fmtDate(b[0], { month: 'short', day: 'numeric', year: 'numeric' }) + '</b><br>O ' + p(b[1]) + ' · H ' + p(b[2]) + ' · L ' + p(b[3]) + ' · C ' + p(b[4]) + (b[5] ? '<br>Volume ' + b[5].toLocaleString() : '');
        tip.hidden = false; tip.style.left = Math.min(r.width - 170, Math.max(0, (X(i) / W) * r.width + 10)) + 'px'; tip.style.top = '8px';
      });
      svg.addEventListener('pointerleave', function () { cross.setAttribute('visibility', 'hidden'); tip.hidden = true; });
    }
    rng();
    wk.checked = WKC;
    wk.onchange = function () { if (pkT && PK) draw(); };
    $('pk-go').onclick = go;
    inp.addEventListener('change', go);
    inp.addEventListener('keydown', function (e) { if (e.key === 'Enter') go(); });
    inp.addEventListener('focus', function () { load(function () {}); }, { once: true });
    if (pkT) { inp.value = pkT; if ('IntersectionObserver' in window) { var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); go(); } }); io.observe(box); } }
    var pkr; window.addEventListener('resize', function () { clearTimeout(pkr); pkr = setTimeout(function () { if (pkT && PK) draw(); }, 200); });
  })();
  });
  var swr; __g("L1344 window.addEventListener(resize, function () { clearTimeout", function () { window.addEventListener('resize', function () { clearTimeout(swr); swr = setTimeout(function () { Object.keys(openT).forEach(function (pid) { if (openT[pid]) drawSwing(openT[pid], pid); }); }, 150); });
  });

  // plan + your own weekly calls ("Mine", the human model)
  __g("L1347 (function () { var P = D.plan, SL = D.sleeve, HU = D.human, ", function () { (function () {
    var P = D.plan, SL = D.sleeve, HU = D.human, A_ = null;
    if (!P || !SL) { $('plan-hint').textContent = ''; return; }
    var A = P.auto, md = { month: 'short', day: 'numeric' };
    // ---- calls: {friday: {m: auto|steps|cash|custom, s, v, c, note, at}} in localStorage
    // calls live in docs/my_calls.json in the repo (synced through GitHub's API with the viewer's
    // token) and are cached in localStorage; a removed call is kept as {m:'del'} so removals sync too
    var CK = 'nibii-calls-v1', TK = 'nibii-gh-token', calls = {}, act = {};
    var GH = { owner: 'danreed001-droid', repo: 'NIBII', path: 'docs/my_calls.json', branch: 'main' };
    var MODES = ['rotation', 'gold', 'bonds', 'mf', 'auto', 'boost', 'boost100', 'cushion', 'steps', 'cash', 'custom', 'del'];
    var WHOLE = { rotation: 5, gold: 6, bonds: 7, mf: 8 };   // whole-account calls: the default plan, 100% GLD, 100% TLT, 100% DBMF (their slot in a mix)
    function clean(c) {
      if (!c || MODES.indexOf(c.m) < 0) return null;
      var cc = { m: c.m, note: String(c.note || '').slice(0, 300), at: String(c.at || '') };
      if (c.m === 'custom') { cc.s = Math.max(0, Math.min(100, Math.round(+c.s || 0))); cc.v = Math.max(0, Math.min(100 - cc.s, Math.round(+c.v || 0))); cc.c = 100 - cc.s - cc.v; }
      var TKR = /^[A-Z][A-Z0-9.\-]{0,9}$/;
      var sw = (Array.isArray(c.swaps) ? c.swaps : []).filter(function (x) { return Array.isArray(x) && TKR.test(x[0]) && TKR.test(x[1]); }).slice(0, 5).map(function (x) { return [x[0], x[1]]; });
      var dr = (Array.isArray(c.drops) ? c.drops : []).filter(function (x) { return TKR.test(x); }).slice(0, 5);
      if (sw.length && !(c.m in WHOLE)) cc.swaps = sw;
      if (dr.length && !(c.m in WHOLE)) cc.drops = dr;
      return cc;
    }
    // swap / drop helpers: candidates are ranks 6-10 that the model doesn't hold
    var MODEL = D.holdings.map(function (h) { return h.t; }), TBL = {};
    D.table.forEach(function (r) { TBL[r.t] = r; });
    D.holdings.forEach(function (h) { if (!TBL[h.t]) TBL[h.t] = h; });
    var BOOSTL = (A_ = D.plan && D.plan.auto && D.plan.auto.boost) ? A_.holdings : MODEL;
    var BOOSTXL = (A_ = D.plan && D.plan.auto && (D.plan.auto.boostx || D.plan.auto.boost)) ? A_.holdings : MODEL;
    if (A_) A_.rows.forEach(function (r) { if (!TBL[r.t]) TBL[r.t] = r; });
    function modelFor(m) { return m === 'boost' ? BOOSTL : m === 'boost100' || m === 'cushion' ? BOOSTXL : MODEL; }
    function candsFor(m) { var ml = modelFor(m); return D.table.filter(function (r) { return r.rank && r.rank <= 10 && ml.indexOf(r.t) < 0; }); }
    var CANDS = candsFor('auto');
    function slotsFor(model, c) {   // mirrors mtl/human.slots_for for this week's ranks
      var drops = (c && c.drops) || [], swaps = {}, used = {};
      ((c && c.swaps) || []).forEach(function (x) { swaps[x[0]] = x[1]; });
      model.forEach(function (t) { used[t] = 1; });
      return model.map(function (t) {
        if (drops.indexOf(t) >= 0) return null;
        var r = swaps[t];
        if (r && TBL[r] && TBL[r].rank && TBL[r].rank <= 10 && !used[r]) { used[r] = 1; return r; }
        return t;
      });
    }
    function relive() { act = {}; Object.keys(calls).forEach(function (k) { if (calls[k].m !== 'del') act[k] = calls[k]; }); }
    function merge(src) {   // newest 'at' wins per week; returns how many changed
      var n = 0;
      Object.keys(src || {}).forEach(function (k) {
        var c = clean(src[k]);
        if (!/^\d{4}-\d{2}-\d{2}$/.test(k) || !c) return;
        if (!calls[k] || (c.at || '') > (calls[k].at || '')) { calls[k] = c; n++; }
      });
      relive(); return n;
    }
    try { merge(JSON.parse(localStorage.getItem(CK) || '{}')); } catch (e) {}
    function saveCalls() { relive(); try { localStorage.setItem(CK, JSON.stringify(calls)); return true; } catch (e) { return false; } }
    var token = ''; try { token = localStorage.getItem(TK) || ''; } catch (e) {}
    function b64e(t) { return btoa(unescape(encodeURIComponent(t))); }
    function b64d(t) { return decodeURIComponent(escape(atob(String(t).replace(/\s/g, '')))); }
    var API = 'https://api.github.com/repos/' + GH.owner + '/' + GH.repo + '/contents/' + GH.path;
    function ghGet() {
      return fetch(API + '?ref=' + GH.branch + '&t=' + Date.now(), { headers: { Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json' }, cache: 'no-store' })
        .then(function (r) {
          if (r.status === 404) return { sha: null, calls: {} };
          if (!r.ok) throw new Error(r.status === 401 || r.status === 403 ? 'token' : 'http ' + r.status);
          return r.json().then(function (j) { var d = {}; try { d = JSON.parse(b64d(j.content)); } catch (x) {} return { sha: j.sha, doc: d || {}, calls: (d && d.calls) || {}, warn: (d && d.warn) || null }; });
        });
    }
    var syncNote = '', remote = null;   // remote: the repo copy, once loaded
    function same(a, b) {
      var f = function (c) { return c ? JSON.stringify([c.m, c.s, c.v, c.swaps || [], c.drops || [], c.note || '']) : ''; };
      return f(a) === f(b);
    }
    function pendingCalls() {   // saved here but not (yet) in the repo copy
      var out = {};
      Object.keys(calls).forEach(function (k) {
        var r = remote && remote[k];
        if (calls[k].m === 'del' ? r && r.m !== 'del' : !same(calls[k], r)) out[k] = calls[k];
      });
      return out;
    }
    function submitBar() {
      if (!$('submitbar')) return;
      var pc = pendingCalls(), n = Object.keys(pc).length;
      $('submitbar').hidden = !n;
      if (!n) return;
      $('submit-msg').innerHTML = '<b>' + n + '</b> call' + (n > 1 ? 's' : '') + ' saved in this browser, not in the repo yet.';
      var body = 'Calls submitted from the Top 5 dashboard. Leave the block below as-is — the Calls intake workflow reads it, records the calls in docs/my_calls.json and closes this issue.\n\n```json\n' +
        JSON.stringify({ calls: pc }) + '\n```\n';
      $('call-submit').href = 'https://github.com/' + GH.owner + '/' + GH.repo + '/issues/new?title=' + encodeURIComponent('calls ' + Object.keys(pc).sort().pop()) + '&body=' + encodeURIComponent(body);
    }
    function syncUI(msg) {
      if (msg != null) syncNote = msg;
      $('sync-status').textContent = (token ? 'Saving straight to the repo from this device' : 'Calls recorded in the repo are shown on every device') + (syncNote ? ' · ' + syncNote : '');
      $('sync-toggle').textContent = token ? 'Sync settings' : 'Optional: save directly with a GitHub token';
    }
    function pull() {   // read the repo copy: through the API with a token (fresh), else the Pages copy
      var get = token ? ghGet().then(function (g) { return g.calls; })
        : fetch('my_calls.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : {}; }).then(function (j) { return (j && j.calls) || {}; });
      return get.then(function (rc) {
        remote = {}; Object.keys(rc || {}).forEach(function (k) { var c = clean(rc[k]); if (c) remote[k] = c; });
        var n = merge(rc); saveCalls(); submitBar(); return n;
      });
    }
    function push(what, tries) {
      if (!token) { submitBar(); return Promise.resolve(false); }
      syncUI('saving to repo…');
      return ghGet().then(function (g) {
        merge(g.calls); saveCalls();
        var body = { message: 'My calls: ' + what, branch: GH.branch,
                     content: b64e(JSON.stringify(Object.assign({}, g.doc || {}, { app: 'nibii-calls', v: 1, calls: calls }), null, 1) + '\n') };   // keeps everything else in the file (warning calls, your moves, plans and record start)
        if (g.sha) body.sha = g.sha;
        return fetch(API, { method: 'PUT', headers: { Authorization: 'Bearer ' + token, Accept: 'application/vnd.github+json', 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
      }).then(function (r) {
        if ((r.status === 409 || r.status === 422) && (tries || 0) < 2) return push(what, (tries || 0) + 1);
        if (!r.ok) throw new Error(r.status === 401 || r.status === 403 || r.status === 404 ? 'token' : 'http ' + r.status);
        syncUI('saved to repo ' + new Date().toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })); return true;
      }).catch(function (e) {
        syncUI(e.message === 'token' ? 'saved in this browser: this token can’t write to the repo, so send it with Submit' : 'could not reach GitHub, saved in this browser'); submitBar(); return false;
      });
    }
    var WK = {}; (HU ? HU.weeks : []).forEach(function (w) { WK[w[0]] = w; });
    function callFor(fri) { var ks = Object.keys(act).filter(function (k) { return k <= fri; }).sort(); return ks.length ? act[ks[ks.length - 1]] : null; }
    function sigOf(cs) {   // mirrors mtl/human.signature
      return Object.keys(cs).sort().map(function (k) {
        var c = cs[k];
        return [k, c.m, c.s == null ? null : c.s, c.v == null ? null : c.v,
                (c.swaps || []).map(function (x) { return [x[0], x[1]]; }).sort(), (c.drops || []).slice().sort()];
      });
    }
    function share(txt) { return +String(txt).split('/')[0] / 100; }
    function mixOf(c, fri) {   // -> [stocks, sleeve, cash, boost list, boost 100% list, default plan, GLD, TLT, DBMF] or null
      if (!c) return null;
      var w = WK[fri];
      if (c.m in WHOLE) { var mw = [0, 0, 0, 0, 0, 0, 0, 0, 0]; mw[WHOLE[c.m]] = 1; return mw; }
      if (c.m === 'auto') { var s1 = w ? w[2] : A ? share(A.split) : 1; return [s1, 1 - s1, 0]; }
      if (c.m === 'boost100') return [0, 0, 0, 0, 1];
      if (c.m === 'cushion') { var s5 = w && w[5] != null ? w[5] : A && A.cushion ? share(A.cushion.split) : 1; return [0, 1 - s5, 0, 0, s5]; }
      if (c.m === 'boost') { var s3 = w && w[4] != null ? w[4] : A && A.boost ? share(A.boost.split) : 1; return [0, 1 - s3, 0, s3]; }
      if (c.m === 'steps') { var s2 = w ? w[3] : A && A.steps ? share(A.steps.split) : 1; return [s2, 1 - s2, 0]; }
      if (c.m === 'cash') return [0, 0, 1];
      return [c.s / 100, c.v / 100, c.c / 100];
    }
    function callLabel(c) {
      if (!c) return '—';
      var b = c.m === 'rotation' ? 'Follow the default plan' : c.m === 'gold' ? 'Gold (GLD)' : c.m === 'bonds' ? 'Bonds (TLT)' : c.m === 'mf' ? 'Managed futures (DBMF)' : c.m === 'auto' ? 'Follow Auto' : c.m === 'boost' ? 'Follow Boost' : c.m === 'boost100' ? 'Follow Boost 100%' : c.m === 'cushion' ? 'Follow Boost + cushion' : c.m === 'steps' ? 'Follow Steps' : c.m === 'cash' ? 'No trade (cash)' : 'Custom';
      var x = [];
      (c.swaps || []).forEach(function (s2) { x.push(s2[0] + '→' + s2[1]); });
      (c.drops || []).forEach(function (d2) { x.push('drop ' + d2); });
      return b + (c.m !== 'cash' && !(c.m in WHOLE) && x.length ? ' · ' + x.join(', ') : '');
    }
    function mixTxt(m) { if (m[5]) return 'default plan'; if (m[6]) return '100% gold'; if (m[7]) return '100% bonds'; if (m[8]) return '100% managed futures'; return Math.round((m[0] + (m[3] || 0) + (m[4] || 0)) * 100) + '/' + Math.round(m[1] * 100) + (m[2] ? '/' + Math.round(m[2] * 100) : ''); }
    var inForce = A ? A.decided : D.asOf;   // the signal Friday whose trades are (or will be) held now

    var mix = P['default'], acct = 10000;
    try { mix = localStorage.getItem('nibii-plan-mix5') || mix; acct = +(localStorage.getItem('nibii-plan-acct') || acct) || 10000; } catch (e) {}
    if (P.splits.indexOf(mix) < 0) mix = P['default'];
    $('mix-seg').innerHTML = P.splits.map(function (m) { return '<button type="button" data-v="' + m + '">' + (m === 'rotation' ? 'Boost + rotation' : m === 'auto' ? 'Auto' : m === 'boost' ? 'Boost' : m === 'boost100' ? 'Boost 100%' : m === 'cushion' ? 'Boost + cushion' : m === 'guard' ? 'Guard' : m === 'steps' ? 'Steps' : m === 'mine' ? 'Mine' : m) + '</button>'; }).join('');
    function usd(v) { return '$' + (v < 100 ? v.toFixed(2) : Math.round(v).toLocaleString()); }
    var name = {}; SL.assets.forEach(function (a) { name[a.t] = a; });
    function draw() {
      document.querySelectorAll('#mix-seg button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === mix)); });
      // your call in force ('Mine'): following the default plan shows the plan itself; gold / bonds show that fund
      var mine = mix === 'mine' ? callFor(inForce) : null, MX = mine && mine.m === 'rotation' ? 'rotation' : mix;
      var HV = mine && (mine.m === 'gold' || mine.m === 'bonds' || mine.m === 'mf') ? { gold: 'GLD', bonds: 'TLT', mf: 'DBMF' }[mine.m] : null;
      var m, RT = A && A.rotation, RA = MX === 'rotation' && RT && RT.mode !== 'boost' ? RT.mode : null;
      var WH = MX === 'rotation' && !RA && RT && RT.whip && RT.whip.half ? RT.whip.half : null;   // whipsaw switch asset
      var WP = RT && RT.whip && RT.whip.part != null ? RT.whip.part : 0.5;                          // its share of the account
      if (HV) m = [0, 0, 0];
      else if (MX === 'mine') { m = mixOf(mine, inForce) || [A ? share(A.split) : 1, A ? 1 - share(A.split) : 0, 0]; }
      else if (MX === 'auto' && A) m = [share(A.split), 1 - share(A.split), 0];
      else if (MX === 'guard' && A && A.guard) m = [A.guard.weights[0], A.guard.weights[1], 0, A.guard.weights[2]];
      else if (MX === 'boost' && A && A.boost) m = [share(A.boost.split), 1 - share(A.boost.split), 0];
      else if (MX === 'boost100') m = [1, 0, 0];
      else if (MX === 'rotation') m = RA ? [0, 0, 0] : WH ? [1 - WP, 0, 0] : [1, 0, 0];
      else if (MX === 'cushion' && A && A.cushion) m = [share(A.cushion.split), 1 - share(A.cushion.split), 0];
      else if (MX === 'steps' && A) m = [share(A.steps.split), 1 - share(A.steps.split), 0];
      else m = [share(MX), 1 - share(MX), 0];
      var mineBoost = MX === 'mine' && mine && (mine.m === 'boost' || mine.m === 'boost100' || mine.m === 'cushion');
      if (mineBoost) m = [(m[3] || 0) + (m[4] || 0), m[1], m[2]];
      var spyAmt = acct * (m[3] || 0);
      var stocks = acct * m[0], sleeve = acct * m[1], cash = acct * m[2], per = stocks / D.rule.topN;
      $('plan-hint').textContent = HV ? 'your call: 100% ' + HV + ' (' + (HV === 'GLD' ? 'gold' : HV === 'TLT' ? 'long Treasuries' : 'managed futures') + ') · held until you change your call' : MX === 'rotation' ? (RA ? 'boost + rotation: out of stocks, 100% ' + RA + ' · decided at any close, traded at the next close' : WH ? (WP >= 1 ? 'boost + rotation: whipsaw switch on, 100% ' + WH : 'boost + rotation: whipsaw switch on, ' + Math.round((1 - WP) * 100) + '% the Boost list, ' + Math.round(WP * 100) + '% ' + WH) + ' · decided at any close, traded at the next close' : 'boost + rotation: the Boost 100% list, 100% stocks · decided at any close, traded at the next close') : (MX === 'auto' ? 'auto mix this week: ' : MX === 'boost' ? 'auto + news boost this week: ' : MX === 'boost100' ? 'news boost, always fully in stocks: ' : MX === 'cushion' ? 'boost + cushion this week: ' : MX === 'guard' ? 'auto + guard this week: ' : MX === 'steps' ? 'steps mix this week: ' : MX === 'mine' ? 'your call: ' : '') +
        Math.round(m[0] * 100) + '% top 5 · ' + Math.round(m[1] * 100) + '% sleeve' + (m[3] ? ' · ' + Math.round(m[3] * 100) + '% SPY' : '') + (m[2] ? ' · ' + Math.round(m[2] * 100) + '% cash' : '') + ' · no leverage · trade & reset Mondays';
      var hs = D.holdings.slice().sort(function (a, b) { return (a.rank || 99) - (b.rank || 99); });
      var sp = name[SL.held] || {};
      function sh(v, px) { if (!px) return ''; var n = v / px; return '≈' + n.toFixed(n < 10 ? 2 : 0) + ' sh'; }
      var useX = MX === 'boost100' || MX === 'cushion' || MX === 'rotation' || (mineBoost && (mine.m === 'boost100' || mine.m === 'cushion'));
      var BS = (MX === 'boost' || MX === 'boost100' || MX === 'cushion' || MX === 'rotation' || mineBoost) && A && A.boost ? (useX && A.boostx ? A.boostx : A.boost) : null;
      if (BS) {   // the boosted list: model holdings it keeps first, boosted names in the slots they took
        BS.rows.forEach(function (r) { if (!TBL[r.t]) TBL[r.t] = r; });
        var keepB = hs.filter(function (h) { return BS.holdings.indexOf(h.t) >= 0; }), inB = BS.holdings.filter(function (t) { return !hs.some(function (h) { return h.t === t; }); });
        hs = keepB.concat(hs.filter(function (h) { return BS.holdings.indexOf(h.t) < 0; }));
      }
      var shown = BS ? hs.map(function (h, i) { return i < keepB.length ? h.t : inB[i - keepB.length] || h.t; })
        : MX === 'mine' && mine ? slotsFor(hs.map(function (h) { return h.t; }), mine) : hs.map(function (h) { return h.t; });
      if (mineBoost) { var sb = slotsFor(shown, mine); hs = shown.map(function (t) { return TBL[t] || { t: t }; }); shown = sb; }
      var gapOf = {}; if (BS) BS.gaps.forEach(function (g) { gapOf[g.t] = g.d; });
      var VW = {}; if (useX && A && A.boostx && A.boostx.vw) A.boostx.vw.stocks.forEach(function (s) { VW[s.t] = s; });   // rule 12: the buying-volume weights
      function amt(t) { return VW[t] && VW[t].w ? stocks * VW[t].w : per; }
      var rows = stocks > 0 ? shown.map(function (t, i) {
        if (!t) return '<tr><td><span class="sw" style="--c:var(--muted)"></span><b>Cash</b> <span class="muted">dropped ' + esc(hs[i].t) + '</span></td><td class="r">' + usd(per) + '</td><td></td></tr>';
        var h = TBL[t] || {}, swapped = t !== hs[i].t;
        return '<tr><td><span class="sw" style="--c:var(--s-strat)"></span><b>' + esc(t) + '</b>' + (VW[t] && VW[t].buying ? ' <span class="tag buy" title="buying volume in the top third: twice the money (rule 12)">2× vol</span>' : '') + (VW[t] && VW[t].earn && VW[t].earn.hit ? ' <span class="tag buy" title="jumped 3%+ on its last earnings report within 3 months: twice the money (rule 13)">2× earnings</span>' : '') + ' <span class="muted nm2">' + (swapped ? (BS && !mineBoost ? (gapOf[t] ? 'news boost (gap ' + fmtDate(gapOf[t], md) + ') instead of ' : 'boost list holds it instead of ') : 'swapped in for ') + esc(hs[i].t) : esc(h.n || '')) + '</span></td>' +
          '<td class="r">' + usd(amt(t)) + (VW[t] && VW[t].w ? ' <span class="muted">(' + Math.round(VW[t].w * (stocks / acct) * 1000) / 10 + '%)</span>' : '') + '</td><td class="r muted">' + sh(amt(t), h.close) + '</td></tr>';
      }).join('') : '<tr class="borrow"><td>Top 5 stocks — not held this week</td><td class="r">$0</td><td></td></tr>';
      rows += sleeve > 0 ? '<tr><td><span class="sw" style="--c:var(--s-plan)"></span><b>' + esc(SL.held) + '</b> <span class="muted">sleeve<span class="nm2"> · ' + esc(sp.n || '') + '</span></span></td>' +
        '<td class="r">' + usd(sleeve) + '</td><td class="r muted">' + sh(sleeve, sp.close) + '</td></tr>'
        : '<tr class="borrow"><td>Sleeve (' + esc(SL.held) + ') — not held this week</td><td class="r">$0</td><td></td></tr>';
      if (spyAmt > 0) rows += '<tr><td><span class="sw" style="--c:var(--s-spy)"></span><b>SPY</b> <span class="muted nm2">bear guard</span></td><td class="r">' + usd(spyAmt) + '</td><td class="r muted">' + sh(spyAmt, A.guard.spyClose) + '</td></tr>';
      if (cash > 0) rows += '<tr><td><span class="sw" style="--c:var(--muted)"></span><b>Cash</b> <span class="muted nm2">T-bills or money market</span></td><td class="r">' + usd(cash) + '</td><td></td></tr>';
      if (WH) rows += '<tr><td><span class="sw" style="--c:var(--s-rot)"></span><b>' + esc(WH) + '</b> <span class="muted nm2">' + esc(ROTN[WH] || WH) + ' · whipsaw switch</span></td><td class="r">' + usd(acct * WP) + '</td><td class="r muted">' + sh(acct * WP, WH === 'SPY' ? (A.guard && A.guard.spyClose) : RT.px[WH]) + '</td></tr>';
      if (RA) rows = '<tr><td><span class="sw" style="--c:var(--s-rot)"></span><b>' + esc(RA) + '</b> <span class="muted nm2">' + esc(ROTN[RA] || '') + ' · Boost + rotation is out of stocks</span></td><td class="r">' + usd(acct) + '</td><td class="r muted">' + sh(acct, RT.px[RA]) + '</td></tr>';
      if (HV) rows = '<tr><td><span class="sw" style="--c:var(--s-rot)"></span><b>' + HV + '</b> <span class="muted nm2">' + esc(ROTN[HV] || '') + ' · your call</span></td><td class="r">' + usd(acct) + '</td><td class="r muted">' + sh(acct, RT && RT.px ? RT.px[HV] : null) + '</td></tr>';
      rows += '<tr class="sum"><td>Total</td><td class="r">' + usd(acct) + '</td><td></td></tr>';
      $('alloc').innerHTML = '<tbody>' + rows + '</tbody>';
      var bk = { rotation: 'rotation', boost100: 'boost100' }[MX], bs = bk ? bt(bk) : null, t5b = bt('strategy');
      $('plan-stats').innerHTML = (bs ? '<span>Backtest since ' + TSINCE + ' (stocks in the S&amp;P 500 at the time): <b class="pos">' + pct(bs.annual, 1) + '</b> a year, worst drop <b class="neg">' + pct(bs.maxDD, 0) + '</b></span>'
          : MX === 'mine' ? '<span>Your record is scored below, from your first call.</span>'
          : '<span>No point-in-time backtest of this mix, so no track record is shown for it (a replay with today’s index members would flatter it).</span>') +
        (t5b ? '<span class="muted">Top 5 basic rule, same backtest: ' + pct(t5b.annual, 1) + ' a year, worst drop ' + pct(t5b.maxDD, 0) + '</span>' : '');
      if (MX === 'mine') {
        $('auto-note').innerHTML = mine ? '<b>Mine:</b> your call in force — ' + callLabel(mine) + ' → <b>' + mixTxt(m) + '</b>' + (mine.note ? ' · “' + esc(mine.note) + '”' : '') + '. Change it under Your calls.'
          : '<b>Mine:</b> no call yet, so this shows Auto. Make one under Your calls.';
      } else if (A && MX === 'rotation' && RT) {
        $('auto-note').innerHTML = (mix === 'mine' ? '<b>Mine:</b> your call in force — Follow the default plan' + (mine.note ? ' · “' + esc(mine.note) + '”' : '') + '. Change it under Your calls.<br>' : '') + rotNote(RT, P) + warnNote(RT) + bxNote(A) + familiesNote(RT, A);
      } else if (A && MX === 'cushion' && A.cushion) {
        var CU = A.cushion;
        var crOk = CU.credit == null || CU.credit < 0, crTxt = function (v) { return v == null ? 'no data' : pct(v); };
        $('auto-note').innerHTML = '<b>Boost + cushion:</b> the Boost stock list, fully in stocks unless two things agree at the Friday close: SPY is below its ' + CU.ma + '-day average <i>and</i> junk bonds (HYG) have lagged quality bonds (LQD) over the last ' + CU.creditLook + ' sessions. Then ' + Math.round((1 - CU.share) * 100) + '% sits in the sleeve (' + esc(SL.held) + ') and ' + Math.round(CU.share * 100) + '% in the stocks. ' +
          (D.signalDay ? 'This Friday: SPY ' : 'Last Friday: SPY ') + pct(CU.spyGap) + ' vs its ' + CU.ma + '-day average, junk vs quality bonds ' + crTxt(CU.credit) + ' → <b>' + CU.split + '</b>' + (D.signalDay && CU.split !== CU.prevSplit ? ' (was ' + CU.prevSplit + ' — trade it Monday)' : '') + '.' +
          (CU.spyGap != null && CU.spyGap < 0 && !crOk ? ' SPY is below its average but credit is calm, so the cushion stays off (a likely false alarm).' : '') +
          (!D.signalDay && CU.previewSplit !== CU.split ? ' If Friday were today it would be ' + CU.previewSplit + ' (SPY ' + pct(CU.previewSpyGap) + ' vs its average, junk vs quality ' + crTxt(CU.previewCredit) + ').' : '') +
          ' The cushion was on in ' + CU.weeksLow + ' of ' + CU.weeks + ' weeks since ' + SINCE + (CU.weeksSpyLow != null ? ' (SPY alone was below its average in ' + CU.weeksSpyLow + ')' : '') + '. ' +
          'In the 2000–2026 audit (stocks in the S&amp;P 500 at the time, 0.15% slippage, 37%/20% tax) $100,000 grew to about $4.49M after tax (worst drop −59% before tax), vs $5.17M and −63% for Boost 100% (both with the surge exit; $3.80M and $4.36M before it) and $3.62M for the old SPY-only cushion (corrected data); from 2020 it made 54.2% a year vs 53.3% for Boost 100%, worst drop −34% vs −39%. There is no HYG data before 2007, so before then it is the SPY-only rule.' +
          cushionLog(CU) + bxNote(A);
      } else if (A && MX === 'boost100' && A.boost) {
        $('auto-note').innerHTML = '<b>Boost 100%:</b> the Boost stock list (top 5 + news gaps) with the blow-off and surge exits, always fully in the stocks: no Auto steps into the sleeve when holdings turn down. ' +
          (bt('boost100') ? 'Backtest since ' + TSINCE + ' (stocks in the S&amp;P 500 at the time): ' + pct(bt('boost100').annual, 1) + ' a year, worst drop ' + pct(bt('boost100').maxDD, 0) + '. ' : '') +
          'In the 2000–2026 audit (stocks in the S&amp;P 500 at the time, 0.15% slippage, 37%/20% tax) $100,000 grew to about $5.17M after tax with the blow-off and surge exits ($4.36M before the surge exit, $3.87M with neither; corrected data); ' +
          'the cost is deeper drops: about −66% at the worst after tax. Only follow it if you would hold through a drop like that.' + bxNote(A);
      } else if (A && MX === 'boost' && A.boost) {
        var B = A.boost, gl = B.gaps.length ? B.gaps.map(function (g) { return '<b>' + esc(g.t) + '</b> ' + fmtDate(g.d, md) + (g.held ? ' (held)' : ''); }).join(', ') : 'none';
        $('auto-note').innerHTML = '<b>Auto + News boost:</b> the same top 5, but any stock that gapped up ' + Math.round(B.gap * 100) + '%+ on news (opened and closed ' + Math.round(B.gap * 100) +
          '%+ up, near the day’s high — usually earnings) in the last 4 weeks replaces the weakest holding, even if it isn’t in the top 5 yet; then the Auto mix on top. ' +
          'News gaps in the last 4 weeks: ' + gl + '. ' +
          (B.boosted.length ? 'This week it holds <b>' + B.boosted.map(esc).join(', ') + '</b> instead of ' + B.replaced.map(esc).join(', ') + '. ' : 'This week it holds the same stocks as the plain top 5. ') +
          (D.signalDay ? 'Auto mix ' + B.split + (B.split !== B.prevSplit ? ' (was ' + B.prevSplit + ')' : '') + '. ' : '') +
          'Tested 2000–2026 about +32% a year vs +25%, worst drop −62% vs −73%, and it caught the 2009 rebound (+35% vs −27%). ' +
          'Its list differed from the plain top 5 in ' + B.weeksDiff + ' of ' + A.weeks + ' weeks. Expect fewer real gains than the test: it only knows today’s index members.';
      } else if (A && MX === 'guard' && A.guard) {
        var G = A.guard;
        $('auto-note').innerHTML = '<b>Auto + Guard:</b> the Auto mix, plus a bear-market guard: while SPY closes below its level a year earlier, ' + Math.round(G.share * 100) +
          '% of the stock part sits in SPY instead of the top 5. ' + (D.signalDay ? 'This Friday: ' : 'Last Friday: ') + 'SPY ' + (G.spyNow != null ? G.spyNow.toFixed(2) : '–') + ' vs ' +
          (G.spyYearAgo != null ? G.spyYearAgo.toFixed(2) : '–') + ' a year ago → guard <b>' + (G.bear ? 'ON' : 'off') + '</b>' +
          (D.signalDay && G.bear !== G.prevBear ? ' (changed — trade it Monday)' : '') + '.' + (!D.signalDay && G.previewBear != null && G.previewBear !== G.bear ? ' If Friday were today the guard would turn ' + (G.previewBear ? 'ON' : 'off') + '.' : '') +
          ' It costs a little in good years and pays off in long bear markets: tested 2000–2026, about the same +25% a year with a worst drop near −63% instead of −73%, and 2009 about −5% instead of −27%. On ' + G.weeksBear + ' weeks since ' + SINCE + '.';
      } else if (A && MX === 'steps' && A.steps) {
        var dn2 = A.down.length, lst2 = dn2 ? ' (' + A.down.map(esc).join(', ') + ')' : '', S2 = A.steps;
        $('auto-note').innerHTML = '<b>Steps:</b> 100% top 5 when no holding is in a daily lower-low downtrend at Friday’s close; 1 down → 80/20, 2 down → 60/40, 3 or more → 40/60 (Auto and Boost use these same tiers). ' +
          (D.signalDay ? 'This Friday: ' : 'Last Friday: ') + dn2 + ' of ' + A.checked.length + ' in a downtrend' + lst2 + ' → <b>' + S2.split + '</b>' +
          (D.signalDay && S2.split !== S2.prevSplit ? ' (was ' + S2.prevSplit + ' — change it Monday)' : '') + '.' +
          (!D.signalDay && S2.preview ? ' If Friday were today: ' + A.previewDown.length + ' in a downtrend → ' + S2.preview + '.' : '') +
          ' Since ' + SINCE + ' it was below 100% in ' + S2.weeksLow + ' of ' + A.weeks + ' weeks.';
      } else if (A && MX !== 'auto') {
        $('auto-note').innerHTML = 'Fixed mix: reset to ' + MX + ' every Monday whatever the charts say. Auto and Steps adjust it to how many holdings are in a downtrend.';
      } else if (A) {
        var dn = A.down.length, lst = dn ? ' (' + A.down.map(esc).join(', ') + ')' : '';
        $('auto-note').innerHTML = '<b>Auto:</b> 100% top 5; for each holding in a daily lower-low downtrend at Friday’s close, 20% moves to the sleeve for the week (1 → 80/20, 2 → 60/40, 3+ → 40/60). ' +
          (D.signalDay ? 'This Friday: ' : 'Last Friday: ') + dn + ' of ' + A.checked.length + ' in a downtrend' + lst + ' → <b>' + A.split + '</b>' +
          (D.signalDay && A.split !== A.prevSplit ? ' (was ' + A.prevSplit + ' — change it Monday)' : '') + '.' +
          (!D.signalDay && A.preview ? ' If Friday were today: ' + A.previewDown.length + ' in a downtrend → ' + A.preview + '.' : '') +
          ' Since ' + SINCE + ' it was below 100% in ' + A.weeksLow + ' of ' + A.weeks + ' weeks.';
      }
    }
    $('mix-seg').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; mix = b.getAttribute('data-v'); try { localStorage.setItem('nibii-plan-mix5', mix); } catch (x) {} draw(); };
    var inp = $('acct');
    inp.value = Math.round(acct).toLocaleString();
    inp.oninput = function () { var v = +inp.value.replace(/[^0-9.]/g, ''); if (v > 0) { acct = v; try { localStorage.setItem('nibii-plan-acct', String(v)); } catch (x) {} draw(); } };
    inp.onblur = function () { inp.value = Math.round(acct).toLocaleString(); };
    draw();

    // ---- your call for the coming trade (keyed by its signal Friday)
    var FRI = D.signalDate, wkNow = WK[FRI], pick = null;
    $('call-title').textContent = 'Your call for the week of ' + fmtDate(D.tradeDate, { weekday: 'short', month: 'short', day: 'numeric' });
    $('call-sub').textContent = (D.signalDay ? 'Uses today’s' : 'Will use ' + fmtDate(FRI, { weekday: 'short', month: 'short', day: 'numeric' }) + '’s') + ' signal · trade ' + fmtDate(D.tradeDate, { weekday: 'short', month: 'short', day: 'numeric' }) + ', 3:30–4:00 pm ET · held until the next Monday trade';
    function autoNow(kind) {
      var col = kind === 'auto' ? 2 : kind === 'boost' ? 4 : kind === 'cushion' ? 5 : 3;
      if (wkNow && wkNow[col] != null) return mixTxt([wkNow[col], 1 - wkNow[col], 0]) + ' this week';
      var pv = A && (kind === 'auto' ? A.preview : kind === 'boost' ? A.boost && A.boost.split : kind === 'cushion' ? A.cushion && A.cushion.previewSplit : A.steps && A.steps.preview);
      return 'set Friday' + (pv ? ' (now ' + pv + ')' : '');
    }
    function planNow() {   // what the default plan holds now (it trades at any close, not just Mondays)
      var R = A && A.rotation;
      if (!R) return 'whatever the default plan holds, trading when it trades';
      var h = R.mode !== 'boost' ? '100% ' + R.mode : R.whip && R.whip.half ? (R.whip.part >= 1 ? '100% ' : Math.round(R.whip.part * 100) + '% ') + R.whip.half : 'the Boost list, 100% stocks';
      return 'now ' + h + ' · trades when the plan does (watch the alerts)';
    }
    var OPTS = [['rotation', 'Follow the default plan', planNow()], ['gold', 'Gold (GLD)', '100% gold this week, whatever the plan holds'], ['bonds', 'Bonds (TLT)', '100% long Treasuries this week, whatever the plan holds'], ['mf', 'Managed futures (DBMF)', '100% DBMF this week (a fund that follows trends in stock, bond, currency and commodity futures), whatever the plan holds'],
                ['boost100', 'Follow Boost 100%', 'Boost list + blow-off exit in weak markets + surge exit, always 100% stocks'], ['cushion', 'Follow Boost + cushion', autoNow('cushion')], ['boost', 'Follow Boost', autoNow('boost')], ['auto', 'Follow Auto', autoNow('auto')], ['steps', 'Follow Steps', autoNow('steps')],
                ['cash', 'No trade', 'sit in cash this week'], ['custom', 'Custom', 'your own stocks / sleeve / cash']];
    $('choices').innerHTML = OPTS.map(function (o) { return '<button type="button" class="choice" role="radio" aria-checked="false" data-m="' + o[0] + '"><b>' + o[1] + '</b><span>' + o[2] + '</span></button>'; }).join('');
    function cuSync() {
      var sv = Math.max(0, Math.min(100, Math.round(+$('cu-s').value || 0))), vv = Math.max(0, Math.min(100 - sv, Math.round(+$('cu-v').value || 0)));
      $('cu-c').textContent = 100 - sv - vv; return [sv, vv, 100 - sv - vv];
    }
    $('cu-s').oninput = cuSync; $('cu-v').oninput = cuSync;
    function choose(mm) {
      pick = mm;
      document.querySelectorAll('#choices .choice').forEach(function (b) { b.setAttribute('aria-checked', String(b.getAttribute('data-m') === mm)); });
      $('custom').hidden = mm !== 'custom';
      if ($('picks')) { $('picks').hidden = mm === 'cash' || mm in WHOLE; if (pickList !== modelFor(mm)) drawPicks(curCall && curCall.m === mm ? curCall : null); }
    }
    var pickList = null, curCall = null;
    $('choices').onclick = function (e) { var b = e.target.closest('.choice'); if (b) choose(b.getAttribute('data-m')); };
    function drawPicks(c) {
      var box = $('picks'), ml = modelFor(pick), CANDS = candsFor(pick);
      pickList = ml;
      if (!ml.length) { box.innerHTML = ''; return; }
      var swaps = {}, drops = (c && c.drops) || [];
      ((c && c.swaps) || []).forEach(function (x) { swaps[x[0]] = x[1]; });
      var opts = function (t) {
        var cur = drops.indexOf(t) >= 0 ? 'drop' : swaps[t] && CANDS.some(function (r) { return r.t === swaps[t]; }) ? 'swap:' + swaps[t] : 'keep';
        return '<option value="keep"' + (cur === 'keep' ? ' selected' : '') + '>Keep</option><option value="drop"' + (cur === 'drop' ? ' selected' : '') + '>Drop → cash</option>' +
          CANDS.map(function (r) { var v = 'swap:' + r.t; return '<option value="' + v + '"' + (cur === v ? ' selected' : '') + '>Swap → #' + r.rank + ' ' + esc(r.t) + ' (' + pct(r.score, 0) + ')</option>'; }).join('');
      };
      box.innerHTML = '<p class="ph">' + (pick === 'boost' || pick === 'boost100' || pick === 'cushion' ? 'Boost list' : 'Stocks') + ' · keep, drop (slot goes to cash), or swap in a top-10 stock not held</p>' + ml.map(function (t) { return TBL[t] || { t: t }; }).sort(function (a, b) { return (a.rank || 99) - (b.rank || 99); }).map(function (h) {
        return '<div class="pk" data-t="' + esc(h.t) + '"><span><b>' + esc(h.t) + '</b> <span class="muted">#' + (h.rank || '–') + ' · ' + pct(h.score, 0) + '</span></span>' +
          '<select aria-label="' + esc(h.t) + ': keep, drop or swap">' + opts(h.t) + '</select></div>';
      }).join('') + (CANDS.length ? '' : '<p class="swnote">No stocks ranked 6–10 outside the five this week.</p>');
      box.querySelectorAll('.pk').forEach(function (row) { var sel = row.querySelector('select'); row.classList.toggle('changed', sel.value !== 'keep'); sel.onchange = function () { row.classList.toggle('changed', sel.value !== 'keep'); }; });
    }
    function readPicks() {
      var swaps = [], drops = [], seen = {};
      $('picks').querySelectorAll('.pk').forEach(function (row) {
        var t = row.getAttribute('data-t'), v = row.querySelector('select').value;
        if (v === 'drop') drops.push(t);
        else if (v.indexOf('swap:') === 0 && !seen[v]) { seen[v] = 1; swaps.push([t, v.slice(5)]); }
      });
      return { swaps: swaps, drops: drops };
    }
    function showCall() {
      var own = act[FRI], carried = callFor(FRI);
      var c = own || carried;
      curCall = c;
      choose(c ? c.m : 'rotation');
      drawPicks(c);
      if (c && c.m === 'custom') { $('cu-s').value = c.s; $('cu-v').value = c.v; }
      cuSync();
      $('call-note').value = own && own.note ? own.note : '';
      $('call-clear').hidden = !own;
      $('call-status').textContent = own ? 'Saved: ' + callLabel(own) + (own.m === 'custom' ? ' ' + own.s + '/' + own.v + '/' + own.c : '')
        : carried ? 'Carrying forward: ' + callLabel(carried) : 'No call yet for this week.';
    }
    $('call-save').onclick = function () {
      if (!pick) return;
      var c = { m: pick, note: $('call-note').value.trim().slice(0, 300), at: new Date().toISOString() };
      if (pick === 'custom') { var cu = cuSync(); c.s = cu[0]; c.v = cu[1]; c.c = cu[2]; }
      if (pick !== 'cash') { var pk = readPicks(); if (pk.swaps.length) c.swaps = pk.swaps; if (pk.drops.length) c.drops = pk.drops; }
      calls[FRI] = c;
      var ok = saveCalls(); showCall(); draw(); drawRecord();
      if (!ok && !token) $('call-status').textContent = 'Could not save — this browser is blocking storage.';
      push('week of ' + D.tradeDate + ' — ' + callLabel(c));
    };
    $('call-clear').onclick = function () { calls[FRI] = { m: 'del', note: '', at: new Date().toISOString() }; saveCalls(); showCall(); draw(); drawRecord(); push('removed week of ' + D.tradeDate); };
    $('call-export').onclick = function () {
      var blob = new Blob([JSON.stringify({ app: 'nibii-calls', v: 1, calls: calls }, null, 1)], { type: 'application/json' });
      var a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'nibii-my-calls.json'; document.body.appendChild(a); a.click();
      setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 500);
    };
    $('call-import').onchange = function (e) {
      var f = e.target.files && e.target.files[0]; if (!f) return;
      var r = new FileReader();
      r.onload = function () {
        var n = 0, src = {};
        try { var j = JSON.parse(r.result); src = j && j.calls ? j.calls : j; } catch (x) {}
        var now = new Date().toISOString();
        Object.keys(src || {}).forEach(function (k) { if (src[k] && typeof src[k] === 'object') src[k] = Object.assign({}, src[k], { at: now }); });
        n = merge(src); saveCalls(); showCall(); draw(); drawRecord();
        $('call-status').textContent = n ? 'Restored ' + n + ' call' + (n > 1 ? 's' : '') + '.' : 'That file had no calls in it.';
        if (n) push('restored ' + n + ' calls');
        e.target.value = '';
      };
      r.readAsText(f);
    };
    // sync settings
    $('sync-toggle').onclick = function () { $('sync-panel').hidden = !$('sync-panel').hidden; };
    $('sync-save').onclick = function () {
      var t = $('sync-token').value.trim(); if (!t) return;
      token = t; try { localStorage.setItem(TK, t); } catch (x) {}
      $('sync-token').value = ''; syncUI('checking…');
      pull().then(function () { showCall(); draw(); drawRecord(); return push('connected a device'); })
        .then(function (ok) { if (ok) $('sync-panel').hidden = true; })
        .catch(function (e) {
          token = ''; try { localStorage.removeItem(TK); } catch (x) {}
          syncUI(e && e.message === 'token' ? 'GitHub refused that token — it needs Contents: Read and write on NIBII' : 'could not reach GitHub — try again');
        });
    };
    $('sync-off').onclick = function () { token = ''; try { localStorage.removeItem(TK); } catch (x) {} syncUI('this device disconnected'); };


    // ---- your record: your calls vs following Auto / Steps from your first call
    // HU.days rows: [date, top 5, sleeve, cash, boost list, boost 100% list, default plan, GLD, TLT, DBMF]; a mix puts the
    // money in those nine series (a missing value falls back as below, so an older build still adds up)
    var FB = [[1], [2], [3], [4, 1], [5, 4, 1], [6, 3], [7, 3], [8, 3], [9, 3]];
    function hv(x, j) { var ch = FB[j]; for (var i = 0; i < ch.length; i++) if (x[ch[i]]) return x[ch[i]]; return 1; }
    function simulate(mixAt, startTrade) {
      var tradeFri = {}; HU.weeks.forEach(function (w) { tradeFri[w[1]] = w[0]; });
      var out = [], u = [0, 0, 0, 0, 0, 0, 0, 0, 0], prev = null;
      HU.days.forEach(function (x) {
        if (x[0] < startTrade) return;
        if (prev) for (var j = 0; j < 9; j++) u[j] *= hv(x, j) / hv(prev, j);
        var nav = prev ? u.reduce(function (s, v) { return s + v; }, 0) : 1;
        if (x[0] in tradeFri) { var mm = mixAt(tradeFri[x[0]]) || [1, 0, 0]; for (var k = 0; k < 9; k++) u[k] = nav * (mm[k] || 0); }
        out.push([x[0], nav]); prev = x;
      });
      return out;
    }
    var RR = { a: '', b: '', all: false };   // all: every week in the table, not just the last REC_WEEKS
    var REC_WEEKS = 8;
    $('rr-from').onchange = function () { RR.a = $('rr-from').value; drawRecord(); };
    $('rr-to').onchange = function () { RR.b = $('rr-to').value; drawRecord(); };
    $('rr-all').onclick = function () { RR.a = RR.b = ''; drawRecord(); };
    function drawRecord() {
      var box = $('rec'), keys = Object.keys(act).sort();
      $('rec-range').hidden = true;
      if (!HU || !HU.days.length) { box.innerHTML = '<p class="muted">Record data is not available in this build.</p>'; return; }
      if (!keys.length) { box.innerHTML = '<p class="swnote">No calls yet. Make your first call on the left — your record starts at that week’s Monday trade and is compared with simply following the default plan, Auto or Steps over the same weeks.</p>'; return; }
      var w0 = HU.weeks.filter(function (w) { return w[0] >= keys[0]; })[0];
      var f0 = keys[0], start = w0 ? w0[1] : D.tradeDate, lastDay = HU.days[HU.days.length - 1][0];
      if (start > lastDay) { box.innerHTML = '<p class="swnote">Your record starts at the close of <b>' + fmtDate(start, { weekday: 'short', month: 'short', day: 'numeric' }) + '</b>, when your first call (' + esc(callLabel(act[f0])) + ') is traded. Check back after that close.</p>'; return; }
      var me = simulate(function (f) { return mixOf(callFor(f), f); }, start);
      // the daily update scores swaps / drops on real prices from the repo copy of the calls;
      // use it when it scored exactly these calls, else this page's estimate (model stocks)
      var SM = HU.mine, scored = !!(SM && SM.curve && SM.curve.length && JSON.stringify(SM.sig) === JSON.stringify(sigOf(act)));
      var hasPicks = keys.some(function (k) { return (act[k].swaps || []).length || (act[k].drops || []).length; });
      var baseC = null, slotsBy = {};
      if (scored) { me = SM.curve; baseC = SM.base; SM.weeks.forEach(function (w) { slotsBy[w[0]] = w[2]; }); }
      var au = simulate(function (f) { var w = WK[f]; return w ? [w[2], 1 - w[2], 0] : null; }, start);
      var stp = simulate(function (f) { var w = WK[f]; return w ? [w[3], 1 - w[3], 0] : null; }, start);
      var bst = simulate(function (f) { var w = WK[f]; return w && w[4] != null ? [0, 1 - w[4], 0, w[4]] : null; }, start);
      var b100 = simulate(function (f) { var w = WK[f]; return w && w[4] != null ? [0, 0, 0, 0, 1] : null; }, start);
      var cu = simulate(function (f) { var w = WK[f]; return w && w[5] != null ? [0, 1 - w[5], 0, 0, w[5]] : null; }, start);
      var dfl = HU.days.length && HU.days[HU.days.length - 1].length > 6 ? simulate(function () { return [0, 0, 0, 0, 0, 1, 0, 0]; }, start) : null;
      // optional From/To filter inside the record
      $('rec-range').hidden = false;
      var ra = RR.a && RR.a > start ? RR.a : start, rb = RR.b && RR.b < lastDay ? RR.b : lastDay;
      if (ra > rb) { var tt = ra; ra = rb; rb = tt; }
      $('rr-from').min = $('rr-to').min = start; $('rr-from').max = $('rr-to').max = lastDay;
      $('rr-from').value = ra; $('rr-to').value = rb;
      function cut(c) { return c.filter(function (p) { return p[0] >= ra && p[0] <= rb; }); }
      me = cut(me); au = cut(au); stp = cut(stp); bst = cut(bst); b100 = cut(b100); cu = cut(cu); if (baseC) baseC = cut(baseC); if (dfl) dfl = cut(dfl);
      if (me.length < 2) { box.innerHTML = '<p class="swnote">Pick a range with at least two trading days between ' + fmtDate(start, md) + ' and ' + fmtDate(lastDay, md) + '.</p>'; return; }
      function tot(c) { return c[c.length - 1][1] / c[0][1] - 1; }
      function dd(c) { var pk = c[0][1], m = 0; c.forEach(function (p) { pk = Math.max(pk, p[1]); m = Math.min(m, p[1] / pk - 1); }); return m; }
      var SER2 = [['You', me, 'var(--gold)']].concat(dfl && dfl.length === me.length ? [['Default plan', dfl, 'var(--s-rot)']] : []).concat([['Boost', bst, 'var(--s-boost)'], ['Boost 100%', b100, 'var(--s-b100)'], ['Cushion', cu, 'var(--s-cush)'], ['Auto', au, 'var(--s-plan)'], ['Steps', stp, 'var(--ink-2)']]);
      var pickNote = scored && hasPicks && baseC && baseC.length > 1
        ? '<p class="swnote" style="margin:4px 0 0">Your swaps & drops: <b class="' + tone(tot(me) - tot(baseC)) + '">' + pct(tot(me) - tot(baseC)) + '</b> vs the same mixes with the model’s own five stocks.</p>'
        : hasPicks && !scored ? '<p class="swnote" style="margin:4px 0 0">Swaps and drops are scored on real prices by the next daily update (after 5:20pm ET) once your calls are synced to the repo — until then “You” uses the model’s stocks.</p>' : '';
      var html = '<div class="rec-tiles">' + SER2.map(function (s) {
        return '<div class="rec-tile"><div class="k"><i style="--c:' + s[2] + '"></i>' + s[0] + '</div><div class="v ' + tone(tot(s[1])) + '">' + pct(tot(s[1])) + '</div><div class="d">worst ' + pct(dd(s[1])) + '</div></div>';
      }).join('') + '</div>' + pickNote + '<p class="chart-sub" style="margin:0">' + (ra === start && rb === lastDay ? 'Since ' + fmtDate(start, { weekday: 'short', month: 'short', day: 'numeric' }) : fmtDate(ra, md) + ' – ' + fmtDate(rb, md)) + ' · ' + (me.length - 1) + ' trading days</p><div class="chart" id="rec-chart"></div>';
      // weekly table, newest first
      var wks = HU.weeks.filter(function (w) { return w[1] >= start && w[1] <= lastDay; });
      var allW = wks; wks = wks.filter(function (w, i) { var e2 = i + 1 < allW.length ? allW[i + 1][1] : lastDay; return e2 > ra && w[1] < rb; });
      function val(c, d) { var v = null; for (var i = 0; i < c.length && c[i][0] <= d; i++) v = c[i][1]; return v; }
      var rowsW = wks.map(function (w, i) {
        var j = allW.indexOf(w), full = j + 1 < allW.length ? allW[j + 1][1] : lastDay, c = callFor(w[0]), m = mixOf(c, w[0]) || [1, 0, 0];
        var b0 = w[1] < ra ? ra : w[1], end = full > rb ? rb : full;
        var rm = val(me, end) / val(me, b0) - 1, rau = val(au, end) / val(au, b0) - 1;
        return '<tr><td>' + fmtDate(w[1], md) + (full === lastDay && full !== w[1] ? '*' : '') + (b0 !== w[1] || end !== full ? '<span class="note-i">part</span>' : '') + '</td><td>' + esc(callLabel(c)) + ' <span class="muted">' + mixTxt(m) + '</span>' +
          (slotsBy[w[0]] ? '<span class="note-i">' + slotsBy[w[0]].map(function (t) { return t ? esc(t) : 'cash'; }).join(' · ') + '</span>' : '') +
          (act[w[0]] && act[w[0]].note ? '<span class="note-i">“' + esc(act[w[0]].note) + '”</span>' : '') + '</td>' +
          '<td class="r hide-xs">' + mixTxt([w[2], 1 - w[2], 0]) + '</td><td class="r ' + tone(rm) + '">' + (b0 === end ? '–' : pct(rm)) + '</td><td class="r ' + tone(rau) + '">' + (b0 === end ? '–' : pct(rau)) + '</td></tr>';
      }).reverse().slice(0, 52);
      var moreW = rowsW.length > REC_WEEKS ? '<p class="swnote" style="margin:6px 0 0"><button type="button" class="linkbtn" id="rr-more">' +
        (RR.all ? 'Show the last ' + REC_WEEKS + ' weeks' : 'Show all ' + rowsW.length + ' weeks') + '</button></p>' : '';
      html += '<table class="wk"><thead><tr><th>Week of</th><th>Your call</th><th class="r hide-xs">Auto mix</th><th class="r">You</th><th class="r">Auto</th></tr></thead><tbody>' +
        (RR.all ? rowsW : rowsW.slice(0, REC_WEEKS)).join('') + '</tbody></table>' + moreW +
        '<p class="swnote">* week still running. Weeks run Monday close to Monday close; cash earns nothing (no T-bills). A call you skip carries the last one forward. The table keeps the last 52 weeks; the totals and chart cover the whole range.</p>';
      box.innerHTML = html;
      if ($('rr-more')) $('rr-more').onclick = function () { RR.all = !RR.all; drawRecord(); };
      if (me.length >= 2) {
        var cb = $('rec-chart'), W = Math.max(280, cb.clientWidth), H = 150, mg = { l: 40, r: 52, t: 8, b: 18 };
        var lo = Infinity, hi = -Infinity; SER2.forEach(function (s) { s[1].forEach(function (p) { lo = Math.min(lo, p[1]); hi = Math.max(hi, p[1]); }); });
        var pad = (hi - lo) * 0.1 || 0.01; lo -= pad; hi += pad;
        var n = me.length;
        function X(i) { return mg.l + i / (n - 1) * (W - mg.l - mg.r); }
        function Y(v) { return mg.t + (1 - (v - lo) / (hi - lo)) * (H - mg.t - mg.b); }
        var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': 'Your record vs Auto and Steps' });
        var g = el('g', { class: 'grid axis' }); svg.appendChild(g);
        [lo + pad, 1, hi - pad].forEach(function (v, j) { if (j === 1 && (v < lo || v > hi)) return; g.appendChild(el('line', { x1: mg.l, x2: W - mg.r, y1: Y(v), y2: Y(v) })); var t = el('text', { x: mg.l - 6, y: Y(v) + 4, 'text-anchor': 'end' }); t.textContent = pct(v - 1, 0); g.appendChild(t); });
        SER2.slice().reverse().forEach(function (s) {
          svg.appendChild(el('path', { d: s[1].map(function (p, i) { return (i ? 'L' : 'M') + X(i).toFixed(1) + ' ' + Y(p[1]).toFixed(1); }).join(''), style: 'fill:none;stroke-width:2;stroke:' + s[2] + (s[0] === 'Steps' ? ';stroke-dasharray:4 3' : '') }));
          var t = el('text', { x: W - mg.r + 6, y: Y(s[1][n - 1][1]) + 4, style: 'fill:var(--ink-2);font-size:11px' }); t.textContent = s[0]; svg.appendChild(t);
        });
        var ax = el('g', { class: 'axis' }); svg.appendChild(ax);
        [0, n - 1].forEach(function (i) { var t = el('text', { x: X(i), y: H - 4, 'text-anchor': i ? 'end' : 'start' }); t.textContent = fmtDate(me[i][0], md); ax.appendChild(t); });
        cb.appendChild(svg);
      }
    }
    showCall(); drawRecord(); syncUI('');
    pull().then(function (n) { if (n) { showCall(); draw(); drawRecord(); } syncUI(n ? 'loaded ' + n + ' from the repo' : ''); })
      .catch(function (e) { syncUI(e && e.message === 'token' ? 'repo refused the token' : 'could not reach the repo'); });
    var rr; window.addEventListener('resize', function () { clearTimeout(rr); rr = setTimeout(drawRecord, 150); });

    // sleeve card
    var maxR = 0.01; SL.assets.forEach(function (a) { maxR = Math.max(maxR, Math.abs(a.r6 || 0)); });
    var since = SL.history.length ? SL.history[0].d : null;
    $('sleeve-sub').textContent = 'Holds the best 6-month return of the six · ' + SL.held + (since ? ' since ' + fmtDate(since) : '');
    $('assets').innerHTML = SL.assets.slice().sort(function (a, b) { return (b.r6 || -9) - (a.r6 || -9); }).map(function (a) {
      var w = Math.abs(a.r6 || 0) / maxR * 50, neg = (a.r6 || 0) < 0;
      return '<li class="' + (a.t === SL.held ? 'pick' : '') + '"><span class="atk">' + esc(a.t) + '</span>' +
        '<span title="' + esc(a.n) + '"><span class="small">' + esc(a.n) + '</span><span class="abar"><i style="--c:' + (neg ? 'var(--neg)' : 'var(--pos)') + ';' + (neg ? 'right:50%;left:auto;' : '') + 'width:' + w + '%"></i></span></span>' +
        '<span class="num ' + tone(a.r6) + '">' + pct(a.r6) + '</span></li>';
    }).join('');
    var ss = SL.stats;
    $('sleeve-note').innerHTML = (D.signalDay && SL.held !== SL.prevHeld ? '<b>New sleeve pick: ' + esc(SL.prevHeld) + ' → ' + esc(SL.held) + ' on Monday, for mixes that hold the sleeve.</b> '
        : !D.signalDay && SL.preview !== SL.held ? '<b>Preview: if Friday’s signal were today, switch ' + esc(SL.held) + ' → ' + esc(SL.preview) + '.</b> ' : '') +
      'Sleeve alone since ' + SINCE + ': ' + pct(ss.annual, 0) + ' a year, worst drop ' + pct(ss.maxDD, 0) + '. 6-month returns, dividends included. ' +
      '<b>Only the Auto, Steps, Boost and Boost + cushion mixes (and fixed splits with a sleeve part) hold the sleeve.</b> The default plan (Boost + rotation) never does: when it steps out of stocks it holds long Treasuries (TLT), gold (GLD) or managed futures (DBMF), picked by its own rules.';
  })();
  });

  // date range for the track record (defaults to everything since the start)
  var ALL0, ALL1; __g("L1870 var ALL0 = D.curves.strategy[0][0], ALL1 = D.curves.strategy", function () { ALL0 = D.curves.strategy[0][0]; ALL1 = D.curves.strategy[D.curves.strategy.length - 1][0]; });
  var R = { a: ALL0, b: ALL1 };
  function inR(c) { return c.filter(function (p) { return p[0] >= R.a && p[0] <= R.b; }); }
  // after-tax view, measured from the start of the selected range: what you would keep if you cashed out
  // that day. Strategies: 37% on each calendar year's net gain (losses carried forward), paid the next
  // April 15, and 37% on this year's unpaid gain. SPY / QQQ: bought at the range start and held;
  // 20% on dividends as paid, 20% on the gain if held over a year (37% if not).
  var TAX = false, YIELD = { SPY: 0.016, QQQ: 0.007, SPMO: 0.01 };
  function taxed(c, key) {
    if (c.length < 2) return c;
    var out = [[c[0][0], c[0][1]]];
    if (YIELD[key] != null) {
      var basis = c[0][1], t0 = Date.parse(c[0][0]);
      for (var i = 1; i < c.length; i++) {
        var yrs = (Date.parse(c[i][0]) - t0) / 31557600000;
        var v = c[i][1] * Math.pow(1 - 0.20 * YIELD[key], yrs), rate = yrs > 1 ? 0.20 : 0.37;
        out.push([c[i][0], v - rate * Math.max(0, v - basis)]);
      }
      return out;
    }
    var A = c[0][1], G = 0, carry = 0, owed = 0, pay = null, yr = c[0][0].slice(0, 4);
    for (var j = 1; j < c.length; j++) {
      var d = c[j][0], y = d.slice(0, 4);
      if (y !== yr) {
        var net = G - carry;
        if (net > 0) { owed += 0.37 * net; carry = 0; } else carry = -net;
        G = 0; yr = y; pay = y + '-04-15';
      }
      if (owed > 0 && pay && d >= pay) { A -= owed; owed = 0; pay = null; }
      var g = A * (c[j][1] / c[j - 1][1] - 1);
      A += g; G += g;
      out.push([d, A - owed - 0.37 * Math.max(0, G - carry)]);
    }
    return out;
  }
  function view(key) { var c = inR(D.curves[key] || []); return TAX ? taxed(c, key) : c; }
  function rstat(key) {
    var c = view(key);
    if (c.length < 2) return null;
    var pk = c[0][1], dd = 0; c.forEach(function (p) { pk = Math.max(pk, p[1]); dd = Math.min(dd, p[1] / pk - 1); });
    var tot = c[c.length - 1][1] / c[0][1] - 1, yrs = (Date.parse(c[c.length - 1][0]) - Date.parse(c[0][0])) / 31557600000;
    return { tot: tot, ann: yrs >= 0.95 ? Math.pow(1 + tot, 1 / yrs) - 1 : null, dd: dd };
  }
  // the default plan's curve (Boost + rotation unless the scan says otherwise)
  var DEFK; __g("L1914 var DEFK = ({ auto: plan, rotation: rotation, boost: bo", function () { DEFK = ({ auto: 'plan', rotation: 'rotation', boost: 'boost', boost100: 'boost100', cushion: 'cushion', calls: 'calls', cushionCalls: 'cushionCalls' })[(D.plan && D.plan['default']) || 'rotation'] || 'rotation'; });
  function tile(label, value, sub, cls, wcls) { return '<div class="stat' + (wcls ? ' ' + wcls : '') + '"><span class="stat-label">' + label + '</span><span class="stat-value ' + (cls || '') + '">' + value + '</span><span class="stat-sub">' + sub + '</span></div>'; }
  function drawStats() {
    var t5 = rstat('strategy'), au = rstat('plan'), st = rstat('steps'), sp = rstat('SPY'), qq = rstat('QQQ'), sm = rstat('SPMO'), bo = rstat('boost'), b1 = rstat('boost100'), cs = rstat('cushion'), ro = rstat('rotation'), ca = rstat('calls'), cc = rstat('cushionCalls');
    if (!t5) { $('stats').innerHTML = tile('Range', '–', 'pick at least two trading days', ''); return; }
    function yr(x) { return x && x.ann != null ? pct(x.ann, 0) + ' a year' : 'under a year'; }
    var DEFL = { rotation: 'Boost + rotation', boost100: 'Boost 100%', cushion: 'Boost + cushion', calls: 'Boost 100% + calls', cushionCalls: 'Boost + cushion + calls', plan: 'Auto mix', boost: 'Boost' };
    var one = function (k, x, label) { return x ? tile(label, pct(x.tot, 0), yr(x) + ' · worst ' + pct(x.dd, 0), tone(x.tot)) : ''; };
    var dx = rstat(DEFK);
    $('stats').innerHTML =
      (dx ? tile((DEFL[DEFK] || DEFK) + '<span class="badge-def">default</span>', pct(dx.tot, 0), yr(dx) + ' · worst ' + pct(dx.dd, 0), tone(dx.tot), 'default') : '') +
      tile('Top 5 basic rule', pct(t5.tot, 0), yr(t5), tone(t5.tot)) +
      (bo || au ? tile('Boost / Auto', (bo ? pct(bo.tot, 0) : '–') + ' / ' + (au ? pct(au.tot, 0) : '–'), (bo ? yr(bo) : '') + ' · worst ' + (bo ? pct(bo.dd, 0) : '–') + ' / ' + (au ? pct(au.dd, 0) : '–'), tone(bo && bo.tot)) : '') +
      (DEFK !== 'rotation' ? one('rotation', ro, 'Boost + rotation') : '') +
      (DEFK !== 'boost100' ? one('boost100', b1, 'Boost 100%') : '') +
      (DEFK !== 'cushion' ? one('cushion', cs, 'Boost + cushion') : '') +
      (DEFK !== 'calls' ? one('calls', ca, 'Boost 100% + calls') : '') +
      (DEFK !== 'cushionCalls' ? one('cushionCalls', cc, 'Boost + cushion + calls') : '') +
      tile('SPY / QQQ', pct(sp.tot, 0) + ' / ' + pct(qq.tot, 0), 'worst ' + pct(sp.dd, 0) + ' / ' + pct(qq.dd, 0)) +
      (sm ? tile('SPMO (momentum ETF)', pct(sm.tot, 0), yr(sm) + ' · worst ' + pct(sm.dd, 0) + (view('SPMO')[0][0] > inR(D.curves.strategy)[0][0] ? ' · since ' + fmtDate(view('SPMO')[0][0], { month: 'short', year: 'numeric' }) : ''), tone(sm.tot)) : '') +
      tile('Top 5 basic: worst drop', pct(t5.dd, 0), R.a === ALL0 && R.b === ALL1 ? 'since ' + TSINCE : 'in this range', 'neg');
    $('range-hint').textContent = (TRK ? 'Backtest with the stocks in the S&P 500 at the time' : '$100 in the rule vs buying and holding') + ' · ' + fmtDate(inR(D.curves.strategy)[0][0]) + ' – ' + fmtDate(R.b) +
      (TAX ? ' · after tax: rule 37% on each year’s gains (paid each April), SPY/QQQ/SPMO held, 20% long-term · value if cashed out that day' : ' · before tax');
  }
  var rf, rto, ryf, ryt; __g("L1938 var rf = $(r-from), rto = $(r-to), ryf = $(ry-from), r", function () { rf = $('r-from'); rto = $('r-to'); ryf = $('ry-from'); ryt = $('ry-to'); });
  __g("L1939 (function () { var o = ; for (var y = +ALL0.slice(0, 4); y", function () { (function () {
    var o = '';
    for (var y = +ALL0.slice(0, 4); y <= +ALL1.slice(0, 4); y++) o += '<option value="' + y + '">' + y + '</option>';
    ryf.innerHTML = ryt.innerHTML = o;
    ryf.value = ALL0.slice(0, 4); ryt.value = ALL1.slice(0, 4);
  })();
  });
  // a whole-year range: Jan 1 of the first year (the prior year's last close is the base) to Dec 31 of the last
  // a range based on the last close of December belongs to the next year
  function shownYear(d) { var y = +d.slice(0, 4); return String(d.slice(5) >= '12-24' && y < +ALL1.slice(0, 4) ? y + 1 : y); }
  function yearStart(y) { var prev = D.curves.strategy.filter(function (p) { return p[0] < y + '-01-01'; }); return prev.length ? prev[prev.length - 1][0] : ALL0; }
  __g("L1949 ryf.onchange = function () { var a = +ryf.value, b = Math.ma", function () { ryf.onchange = function () { var a = +ryf.value, b = Math.max(a, +ryt.value); setRange(yearStart(a), b + '-12-31'); };
  });
  __g("L1950 ryt.onchange = function () { var b = +ryt.value, a = Math.mi", function () { ryt.onchange = function () { var b = +ryt.value, a = Math.min(+ryf.value, b); setRange(yearStart(a), b + '-12-31'); };
  });
  __g("L1951 rf.min = rto.min = ALL0;", function () { rf.min = rto.min = ALL0;
  }); __g("L1951 rf.max = rto.max = ALL1;", function () { rf.max = rto.max = ALL1;
  }); __g("L1951 rf.value = ALL0;", function () { rf.value = ALL0;
  }); __g("L1951 rto.value = ALL1;", function () { rto.value = ALL1;
  });
  function setRange(a, b) {
    R.a = a < ALL0 ? ALL0 : a; R.b = b > ALL1 ? ALL1 : b;
    if (R.a > R.b) { var t = R.a; R.a = R.b; R.b = t; }
    rf.value = R.a; rto.value = R.b;
    ryf.value = shownYear(R.a); ryt.value = R.b.slice(0, 4);
    document.querySelectorAll('#r-pre button').forEach(function (x) { x.setAttribute('aria-pressed', 'false'); });
    drawStats(); drawGrowth();
  }
  __g("L1960 rf.onchange = function () { if (rf.value) setRange(rf.value,", function () { rf.onchange = function () { if (rf.value) setRange(rf.value, R.b); };
  });
  __g("L1961 rto.onchange = function () { if (rto.value) setRange(R.a, rt", function () { rto.onchange = function () { if (rto.value) setRange(R.a, rto.value); };
  });
  __g("L1962 $(r-tax).onclick = function (e) { var bt = e.target.closes", function () { $('r-tax').onclick = function (e) {
    var bt = e.target.closest('button'); if (!bt) return;
    TAX = bt.getAttribute('data-t') === '1';
    document.querySelectorAll('#r-tax button').forEach(function (x) { x.setAttribute('aria-pressed', String(x === bt)); });
    drawStats(); drawGrowth();
  };
  });
  __g("L1968 $(r-pre).onclick = function (e) { var bt = e.target.closes", function () { $('r-pre').onclick = function (e) {
    var bt = e.target.closest('button'); if (!bt) return;
    var k = bt.getAttribute('data-r'), end = new Date(ALL1 + 'T12:00:00Z'), a = ALL0;
    if (k === 'ytd') a = yearStart(+ALL1.slice(0, 4));
    else if (k !== 'all') { var d0 = new Date(end); d0.setUTCFullYear(d0.getUTCFullYear() - parseInt(k, 10)); a = d0.toISOString().slice(0, 10); }
    setRange(a, ALL1);
    bt.setAttribute('aria-pressed', 'true');
  };
  });

  // monthly plans
  __g("L1978 (function () { var M = D.monthly; if (!M) return; var md = {", function () { (function () {
    var M = D.monthly;
    if (!M) return;
    var md = { month: 'short', day: 'numeric' };
    function card(b, title, color, note) {
      var sp = (b.split || '100/0').split('/');
      var rows = b.holdings.map(function (h) {
        return '<tr><td><span class="sw" style="--c:' + color + '"></span><b>' + esc(h.t) + '</b> <span class="muted"><span class="nm2">' + esc(h.n) + '</span></span></td>' +
          '<td class="r muted">' + (h.since ? fmtDate(h.since, md) : '') + '</td><td class="r ' + tone(h.sinceRet || 0) + '">' + (h.sinceRet == null ? '–' : pct(h.sinceRet, 1)) + '</td></tr>';
      }).join('');
      var tr = (b.trades || []).slice(0, 6).map(function (x) {
        return (x.side === 'buy' ? 'bought ' : 'sold ') + '<b>' + esc(x.t) + '</b> ' + fmtDate(x.d, md);
      }).join(' · ');
      return '<div class="card"><p class="chart-title">' + title + '</p>' +
        '<p class="chart-sub">This month ' + sp[0] + '% stocks' +
        (b.sleeve ? ', ' + sp[1] + '% in ' + esc(b.sleeve) : '') + '</p>' +
        '<table class="alloc"><tbody>' + (rows || '<tr><td class="muted">No holdings yet</td></tr>') + '</tbody></table>' +
        '<p class="mlist">Held since · gain since bought' + (tr ? '<br>Recent: ' + tr : '') + '</p>' +
        (note ? '<p class="note">' + note + '</p>' : '') + '</div>';
    }
    var next = 'Next decision at the ' + fmtDate(M.nextDecision, md) + ' close, traded ' + fmtDate(M.nextTrade, md) + '.';
    var pv = (M.preview || []).length ? ' If the month ended today it would hold ' + M.preview.map(esc).join(', ') + '.' : '';
    $('monthly').innerHTML = card(M.boost, 'Monthly boost', 'var(--s-monb)', next) + card(M.auto, 'Monthly auto', 'var(--s-mon)', next + pv);
    $('monthly-wrap').hidden = false;
  })();
  });

  // growth chart
  var SER = [['strategy', 'Top 5 basic rule', 'var(--s-strat)', 'main'], ['QQQ', 'QQQ', 'var(--s-qqq)', ''], ['SPY', 'SPY', 'var(--s-spy)', '']];
  __g("L2006 if (D.curves.SPMO) SER.splice(SER.length - 2, 0, [SPMO, S", function () { if (D.curves.SPMO) SER.splice(SER.length - 2, 0, ['SPMO', 'SPMO (from Oct 2015)', 'var(--s-spmo)', '']);
  });
  __g("L2007 if (D.curves.plan && D.plan) SER.splice(1, 0, [plan, Plan", function () { if (D.curves.plan && D.plan) SER.splice(1, 0, ['plan', 'Plan (auto mix)', 'var(--s-plan)', 'main']);
  });
  __g("L2008 if (D.curves.boost && D.plan) SER.splice(1, 0, [boost, Pl", function () { if (D.curves.boost && D.plan) SER.splice(1, 0, ['boost', 'Plan (boost)', 'var(--s-boost)', 'main']);
  });
  __g("L2009 if (D.curves.boost100 && D.plan) SER.splice(2, 0, [boost100", function () { if (D.curves.boost100 && D.plan) SER.splice(2, 0, ['boost100', 'Boost 100%', 'var(--s-b100)', 'main']);
  });
  __g("L2010 if (D.curves.cushion && D.plan) SER.splice(3, 0, [cushion,", function () { if (D.curves.cushion && D.plan) SER.splice(3, 0, ['cushion', 'Boost + cushion', 'var(--s-cush)', 'main']);
  });
  __g("L2011 if (D.curves.calls && D.plan) SER.splice(3, 0, [calls, Bo", function () { if (D.curves.calls && D.plan) SER.splice(3, 0, ['calls', 'Boost 100% + calls', 'var(--s-calls)', 'main']);
  });
  __g("L2012 if (D.curves.rotation && D.plan) SER.splice(1, 0, [rotation", function () { if (D.curves.rotation && D.plan) SER.splice(1, 0, ['rotation', 'Boost + rotation', 'var(--s-rot)', 'main']);
  });
  __g("L2013 if (D.curves.cushionCalls && D.plan) SER.splice(6, 0, [cush", function () { if (D.curves.cushionCalls && D.plan) SER.splice(6, 0, ['cushionCalls', 'Boost + cushion + calls', 'var(--s-ccalls)', 'main']);
  });
  __g("L2014 if (D.curves.monthlyBoost) SER.splice(SER.length - 2, 0, [m", function () { if (D.curves.monthlyBoost) SER.splice(SER.length - 2, 0, ['monthlyBoost', 'Monthly boost', 'var(--s-monb)', 'main']);
  });
  __g("L2015 if (D.curves.monthly) SER.splice(SER.length - 2, 0, [monthl", function () { if (D.curves.monthly) SER.splice(SER.length - 2, 0, ['monthly', 'Monthly auto', 'var(--s-mon)', 'main']);
  });
  // the default plan leads the legend, drawn thickest and labelled as the default
  __g("L2017 (function () { var i = SER.findIndex(function (x) { return x", function () { (function () {
    var i = SER.findIndex(function (x) { return x[0] === DEFK; });
    if (i >= 0) { var d0 = SER.splice(i, 1)[0]; SER.unshift([d0[0], d0[1] + ' (default)', d0[2], 'main default']); }
  })();
  });
  var SIMPLE = [DEFK, 'SPY', 'QQQ'];
  function simpleHide() { var h = {}; SER.forEach(function (x) { if (SIMPLE.indexOf(x[0]) < 0) h[x[0]] = 1; }); return h; }
  var HIDE = null; __g("L2023 try { HIDE = JSON.parse(localStorage.getItem(nibii-hide-lin", function () { try { HIDE = JSON.parse(localStorage.getItem('nibii-hide-lines2') || 'null'); } catch (e) {}
  });
  __g("L2024 if (!HIDE) HIDE = simpleHide();", function () { if (!HIDE) HIDE = simpleHide();
  });
  function drawLegend() {
    var simple = SER.every(function (x) { return !HIDE[x[0]] === (SIMPLE.indexOf(x[0]) >= 0); });
    var all = SER.every(function (x) { return !HIDE[x[0]]; });
    $('legend').innerHTML = '<span class="seg" id="lg-preset"><button type="button" data-p="def" aria-pressed="' + String(simple) + '">Default vs SPY &amp; QQQ</button><button type="button" data-p="all" aria-pressed="' + String(all) + '">All mixes</button></span>' +
      SER.map(function (s) { return '<button type="button" class="lg' + (s[0] === DEFK ? ' default' : '') + '" data-k="' + s[0] + '" aria-pressed="' + String(!HIDE[s[0]]) + '"><i class="key" style="--c:' + s[2] + '"></i>' + s[1] + '</button>'; }).join('') +
      '<span class="muted lg-hint">tap a line to hide / show it</span>';
  }
  var scale = 'log';
  __g("L2033 try { scale = localStorage.getItem(nibii-mom-scale) || lo", function () { try { scale = localStorage.getItem('nibii-mom-scale') || 'log'; } catch (e) {}
  });
  __g("L2034 drawLegend();", function () { drawLegend();
  });
  __g("L2035 $(legend).onclick = function (e) { var pb = e.target.close", function () { $('legend').onclick = function (e) {
    var pb = e.target.closest('#lg-preset button');
    if (pb) { HIDE = pb.getAttribute('data-p') === 'all' ? {} : simpleHide(); try { localStorage.setItem('nibii-hide-lines2', JSON.stringify(HIDE)); } catch (x) {} drawLegend(); drawGrowth(); return; }
    var b = e.target.closest('.lg'); if (!b) return;
    var k = b.getAttribute('data-k'), shownN = SER.filter(function (s) { return !HIDE[s[0]]; }).length;
    if (!HIDE[k] && shownN <= 1) return;   // keep at least one line
    if (HIDE[k]) delete HIDE[k]; else HIDE[k] = 1;
    try { localStorage.setItem('nibii-hide-lines2', JSON.stringify(HIDE)); } catch (x) {}
    drawLegend(); drawGrowth();
  };
  });
  function day(s) { return Date.parse(s + 'T12:00:00Z'); }
  function money(v) { return '$' + (v >= 1000 ? Math.round(v).toLocaleString() : v.toFixed(0)); }
  function drawGrowth() {
    document.querySelectorAll('#scale-seg button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === scale)); });
    var box = $('growth'); box.innerHTML = '';
    // a line that starts later than the range (SPMO) starts at SPY's level that day: SPY until then
    var spyV = view('SPY'), s0 = spyV.length ? spyV[0][0] : '';
    function lift(c) { if (!c.length || !s0 || c[0][0] <= s0) return 1; var q = spyV.filter(function (p) { return p[0] <= c[0][0]; }); return q.length ? q[q.length - 1][1] / spyV[0][1] : 1; }
    var series = SER.filter(function (s) { return !HIDE[s[0]] && view(s[0]).length; }).map(function (s) { var c = view(s[0]), b0 = c.length ? c[0][1] / lift(c) : 1; return { name: s[1], c: s[2], cls: s[3], pts: c.map(function (p) { return [day(p[0]), p[1] / b0 * 100]; }) }; });
    if (!series[0].pts.length) return;
    var W = Math.max(320, box.clientWidth), H = Math.round(Math.min(380, Math.max(240, W * 0.5))), m = { l: 56, r: 64, t: 10, b: 26 };
    var xs = [], ys = [];
    series.forEach(function (s) { s.pts.forEach(function (p) { xs.push(p[0]); ys.push(p[1]); }); });
    var x0 = Math.min.apply(null, xs), x1 = Math.max.apply(null, xs), lo = Math.min.apply(null, ys), hi = Math.max.apply(null, ys);
    var log = scale === 'log', f = log ? Math.log : function (v) { return v; };
    var ticks = [];
    if (log) { [50, 100, 200, 500, 1000, 2000, 5000, 10000, 20000, 50000, 100000, 200000, 500000, 1000000, 2000000].forEach(function (v) { if (v >= lo * 0.9 && v <= hi * 1.1) ticks.push(v); }); }
    if (!log || ticks.length < 3) { ticks = []; var st = Math.pow(10, Math.floor(Math.log10((hi - lo) / 4))); st = (hi - lo) / st > 20 ? st * 5 : (hi - lo) / st > 8 ? st * 2 : st; for (var v = Math.ceil(lo / st) * st; v <= hi; v += st) ticks.push(v); }
    var y0 = f(Math.min(lo, ticks[0] || lo)), y1 = f(Math.max(hi, ticks[ticks.length - 1] || hi));
    function X(t) { return m.l + (t - x0) / (x1 - x0) * (W - m.l - m.r); }
    function Y(v) { return m.t + (1 - (f(v) - y0) / (y1 - y0 || 1)) * (H - m.t - m.b); }
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': 'Growth of $100' }), g = el('g', { class: 'grid axis' });
    ticks.forEach(function (v) { g.appendChild(el('line', { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) })); var t = el('text', { x: m.l - 8, y: Y(v) + 4, 'text-anchor': 'end' }); t.textContent = money(v); g.appendChild(t); });
    if (x1 - x0 > 400 * 864e5) { var ystep = Math.max(1, Math.ceil(40 / ((W - m.l - m.r) / ((x1 - x0) / (365.25 * 864e5))))); for (var yr = new Date(x0).getUTCFullYear() + 1; Date.UTC(yr, 0, 1) <= x1; yr++) { if (yr % ystep) continue; var tx = el('text', { x: X(Date.UTC(yr, 0, 1)), y: H - 6, 'text-anchor': 'middle' }); tx.textContent = yr; g.appendChild(tx); } }
    else { [x0, (x0 + x1) / 2, x1].forEach(function (t, j) { var tx = el('text', { x: X(t), y: H - 6, 'text-anchor': j === 0 ? 'start' : j === 2 ? 'end' : 'middle' }); tx.textContent = new Date(t).toLocaleDateString(undefined, { month: 'short', day: 'numeric', year: '2-digit' }); g.appendChild(tx); }); }
    svg.appendChild(g);
    svg.appendChild(el('line', { class: 'base', x1: m.l, x2: W - m.r, y1: Y(100), y2: Y(100) }));
    var ends = [];
    series.slice().reverse().forEach(function (s) {
      svg.appendChild(el('path', { class: 'line ' + s.cls, d: s.pts.map(function (p, i) { return (i ? 'L' : 'M') + X(p[0]).toFixed(1) + ' ' + Y(p[1]).toFixed(1); }).join(''), style: 'stroke:' + s.c }));
      var last = s.pts[s.pts.length - 1]; ends.push({ y: Y(last[1]), v: last[1], c: s.c });
    });
    ends.sort(function (a, b) { return a.y - b.y; });
    for (var i = 1; i < ends.length; i++) if (ends[i].y - ends[i - 1].y < 13) ends[i].y = ends[i - 1].y + 13;
    ends.forEach(function (e) { svg.appendChild(el('rect', { x: W - m.r + 4, y: e.y - 1.5, width: 8, height: 3, rx: 1, style: 'fill:' + e.c })); var t = el('text', { class: 'endlabel', x: W - m.r + 16, y: e.y + 4 }); t.textContent = money(e.v); svg.appendChild(t); });
    var cross = el('line', { class: 'cross', y1: m.t, y2: H - m.b, visibility: 'hidden' }); svg.appendChild(cross);
    var dots = series.map(function (s) { var c = el('circle', { class: 'dotm', r: 4, style: 'fill:' + s.c, visibility: 'hidden' }); svg.appendChild(c); return c; });
    var tip = document.createElement('div'); tip.className = 'tip'; tip.hidden = true;
    box.appendChild(svg); box.appendChild(tip);
    var allX = series[0].pts.map(function (p) { return p[0]; });
    function at(s, t) { var lo2 = 0, hi2 = s.pts.length - 1; if (t < s.pts[0][0]) return null; while (lo2 < hi2) { var mid = (lo2 + hi2 + 1) >> 1; if (s.pts[mid][0] <= t) lo2 = mid; else hi2 = mid - 1; } return s.pts[lo2]; }
    svg.addEventListener('pointermove', function (e) {
      var rect = svg.getBoundingClientRect(), px = (e.clientX - rect.left) / rect.width * W, t = x0 + (px - m.l) / (W - m.l - m.r) * (x1 - x0);
      var k = 0; while (k < allX.length - 1 && allX[k + 1] <= t) k++; var tx = allX[k], sx = X(tx);
      cross.setAttribute('x1', sx); cross.setAttribute('x2', sx); cross.setAttribute('visibility', 'visible');
      tip.textContent = ''; var hd = document.createElement('div'); hd.textContent = new Date(tx).toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' }); hd.style.marginBottom = '4px'; tip.appendChild(hd);
      series.forEach(function (s, j) {
        var p = at(s, tx), row = document.createElement('div'); row.className = 'row';
        var key = document.createElement('i'); key.style.setProperty('--c', s.c); row.appendChild(key);
        var b = document.createElement('b'); b.textContent = p ? money(p[1]) : '–'; row.appendChild(b);
        row.appendChild(document.createTextNode(' ' + s.name)); tip.appendChild(row);
        if (p) { dots[j].setAttribute('cx', X(p[0])); dots[j].setAttribute('cy', Y(p[1])); dots[j].setAttribute('visibility', 'visible'); }
      });
      tip.hidden = false; var bx = sx / W * rect.width, left = bx + 12; if (left + tip.offsetWidth > rect.width) left = bx - tip.offsetWidth - 12;
      tip.style.left = Math.max(0, left) + 'px'; tip.style.top = '8px';
    });
    svg.addEventListener('pointerleave', function () { tip.hidden = true; cross.setAttribute('visibility', 'hidden'); dots.forEach(function (d) { d.setAttribute('visibility', 'hidden'); }); });
  }
  __g("L2103 $(scale-seg).onclick = function (e) { var b = e.target.clo", function () { $('scale-seg').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; scale = b.getAttribute('data-v'); try { localStorage.setItem('nibii-mom-scale', scale); } catch (x) {} drawGrowth(); };
  });
  __g("L2104 drawStats();", function () { drawStats();
  }); __g("L2104 drawGrowth();", function () { drawGrowth();
  });
  var rt; __g("L2105 window.addEventListener(resize, function () { clearTimeout", function () { window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(drawGrowth, 150); });
  });

  __g("L2107 (function () { var yS = D.years && D.years.strategy, yQ = D.", function () { (function () {
    var yS = D.years && D.years.strategy, yQ = D.years && D.years.QQQ;
    if (!yS || !yQ) return;
    var lag = Object.keys(yS).sort().filter(function (y) { return yQ[y] != null && yS[y] < yQ[y]; });
    var cur = new Date().getFullYear().toString();
    lag = lag.filter(function (y) { return y !== cur; });
    var txt = lag.length ? (lag.length > 1 ? lag.slice(0, -1).join(', ') + ' and ' + lag[lag.length - 1] : lag[0]) : 'no full year';
    var t = document.getElementById('trail-yrs'); if (t) t.textContent = txt;
  })();
  });
  __g("L2116 if (bt(boost100) && $(risk-dd)) $(risk-dd).textContent", function () { if (bt('boost100') && $('risk-dd')) $('risk-dd').textContent = pct(bt('boost100').maxDD, 0);
  });
  __g("L2117 if (bt(rotation) && $(risk-dd-plan)) $(risk-dd-plan).t", function () { if (bt('rotation') && $('risk-dd-plan')) $('risk-dd-plan').textContent = pct(bt('rotation').maxDD, 0);
  });
  // years
  var ys, maxAbs; __g("L2119 var ys = Object.keys(D.years.strategy).sort(), maxAbs = 0;", function () { ys = Object.keys(D.years.strategy).sort(); maxAbs = 0; });
  var YK; __g("L2120 var YK = (D.years.monthly ? [rotation, calls, boost100", function () { YK = (D.years.monthly ? ['rotation', 'calls', 'boost100', 'cushionCalls', 'cushion', 'boost', 'plan', 'SPY', 'QQQ', 'SPMO'] : ['strategy', 'rotation', 'calls', 'boost100', 'cushionCalls', 'cushion', 'boost', 'plan', 'SPY', 'QQQ', 'SPMO'])
    .filter(function (k) { return D.years[k]; }); });
  __g("L2122 if (YK.indexOf(DEFK) > 0) { YK.splice(YK.indexOf(DEFK), 1); ", function () { if (YK.indexOf(DEFK) > 0) { YK.splice(YK.indexOf(DEFK), 1); YK.unshift(DEFK); }
  });
  var YC = { strategy: 'var(--s-strat)', boost: 'var(--s-boost)', boost100: 'var(--s-b100)', cushion: 'var(--s-cush)', plan: 'var(--s-plan)', monthlyBoost: 'var(--s-monb)', monthly: 'var(--s-mon)', SPY: 'var(--s-spy)', QQQ: 'var(--s-qqq)', SPMO: 'var(--s-spmo)', calls: 'var(--s-calls)', cushionCalls: 'var(--s-ccalls)', rotation: 'var(--s-rot)' };
  var YH = { strategy: 'Top 5 basic', boost: 'Boost', boost100: 'Boost 100%', cushion: 'Cushion', plan: 'Auto', monthlyBoost: 'M boost', monthly: 'M auto', SPY: 'SPY', QQQ: 'QQQ', SPMO: 'SPMO', calls: 'B100 + calls', cushionCalls: 'Cush + calls', rotation: 'Boost + rotation' };
  var YHD = function (k) { return k === DEFK ? 'Default<span class="sub">' + YH[k] + '</span>' : YH[k]; };
  __g("L2126 ys.forEach(function (y) { YK.forEach(function (k) { maxAbs =", function () { ys.forEach(function (y) { YK.forEach(function (k) { maxAbs = Math.max(maxAbs, Math.abs(D.years[k][y] || 0)); }); });
  });
  var barMax; __g("L2127 var barMax = YK.length > 5 ? 3 : YK.length > 4 ? 18 : YK.len", function () { barMax = YK.length > 5 ? 3 : YK.length > 4 ? 18 : YK.length > 3 ? 26 : 70; });
  function ybar(v, c) { var w = Math.max(2, Math.abs(v) / maxAbs * barMax); return '<span class="ybar' + (v < 0 ? ' neg' : '') + '"><i style="--c:' + c + ';width:' + w + 'px"></i><span class="num ' + tone(v) + '">' + pct(v, 0) + '</span></span>'; }
  __g("L2129 $(years).className = years + (YK.length > 5 ?  tight :", function () { $('years').className = 'years' + (YK.length > 5 ? ' tight' : '');
  });
  __g("L2130 $(years).innerHTML = <thead><tr><th class=\"l\">Year</th> ", function () { $('years').innerHTML = '<thead><tr><th class="l">Year</th>' + YK.map(function (k) { return '<th class="l y-' + k + (k === DEFK ? ' def' : '') + '">' + YHD(k) + '</th>'; }).join('') + '</tr></thead><tbody>' +
    ys.map(function (y) { return '<tr><td class="l">' + y + '</td>' + YK.map(function (k) { return '<td class="l y-' + k + (k === DEFK ? ' def' : '') + '">' + (D.years[k][y] == null ? '<span class="muted">–</span>' : ybar(D.years[k][y], YC[k])) + '</td>'; }).join('') + '</tr>'; }).join('') + '</tbody>';
  });
  __g("L2132 $(ytd-note).textContent = The shaded first column is the ", function () { $('ytd-note').textContent = 'The shaded first column is the default plan (' + YH[DEFK] + '); the rest are alternatives. ' + ys[ys.length - 1] + ' is year to date (' + fmtDate(D.asOf, { month: 'short', day: 'numeric' }) + ').' +
    (TRK ? ' Backtest with the stocks in the S&P 500 at the time that have price history (56% of members in 2000, 82% in 2010, 90% in 2015, 97% since 2020, from the real daily member lists; most of the rest went bankrupt or were bought out before 2010, which likely flatters the early years), 0.15% a trade' + (TRK.end ? '; after ' + fmtDate(TRK.end, { month: 'short', day: 'numeric', year: 'numeric' }) + ' the lines follow the live scan' : '') + '.' : '');
  });
  __g("L2134 if (TRK) $(growth-sub).innerHTML = The thick line is the ", function () { if (TRK) $('growth-sub').innerHTML = 'The thick line is the default plan, <b>Boost + rotation</b>; the others are alternatives. Backtest from ' + TSINCE + ' with the stocks that were in the S&amp;P 500 at each date and have price history (56% of members in 2000, 82% in 2010, 90% in 2015, 97% since 2020, from the real daily member lists; most of the rest went bankrupt or were bought out before 2010, which likely flatters the early years), news gaps and 0.15% a trade' + (TRK.end ? '; after ' + fmtDate(TRK.end, { month: 'short', day: 'numeric', year: 'numeric' }) + ' the lines follow the live scan' : '') + '. Lines with no such backtest (cushion, calls, monthly mixes) are not shown.';
  });

  // on deck
  __g("L2137 $(deck).innerHTML = D.table.filter(function (r) { return r", function () { $('deck').innerHTML = D.table.filter(function (r) { return r.rank > 5 && r.rank <= 20; }).map(function (r) {
    var tap = r.chart ? ' data-t="' + esc(r.t) + '" tabindex="0" role="button" aria-expanded="false" aria-controls="swpanel2" aria-label="' + esc(r.t) + ': show swing chart"' : '';
    return '<div class="dk' + (held[r.t] ? ' held' : '') + '"' + tap + '><span class="rank">#' + r.rank + '</span><span class="tk2">' + esc(r.t) + (held[r.t] ? ' <span class="tag ndx" title="currently held">HELD</span>' : '') + (r.ndx ? ' <span class="tag ndx">NDX</span>' : '') +
      '</span><span class="val ' + tone(r.score) + '">' + pct(r.score, 0) + '</span><span class="nm2">' + esc(r.n) + '</span><span class="chg">' + delta(r.d1w) + '</span></div>';
  }).join('');
  });
  __g("L2142 $(deck).addEventListener(click, function (e) { var c = e", function () { $('deck').addEventListener('click', function (e) { var c = e.target.closest('.dk[data-t]'); if (c) openSwing(c.getAttribute('data-t'), 'swpanel2'); });
  });
  __g("L2143 $(deck).addEventListener(keydown, function (e) { var c =", function () { $('deck').addEventListener('keydown', function (e) { var c = e.target.closest('.dk[data-t]'); if (c && (e.key === 'Enter' || e.key === ' ')) { e.preventDefault(); openSwing(c.getAttribute('data-t'), 'swpanel2'); } });
  });

  // trades
  __g("L2146 $(trades).innerHTML = D.trades.slice(0, 12).map(function (", function () { $('trades').innerHTML = D.trades.slice(0, 12).map(function (x) {
    return '<li><span class="when">' + fmtDate(x.d, { month: 'short', day: 'numeric', year: '2-digit' }) + '</span><span class="tag ' + x.side + '">' + x.side + '</span><span><b>' + esc(x.t) + '</b> <span class="muted" style="font-size:0.76rem">' + esc(x.n) + '</span></span><span class="num muted">$' + (x.px != null ? x.px.toLocaleString(undefined, { maximumFractionDigits: 2 }) : '–') + '</span></li>';
  }).join('');
  });

  // rank heatmaps: the current top 15 week by week, and the top 30 (+ a few large caps) day by day
  function heatmap(H, p) {
    if (!H || !H.weeks || !H.weeks.length) { $(p).closest('.heatbox').hidden = true; return; }
    var unit = H.unit || 'week', daily = unit === 'day', N = H.tickers.length, n = H.weeks.length;
    var mode = 'rank', cmode = 'size', cap = daily ? 0.05 : 0.12, zcap = 2.5;
    try { mode = localStorage.getItem('nibii-' + p + '-mode') || 'rank'; cmode = localStorage.getItem('nibii-' + p + '-color') || 'size'; } catch (e) {}
    var rankNow = {}; D.table.forEach(function (r) { rankNow[r.t] = r.rank; });
    var extra = {}; (H.extra || []).forEach(function (t) { extra[t] = 1; });
    var core = N - (H.extra || []).length;
    $(p + '-title').textContent = daily ? 'Top ' + core + (H.extra && H.extra.length ? ' + ' + H.extra.length + ' large caps' : '') : 'Top ' + N;
    $(p + '-hint').textContent = daily
      ? 'each trading day the ' + N + ' stocks are ranked by % change: 1 = best · columns sorted by the sum of daily ranks over ' + n + ' days, lowest (most consistent) on the left · + = added by hand (' + (H.extra || []).join(', ') + ') · newest day at the top'
      : 'each week (last close to last close, normally Friday to Friday) the current top ' + N + ' are ranked by % change: 1 = best · columns sorted by the sum of weekly ranks over ' + n + ' weeks, lowest (most consistent) on the left · newest week at the top · darker = bigger move, either in % or against the stock\'s own normal week';
    function lab(d) { return fmtDate(d, { month: 'short', day: 'numeric' }); }
    // each stock's lowest / highest close in the window, for the price-level colors
    var pxlo = {}, pxhi = {};
    H.tickers.forEach(function (t) { H.cells[t].forEach(function (c) { if (c && c[3] != null) { pxlo[t] = Math.min(pxlo[t] == null ? Infinity : pxlo[t], c[3]); pxhi[t] = Math.max(pxhi[t] == null ? -Infinity : pxhi[t], c[3]); } }); });
    function pxpos(t, c) { return c && c[3] != null && pxhi[t] > pxlo[t] ? (c[3] - pxlo[t]) / (pxhi[t] - pxlo[t]) : null; }
    function money(x) { return x == null ? '–' : x >= 1000 ? Math.round(x).toLocaleString() : x >= 100 ? x.toFixed(1) : x.toFixed(2); }
    function shade(cell, t) {
      if (cmode === 'price') {
        var q = pxpos(t, cell);
        if (q == null) return 'background:var(--surface-2);color:var(--muted)';
        var mm = Math.round(12 + Math.abs(q - 0.5) * 2 * 73);
        return 'background:color-mix(in srgb, ' + (q >= 0.5 ? 'var(--accent)' : 'var(--neg)') + ' ' + mm + '%, var(--surface-2));color:' + (mm > 52 ? '#fff' : 'var(--ink)');
      }
      var ch = cell[0], v = cmode === 'norm' ? cell[2] : ch;
      if (v == null) return 'background:var(--surface-2);color:var(--muted)';
      var a = Math.min(1, Math.abs(v) / (cmode === 'norm' ? zcap : cap)), m = Math.round(12 + a * 73);
      var c = ch >= 0 ? 'var(--accent)' : 'var(--neg)';
      return 'background:color-mix(in srgb, ' + c + ' ' + m + '%, var(--surface-2));color:' + (m > 52 ? '#fff' : 'var(--ink)');
    }
    function when(i) {
      return (daily ? '' : 'week ending ') + fmtDate(H.weeks[i], { weekday: daily ? 'short' : undefined, month: 'short', day: 'numeric', year: 'numeric' }) + (H.partial && i === n - 1 ? ' (in progress)' : '');
    }
    function detail(t, i) {
      var c = H.cells[t][i];
      if (!c) return t + ' · ' + when(i) + ' · no price';
      return t + ' · ' + when(i) + (c[3] != null ? ' · close $' + money(c[3]) + (pxpos(t, c) != null ? ' (' + Math.round(pxpos(t, c) * 100) + '% of its ' + n + '-' + unit + ' low–high range)' : '') : '') + ' · ' + (c[0] >= 0 ? '+' : '') + (c[0] * 100).toFixed(1) + '% · rank ' + c[1] + ' of ' + N +
        (c[2] != null ? ' · ' + Math.abs(c[2]).toFixed(1) + '× its normal ' + (daily ? 'daily' : 'weekly') + ' move' : '');
    }
    function udbar(up, dn, title) {
      var tot = up + dn; if (!tot) return '<td class="ud"></td>';
      var pu = up / tot * 100;
      return '<td class="ud" title="' + title + '"><div class="udrow"><div class="udbar" role="img" aria-label="' + title + '"><span class="u" style="width:' + pu.toFixed(1) + '%"></span><span class="d" style="width:' + (100 - pu).toFixed(1) + '%"></span></div>' +
        '<span class="udnum">' + Math.round(pu) + '%</span></div></td>';
    }
    function udcell(i) {
      var up = 0, dn = 0;
      H.tickers.forEach(function (t) { var c = H.cells[t][i]; if (c) { if (c[0] > 0) up++; else dn++; } });
      return udbar(up, dn, up + ' of ' + (up + dn) + ' up, ' + dn + ' down · ' + when(i));
    }
    function draw() {
      document.querySelectorAll('#' + p + '-bar .seg button[data-v]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === mode)); });
      document.querySelectorAll('#' + p + '-bar .seg button[data-c]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-c') === cmode)); });
      $(p + '-scale').textContent = cmode === 'price'
        ? '· red = the stock\'s lowest close in the window, full color = its highest'
        : cmode === 'norm'
        ? '· full color = 2.5× the stock\'s normal ' + unit + ' (its usual ' + (daily ? 'daily swing over the past 3 months' : 'weekly swing over the past year') + ')'
        : '· full color = a ' + (cap * 100) + '% ' + unit;
      var head = '<thead><tr><th class="wk">' + (daily ? 'Day' : 'Week') + '</th>' + H.tickers.map(function (t) {
        var cls = held[t] ? 'held' : extra[t] ? 'extra' : '';
        var tip = held[t] ? t + ' is held now' : rankNow[t] ? t + ' is ranked #' + rankNow[t] + ' now' : t + ' (added by hand)';
        return '<th' + (cls ? ' class="' + cls + '"' : '') + ' title="' + esc(tip) + '">' + esc(t) + (extra[t] ? '+' : '') + '</th>';
      }).join('') + '<th class="ud" title="Share of the ' + N + ' stocks that were up (blue) or down (red) that ' + unit + '; the number is the % up">Up / down</th></tr></thead>';
      var body = '';
      for (var i = n - 1; i >= 0; i--) {
        body += '<tr><td class="wk">' + lab(H.weeks[i]) + (H.partial && i === n - 1 ? '*' : '') + '</td>' + H.tickers.map(function (t) {
          var c = H.cells[t][i];
          if (!c) return '<td class="c" tabindex="0" data-t="' + esc(t) + '" data-i="' + i + '" title="' + esc(detail(t, i)) + '">·</td>';
          var txt = mode === 'rank' ? c[1] : mode === 'price' ? money(c[3]) : (c[0] >= 0 ? '+' : '') + (c[0] * 100).toFixed(daily ? 1 : 0);
          return '<td class="c' + (mode === 'price' ? ' px' : '') + '" tabindex="0" style="' + shade(c, t) + '" data-t="' + esc(t) + '" data-i="' + i + '" title="' + esc(detail(t, i)) + '">' + txt + '</td>';
        }).join('') + udcell(i) + '</tr>';
      }
      var foot = '<tr class="sum"><td class="wk">Rank sum</td>' + H.tickers.map(function (t) { return '<td>' + H.sums[t] + '</td>'; }).join('') + (function () {
          var up = 0, dn = 0; H.tickers.forEach(function (t) { H.cells[t].forEach(function (c) { if (c) { if (c[0] > 0) up++; else dn++; } }); });
          return udbar(up, dn, up + ' of ' + (up + dn) + ' stock-' + unit + 's up over ' + n + ' ' + unit + 's');
        })() + '</tr>' +
        '<tr class="sum"><td class="wk">' + n + (daily ? '-day' : '-wk') + ' %</td>' + H.tickers.map(function (t) { var v = H.total[t]; return '<td class="' + tone(v) + '" title="' + esc(t) + ': ' + (v == null ? 'no price' : pct(v, 1)) + ' over ' + n + ' ' + unit + 's">' + (v == null ? '–' : (v >= 0 ? '+' : '−') + Math.abs(Math.round(v * 100))) + '</td>'; }).join('') + '<td class="ud"></td></tr>';
      $(p).innerHTML = head + '<tbody>' + body + foot + '</tbody>';
      trend();
    }
    function share(i) {
      var up = 0, tot = 0;
      H.tickers.forEach(function (t) { var c = H.cells[t][i]; if (c) { tot++; if (c[0] > 0) up++; } });
      return tot ? up / tot : null;
    }
    var tmode = 'run';
    try { tmode = localStorage.getItem('nibii-' + p + '-trend') || 'run'; } catch (e) {}
    function trend() {
      var box = $(p + '-trend'); if (!box) return;
      var W = Math.max(300, Math.round(box.clientWidth - 20)), Hh = W < 520 ? 140 : 170, L = 40, R = 8, T = 10, B = 22;
      var sh = H.weeks.map(function (_, i) { return share(i); });
      var wide = H.breadth || [];
      function run(a) { var c = 0, out = [0]; a.forEach(function (v) { c += v == null ? 0 : (2 * v - 1) * 100; out.push(c); }); return out; }
      var run1 = run(sh), run2 = wide.length ? run(wide) : null;
      // the running lines have one more point (the start, 0) than there are periods
      var m = tmode === 'run' ? n + 1 : n;
      var x = function (i) { return L + (m > 1 ? i / (m - 1) : 0.5) * (W - L - R); };
      var lo, hi;
      if (tmode === 'run') {
        var all = run1.concat(run2 || []);
        lo = Math.min.apply(null, all.concat([0])); hi = Math.max.apply(null, all.concat([0]));
        var pad = Math.max(10, (hi - lo) * 0.08); lo -= pad; hi += pad;
      } else { lo = 0; hi = 1; }
      var y = function (v) { return T + (hi - v) / (hi - lo) * (Hh - T - B); };
      function path(a) { return a.map(function (v, i) { return v == null ? '' : (i && a[i - 1] != null ? 'L' : 'M') + x(i).toFixed(1) + ' ' + y(v).toFixed(1); }).join(''); }
      var g = '';
      var ticks = tmode === 'run' ? (function () {
        var span = hi - lo, st = [25, 50, 100, 200, 250, 500, 1000].find(function (q) { return span / q <= 5; }) || 2000, out = [];
        for (var v = Math.ceil(lo / st) * st; v <= hi; v += st) out.push(v); return out;
      })() : [0, 0.5, 1];
      ticks.forEach(function (v) {
        var mid = tmode === 'run' ? v === 0 : v === 0.5;
        g += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + y(v).toFixed(1) + '" y2="' + y(v).toFixed(1) + '" stroke="var(--' + (mid ? 'muted' : 'grid') + ')" ' + (mid ? 'stroke-dasharray="4 3"' : '') + '/>' +
          '<text class="t" x="' + (L - 6) + '" y="' + (y(v) + 4).toFixed(1) + '" text-anchor="end">' + (tmode === 'run' ? (v > 0 ? '+' : '') + v : Math.round(v * 100) + '%') + '</text>';
      });
      var dates = tmode === 'run' ? [null].concat(H.weeks) : H.weeks;
      var step = Math.max(1, Math.ceil(m / Math.max(3, Math.floor(W / 90)))), xl = '';
      for (var i = m - 1; i >= 1; i -= step) xl += '<text class="t" x="' + x(i).toFixed(1) + '" y="' + (Hh - 6) + '" text-anchor="' + (i === m - 1 ? 'end' : 'middle') + '">' + lab(dates[i]) + '</text>';
      var areas = '', lines;
      if (tmode === 'run') {
        areas = '<path d="' + path(run1) + 'L' + x(m - 1).toFixed(1) + ' ' + y(0).toFixed(1) + 'L' + x(0).toFixed(1) + ' ' + y(0).toFixed(1) + 'Z" fill="var(--accent)" fill-opacity="0.14"/>';
        lines = (run2 ? '<path d="' + path(run2) + '" fill="none" stroke="var(--gold)" stroke-width="2"/>' : '') + '<path d="' + path(run1) + '" fill="none" stroke="var(--accent)" stroke-width="2.4"/>';
      } else {
        var top = path(sh);
        areas = '<path d="' + top + 'L' + x(n - 1).toFixed(1) + ' ' + y(1) + 'L' + x(0).toFixed(1) + ' ' + y(1) + 'Z" fill="var(--neg)" fill-opacity="0.16"/>' +
          '<path d="' + top + 'L' + x(n - 1).toFixed(1) + ' ' + y(0) + 'L' + x(0).toFixed(1) + ' ' + y(0) + 'Z" fill="var(--accent)" fill-opacity="0.2"/>';
        lines = (wide.length ? '<path d="' + path(wide) + '" fill="none" stroke="var(--gold)" stroke-width="2"/>' : '') + '<path d="' + top + '" fill="none" stroke="var(--accent)" stroke-width="2.4"/>';
      }
      var hit = '', w = (W - L - R) / Math.max(1, m - 1);
      for (var j = 0; j < m; j++) hit += '<rect x="' + (x(j) - w / 2).toFixed(1) + '" y="' + T + '" width="' + w.toFixed(1) + '" height="' + (Hh - T - B) + '" fill="transparent" data-i="' + j + '"/>';
      var gridName = daily ? 'these ' + N : 'the top ' + N;
      box.innerHTML = '<div class="cap"><span class="seg" role="group" aria-label="Chart">' +
        '<button type="button" data-tm="run" aria-pressed="' + (tmode === 'run') + '">Running total</button><button type="button" data-tm="share" aria-pressed="' + (tmode === 'share') + '">Share up each ' + unit + '</button></span>' +
        '<span><i style="background:var(--accent)"></i>' + gridName + '</span>' + (wide.length ? '<span><i style="background:var(--gold)"></i>all ' + H.breadthN + ' stocks tracked</span>' : '') +
        '<span id="' + p + '-tv">' + (tmode === 'run' ? 'adds % up minus % down each ' + unit + ': rising = more stocks going up than down' : '') + '</span></div>' +
        '<svg viewBox="0 0 ' + W + ' ' + Hh + '" role="img" aria-label="' + (tmode === 'run' ? 'Running total of % up minus % down' : 'Share of stocks up') + ' each ' + unit + ', last ' + n + ' ' + unit + 's">' +
        areas + g + lines + xl + hit + '</svg>';
      box.querySelector('.seg').addEventListener('click', function (e) {
        var bt = e.target.closest('button[data-tm]'); if (!bt) return; tmode = bt.getAttribute('data-tm');
        try { localStorage.setItem('nibii-' + p + '-trend', tmode); } catch (x2) {}
        trend();
      });
      function tip(e) {
        var r = e.target.closest('rect[data-i]'); if (!r) return; var i = +r.getAttribute('data-i');
        var txt;
        if (tmode === 'run') {
          if (i === 0) txt = 'start of the window: 0';
          else txt = lab(dates[i]) + ': ' + gridName + ' ' + (run1[i] > 0 ? '+' : '') + Math.round(run1[i]) + ' (' + Math.round(sh[i - 1] * 100) + '% up that ' + unit + ')' +
            (run2 ? ' · all stocks ' + (run2[i] > 0 ? '+' : '') + Math.round(run2[i]) + ' (' + Math.round(wide[i - 1] * 100) + '% up)' : '');
        } else {
          txt = lab(dates[i]) + ': ' + gridName + ' ' + Math.round(sh[i] * 100) + '% up' + (wide.length ? ' · all stocks ' + Math.round(wide[i] * 100) + '% up' : '');
        }
        $(p + '-tv').textContent = txt;
      }
      var svg = box.querySelector('svg');
      svg.addEventListener('mouseover', tip); svg.addEventListener('click', tip);
    }
    var rz; window.addEventListener('resize', function () { clearTimeout(rz); rz = setTimeout(trend, 150); });
    function show(e) { var c = e.target.closest('td.c'); if (c) $(p + '-note').textContent = detail(c.getAttribute('data-t'), +c.getAttribute('data-i')); }
    $(p).addEventListener('mouseover', show);
    $(p).addEventListener('click', show);
    $(p).addEventListener('focusin', show);
    $(p + '-bar').addEventListener('click', function (e) {
      var b = e.target.closest('button[data-v], button[data-c]'); if (!b) return;
      if (b.hasAttribute('data-v')) {
        mode = b.getAttribute('data-v');
        if (mode === 'price') cmode = 'price';                 // price view: color by price level
        else if (cmode === 'price') cmode = 'size';
        try { localStorage.setItem('nibii-' + p + '-mode', mode); localStorage.setItem('nibii-' + p + '-color', cmode); } catch (x) {}
      }
      else { cmode = b.getAttribute('data-c'); try { localStorage.setItem('nibii-' + p + '-color', cmode); } catch (x) {} }
      draw();
    });
    draw();
    if (H.partial) $(p + '-note').textContent = '* this ' + unit + ' is still in progress. Hover or tap a cell for details.';
  }
  __g("L2328 heatmap(D.heat, heat);", function () { heatmap(D.heat, 'heat');
  });
  __g("L2329 heatmap(D.dheat, dheat);", function () { heatmap(D.dheat, 'dheat');
  });

  // 3D price-volume chart: x = trading day, y = close, z = volume; Plotly is loaded only when the section comes into view
  __g("L2332 (function () { var PV = D.pv3d, box = $(pv); if (!box) ret", function () { (function () {
    var PV = D.pv3d, box = $('pv');
    if (!box) return;
    if (!PV || !PV.tickers || !PV.tickers.length) { box.hidden = true; box.previousElementSibling.hidden = true; return; }
    var plot = $('pv-plot'), wait = $('pv-wait'), ticker = PV.tickers[0].t, view = '3d', shape = 'poles', spinning = false, spinT = null, loaded = false;
    try { var s0 = localStorage.getItem('nibii-pv-t'); if (s0 && PV.tickers.some(function (x) { return x.t === s0; })) ticker = s0;
          var s1 = localStorage.getItem('nibii-pv-shape'); if (s1 === 'wall' || s1 === 'poles') shape = s1; } catch (e) {}
    var CAMS = {
      '3d': { eye: { x: -0.95, y: -2.15, z: 0.9 }, up: { x: 0, y: 0, z: 1 }, center: { x: 0, y: 0, z: -0.12 }, projection: { type: 'perspective' } },
      top: { eye: { x: 0, y: 0, z: 2.4 }, up: { x: 0, y: 1, z: 0 }, center: { x: 0, y: 0, z: 0 }, projection: { type: 'orthographic' } },
      front: { eye: { x: 0, y: -2.4, z: 0 }, up: { x: 0, y: 0, z: 1 }, center: { x: 0, y: 0, z: 0 }, projection: { type: 'orthographic' } },
      side: { eye: { x: 2.4, y: 0, z: 0 }, up: { x: 0, y: 0, z: 1 }, center: { x: 0, y: 0, z: 0 }, projection: { type: 'orthographic' } } };
    var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
    function narrow() { return plot.clientWidth < 600; }
    function cam(v) { var c = JSON.parse(JSON.stringify(CAMS[v])); if (v === '3d' && narrow()) c.eye = { x: c.eye.x * 1.45, y: c.eye.y * 1.45, z: c.eye.z * 1.3 }; return c; }
    function tok(n) { return getComputedStyle(document.documentElement).getPropertyValue(n).trim(); }
    function fd(s) { return fmtDate(s, { month: 'short', day: 'numeric', year: 'numeric' }); }
    function pc(v) { return (v >= 0 ? '+' : '') + (v * 100).toFixed(1) + '%'; }
    function cur() { return PV.tickers.filter(function (x) { return x.t === ticker; })[0]; }
    // ticker buttons: top 10 in rank order (gold edge = held now), then the reference tickers
    PV.tickers.forEach(function (x) {
      var b = document.createElement('button'); b.type = 'button'; b.className = 'tk' + (x.held ? ' held' : '');
      b.textContent = x.t; b.setAttribute('data-t', x.t); b.title = x.n + (x.rank ? ' · rank ' + x.rank : '') + (x.held ? ' · held now' : '');
      if (x.rank) { var r = document.createElement('sup'); r.textContent = x.rank; b.appendChild(r); }
      b.addEventListener('click', function () { ticker = x.t; try { localStorage.setItem('nibii-pv-t', ticker); } catch (e) {} mark(); draw(); });
      $(x.rank ? 'pv-top' : 'pv-oth').appendChild(b);
    });
    function mark() {
      box.querySelectorAll('button.tk').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-t') === ticker)); });
      box.querySelectorAll('#pv-shape button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-shape') === shape)); });
      box.querySelectorAll('#pv-views button[data-view]').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-view') === view)); });
    }
    function rows() {
      var X = cur(), out = [];
      for (var i = 1; i < PV.days.length; i++) {
        var c = X.close[i], p = X.close[i - 1], v = X.vol[i];
        if (c == null || v == null) continue;
        out.push({ d: PV.days[i], c: c, v: v / 1e6, ch: p ? c / p - 1 : 0 });
      }
      return out;
    }
    function stats(S) {
      var X = cur(), first = null; for (var i = 0; i < X.close.length; i++) if (X.close[i] != null) { first = X.close[i]; break; }
      if (!S.length) { $('pv-stats').innerHTML = ''; return; }
      var last = S[S.length - 1], chg = last.c / first - 1, avg = S.reduce(function (a, r) { return a + r.v; }, 0) / S.length;
      var big = S.reduce(function (a, r) { return r.v > a.v ? r : a; }, S[0]), up = S.filter(function (r) { return r.ch >= 0; }), dn = S.filter(function (r) { return r.ch < 0; });
      function mean(a) { return a.reduce(function (s, r) { return s + r.v; }, 0) / (a.length || 1); }
      var it = [['Last close', '$' + last.c.toFixed(2), fd(last.d)],
        ['6-month change', '<span class="' + (chg >= 0 ? 'pos' : 'neg') + '">' + pc(chg) + '</span>', 'from $' + first.toFixed(2)],
        ['Average volume', avg.toFixed(1) + 'M', 'shares a day'],
        ['Heaviest day', big.v.toFixed(1) + 'M', fd(big.d) + ' · <span class="' + (big.ch >= 0 ? 'pos' : 'neg') + '">' + pc(big.ch) + '</span> · ' + (big.v / avg).toFixed(1) + '× average'],
        ['Up / down days', up.length + ' / ' + dn.length, 'avg volume ' + mean(up).toFixed(1) + 'M vs ' + mean(dn).toFixed(1) + 'M']];
      $('pv-stats').innerHTML = it.map(function (x) { return '<div class="pv-stat"><div class="k">' + x[0] + '</div><div class="v">' + x[1] + '</div><div class="s">' + x[2] + '</div></div>'; }).join('');
    }
    function traces(S) {
      var up = tok('--pos'), dn = tok('--neg'), fl = tok('--muted'), X = S.map(function (r, n) { return n; });   // day number (big timestamps break WebGL precision)
      var Y = S.map(function (r) { return r.c; }), Z = S.map(function (r) { return r.v; });
      var out = [{ type: 'scatter3d', mode: 'lines', x: X, y: Y, z: S.map(function () { return 0; }), line: { color: fl, width: 5 }, hoverinfo: 'skip' }];
      if (shape === 'wall') {
        var vx = [], vy = [], vz = [], fi = [], fj = [], fk = [], fc = [];
        S.forEach(function (r, n) { vx.push(n, n); vy.push(r.c, r.c); vz.push(0, r.v); });
        for (var n = 0; n + 1 < S.length; n++) { var b0 = 2 * n, col = S[n + 1].ch >= 0 ? up : dn; fi.push(b0, b0); fj.push(b0 + 1, b0 + 3); fk.push(b0 + 3, b0 + 2); fc.push(col, col); }
        out.push({ type: 'mesh3d', x: vx, y: vy, z: vz, i: fi, j: fj, k: fk, facecolor: fc, flatshading: true,
          lighting: { ambient: 0.85, diffuse: 0.35, specular: 0.05, roughness: 0.9, fresnel: 0.05 }, hoverinfo: 'skip', showscale: false });
        out.push({ type: 'scatter3d', mode: 'lines', x: X, y: Y, z: Z, line: { color: tok('--ink-2'), width: 2 }, hoverinfo: 'skip' });
      } else {
        [[function (r) { return r.ch >= 0; }, up], [function (r) { return r.ch < 0; }, dn]].forEach(function (g) {
          var x = [], y = [], z = [];
          S.forEach(function (r, n) { if (g[0](r)) { x.push(n, n, null); y.push(r.c, r.c, null); z.push(0, r.v, null); } });
          out.push({ type: 'scatter3d', mode: 'lines', x: x, y: y, z: z, line: { color: g[1], width: 4 }, hoverinfo: 'skip', connectgaps: false });
        });
      }
      out.push({ type: 'scatter3d', mode: 'markers', x: X, y: Y, z: Z, marker: { size: shape === 'wall' ? 2.4 : 3.2, color: S.map(function (r) { return r.ch >= 0 ? up : dn; }), line: { width: 0 } },
        text: S.map(function (r) { return fd(r.d) + '<br>close $' + r.c.toFixed(2) + ' (' + pc(r.ch) + ')<br>volume ' + r.v.toFixed(1) + 'M'; }), hovertemplate: '%{text}<extra></extra>' });
      return out;
    }
    function axis(title, extra) {
      var ink = tok('--ink-2'), grid = tok('--hairline');
      return Object.assign({ title: { text: title, font: { size: 12, color: ink } }, color: ink, gridcolor: grid, zerolinecolor: grid, showbackground: true,
        backgroundcolor: tok('--surface'), tickfont: { size: 10, color: tok('--muted') }, showspikes: false }, extra || {});
    }
    function layout(S) {
      var tv = [], tt = [];
      S.forEach(function (r, n) { if (n > 0 && r.d.slice(5, 7) !== S[n - 1].d.slice(5, 7)) { tv.push(n); tt.push(MON[+r.d.slice(5, 7) - 1]); } });
      return { paper_bgcolor: tok('--surface-2'), plot_bgcolor: tok('--surface-2'), margin: { l: 0, r: 0, t: 0, b: 0 }, showlegend: false,
        font: { color: tok('--ink-2') },
        hoverlabel: { bgcolor: tok('--surface'), bordercolor: tok('--hairline'), font: { color: tok('--ink'), size: 12 } },
        scene: { xaxis: axis('Time', { tickmode: 'array', tickvals: tv, ticktext: tt, range: [-1, S.length] }), yaxis: axis('Price ($)', { tickprefix: '$' }),
          zaxis: axis('Volume (M)', { rangemode: 'tozero' }),
          aspectmode: 'manual', aspectratio: narrow() ? { x: 1.35, y: 0.9, z: 0.8 } : { x: 2.1, y: 1, z: 0.85 }, camera: cam(view), dragmode: 'turntable' } };
    }
    function draw() {
      var S = rows(); stats(S);
      if (flat) { flat.draw(S); return; }
      if (!loaded) return;
      Plotly.react(plot, traces(S), layout(S), { responsive: true, displaylogo: false, modeBarButtonsToRemove: ['toImage', 'resetCameraLastSave3d'] });
    }
    // The backup drawing on a plain canvas, for a browser whose 3D graphics (WebGL) are off, or stop midway: Plotly then
    // shows an empty box (the owner's screenshot, Dec 24, 2026). Same days, poles or wall, views, drag, zoom and hover.
    var flat = null;
    function hasGL() {
      try { var c = document.createElement('canvas'), g = c.getContext('webgl') || c.getContext('experimental-webgl'); if (!g) return false;
        var x = g.getExtension('WEBGL_lose_context'); if (x) x.loseContext(); return true; } catch (e) { return false; }
    }
    function goFlat() {
      if (flat) return;
      stopSpin();
      if (window.Plotly && plot._fullLayout) { try { Plotly.purge(plot); } catch (e) {} }
      plot.innerHTML = ''; wait.hidden = true; flat = makeFlat(); draw();
      box.querySelector('.pv-hint').textContent = 'Drag to rotate · scroll or pinch to zoom · hover a point for the day · simple drawing: 3D graphics are off in this browser';
    }
    function makeFlat() {
      var cv = document.createElement('canvas'), tip = document.createElement('div'), S = [], az, el, zoom = 1, pts = [], hot = -1, ptrs = {}, pinch = 0;
      cv.style.cssText = 'display:block;width:100%;height:100%;touch-action:pan-y;cursor:grab';
      tip.style.cssText = 'position:absolute;display:none;pointer-events:none;padding:5px 8px;border-radius:6px;font-size:12px;line-height:1.4;white-space:nowrap;background:var(--surface);color:var(--ink);border:1px solid var(--hairline)';
      plot.appendChild(cv); plot.parentNode.appendChild(tip);
      function aim(v) { var e = CAMS[v].eye; zoom = 1; az = v === 'top' ? -Math.PI / 2 : Math.atan2(e.y, e.x); el = Math.atan2(e.z, Math.hypot(e.x, e.y)); }
      function step(span, n) { var s = span / n, m = Math.pow(10, Math.floor(Math.log10(s))), q = s / m; return m * (q > 5 ? 10 : q > 2 ? 5 : q > 1 ? 2 : 1); }
      function paint() {
        var W = plot.clientWidth, H = plot.clientHeight, dpr = window.devicePixelRatio || 1; pts = [];
        if (!W || !H) return;
        cv.width = W * dpr; cv.height = H * dpr;
        var g = cv.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, W, H);
        if (!S.length) return;
        var up = tok('--pos'), dn = tok('--neg'), mut = tok('--muted'), ink = tok('--ink-2'), grid = tok('--hairline');
        var cs = S.map(function (r) { return r.c; }), lo = Math.min.apply(null, cs), hi = Math.max.apply(null, cs), pad = (hi - lo || hi || 1) * 0.05; lo -= pad; hi += pad;
        var top = Math.max.apply(null, S.map(function (r) { return r.v; })) * 1.05 || 1, N = S.length, A = narrow() ? [1.35, 0.9, 0.8] : [2.1, 1, 0.85];
        var ca = Math.cos(az), sa = Math.sin(az), ce = Math.cos(el), se = Math.sin(el);
        function raw(x, y, z) { x *= A[0]; y *= A[1]; z *= A[2]; return [-sa * x + ca * y, ce * z - se * (ca * x + sa * y), ce * (ca * x + sa * y) + se * z]; }   // right, up, nearness; x y z in -0.5..0.5
        var bx = [1e9, -1e9, 1e9, -1e9];
        [-0.5, 0.5].forEach(function (x) { [-0.5, 0.5].forEach(function (y) { [-0.5, 0.5].forEach(function (z) { var q = raw(x, y, z);
          bx = [Math.min(bx[0], q[0]), Math.max(bx[1], q[0]), Math.min(bx[2], q[1]), Math.max(bx[3], q[1])]; }); }); });
        var k = Math.min((W - (narrow() ? 76 : 110)) / (bx[1] - bx[0]), (H - 100) / (bx[3] - bx[2])) * zoom, ox = W / 2 - k * (bx[0] + bx[1]) / 2, oy = H / 2 - 8 + k * (bx[2] + bx[3]) / 2;
        function P(x, y, z) { var q = raw(x, y, z); return [ox + k * q[0], oy - k * q[1], q[2]]; }
        function fx(n) { return (n + 1) / (N + 1) - 0.5; } function fy(c) { return (c - lo) / (hi - lo) - 0.5; } function fz(v) { return v / top - 0.5; }
        function line(a, b, col, w) { g.strokeStyle = col; g.lineWidth = w; g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]); g.stroke(); }
        // the floor and the two far walls with their grid, then the labels along the near edges
        var wx = ca > 0 ? -0.5 : 0.5, wy = sa > 0 ? -0.5 : 0.5, nx = -wx, ny = -wy, mid = P(0, 0, 0);
        [[[-0.5, -0.5, -0.5], [0.5, -0.5, -0.5], [0.5, 0.5, -0.5], [-0.5, 0.5, -0.5]], [[wx, -0.5, -0.5], [wx, 0.5, -0.5], [wx, 0.5, 0.5], [wx, -0.5, 0.5]],
          [[-0.5, wy, -0.5], [0.5, wy, -0.5], [0.5, wy, 0.5], [-0.5, wy, 0.5]]].forEach(function (f) {
          g.beginPath(); f.forEach(function (c, i) { var q = P(c[0], c[1], c[2]); if (i) g.lineTo(q[0], q[1]); else g.moveTo(q[0], q[1]); }); g.closePath();
          g.fillStyle = tok('--surface'); g.fill(); g.strokeStyle = grid; g.lineWidth = 1; g.stroke(); });
        g.font = '10px sans-serif'; g.textBaseline = 'middle';
        function label(q, s, col) { var dx = q[0] - mid[0], dy = q[1] - mid[1], l = Math.hypot(dx, dy) || 1; g.fillStyle = col || mut; g.textAlign = dx / l < -0.35 ? 'right' : dx / l > 0.35 ? 'left' : 'center';
          g.fillText(s, q[0] + 9 * dx / l, q[1] + 11 * dy / l); }
        var flatOn = Math.abs(ce) < 0.05, seeX = Math.abs(sa) > 0.08 || !flatOn && se > 0.08, seeY = Math.abs(ca) > 0.08 || se > 0.08;
        S.forEach(function (r, n) { if (!n || r.d.slice(5, 7) === S[n - 1].d.slice(5, 7)) return; var x = fx(n);
          line(P(x, -0.5, -0.5), P(x, 0.5, -0.5), grid, 1); line(P(x, wy, -0.5), P(x, wy, 0.5), grid, 1); if (seeX) label(P(x, ny, -0.5), MON[+r.d.slice(5, 7) - 1]); });
        var st = step(hi - lo, 5), v; for (v = Math.ceil(lo / st) * st; v <= hi; v += st) { var y = fy(v);
          line(P(-0.5, y, -0.5), P(0.5, y, -0.5), grid, 1); line(P(wx, y, -0.5), P(wx, y, 0.5), grid, 1); if (seeY) label(P(nx, y, -0.5), '$' + +v.toFixed(2)); }
        st = step(top, 4); if (!flatOn) for (v = 0; v <= top; v += st) { var z = fz(v);
          line(P(wx, -0.5, z), P(wx, 0.5, z), grid, 1); line(P(-0.5, wy, z), P(0.5, wy, z), grid, 1); if (v) label(ca * sa > 0 ? P(nx, wy, z) : P(wx, ny, z), +v.toFixed(1) + 'M'); }
        var fl = S.map(function (r, n) { return P(fx(n), fy(r.c), -0.5); }), tp = S.map(function (r, n) { return P(fx(n), fy(r.c), fz(r.v)); });
        g.lineJoin = g.lineCap = 'round';
        for (var i = 1; i < N; i++) line(fl[i - 1], fl[i], mut, 2.5);
        S.map(function (r, n) { return n; }).sort(function (a, b) { return fl[a][2] - fl[b][2]; }).forEach(function (n) {   // far days first
          var col = S[n].ch >= 0 ? up : dn;
          if (shape !== 'wall') line(fl[n], tp[n], col, 2);
          else if (n) { g.globalAlpha = 0.8; g.fillStyle = col; g.beginPath(); g.moveTo(fl[n - 1][0], fl[n - 1][1]); g.lineTo(tp[n - 1][0], tp[n - 1][1]); g.lineTo(tp[n][0], tp[n][1]); g.lineTo(fl[n][0], fl[n][1]); g.closePath(); g.fill(); g.globalAlpha = 1; line(tp[n - 1], tp[n], ink, 1); }
          g.fillStyle = col; g.beginPath(); g.arc(tp[n][0], tp[n][1], n === hot ? 5 : shape === 'wall' ? 1.6 : 2.6, 0, 7); g.fill(); });
        pts = tp;
      }
      function hover(e) {
        var b = cv.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top, best = 16, h = -1;
        pts.forEach(function (q, n) { var d = Math.hypot(q[0] - x, q[1] - y); if (d < best) { best = d; h = n; } });
        if (h !== hot) { hot = h; paint(); }
        tip.style.display = h < 0 ? 'none' : 'block'; if (h < 0) return;
        var r = S[h]; tip.innerHTML = fd(r.d) + '<br>close $' + r.c.toFixed(2) + ' (' + pc(r.ch) + ')<br>volume ' + r.v.toFixed(1) + 'M';
        tip.style.left = Math.max(0, Math.min(b.width - tip.offsetWidth - 4, pts[h][0] + 12)) + 'px'; tip.style.top = Math.max(0, pts[h][1] - tip.offsetHeight - 8) + 'px';
      }
      function zoomBy(f) { zoom = Math.max(0.5, Math.min(6, zoom * f)); tip.style.display = 'none'; paint(); }
      function gap() { var q = Object.keys(ptrs).map(function (i) { return ptrs[i]; }); return q.length === 2 ? Math.hypot(q[0][0] - q[1][0], q[0][1] - q[1][1]) : 0; }
      cv.addEventListener('pointerdown', function (e) { ptrs[e.pointerId] = [e.clientX, e.clientY]; pinch = gap(); try { cv.setPointerCapture(e.pointerId); } catch (x) {} hover(e); });
      cv.addEventListener('pointermove', function (e) {
        var o = ptrs[e.pointerId]; if (!o) { hover(e); return; }
        ptrs[e.pointerId] = [e.clientX, e.clientY];
        if (pinch) { var d = gap(); if (d) { zoomBy(d / pinch); pinch = d; } return; }
        if (e.clientX === o[0] && e.clientY === o[1]) return;
        tip.style.display = 'none'; hot = -1; az -= (e.clientX - o[0]) * 0.008; el = Math.max(0, Math.min(Math.PI / 2, el + (e.clientY - o[1]) * 0.008)); paint(); });
      ['pointerup', 'pointercancel'].forEach(function (k) { cv.addEventListener(k, function (e) { delete ptrs[e.pointerId]; pinch = 0; }); });
      cv.addEventListener('pointerleave', function () { tip.style.display = 'none'; if (hot >= 0) { hot = -1; paint(); } });
      cv.addEventListener('wheel', function (e) { e.preventDefault(); zoomBy(Math.exp(-e.deltaY * 0.0012)); }, { passive: false });
      if (window.ResizeObserver) new ResizeObserver(paint).observe(plot); else window.addEventListener('resize', paint);
      aim(view);
      return { draw: function (s) { S = s; hot = -1; tip.style.display = 'none'; paint(); }, view: function (v) { aim(v); hot = -1; tip.style.display = 'none'; paint(); }, turn: function (d) { az += d; paint(); } };
    }
    // the browser dropped the 3D graphics after the chart was drawn (a driver reset, too many 3D tabs): draw it the plain way
    plot.addEventListener('webglcontextlost', function (e) { if (loaded && plot.contains(e.target)) setTimeout(function () { if (plot.contains(e.target)) goFlat(); }, 0); }, true);
    function setView(v) {
      view = v; stopSpin(); mark();
      if (flat) { flat.view(v); return; }
      if (!loaded) return;
      var p0 = plot._fullLayout && plot._fullLayout.scene ? plot._fullLayout.scene.camera.projection.type : 'perspective';
      if (p0 !== CAMS[v].projection.type) { Plotly.purge(plot); draw(); }   // the wall (mesh) needs a fresh scene when the camera type changes
      else Plotly.relayout(plot, { 'scene.camera': cam(v) });
    }
    box.querySelectorAll('#pv-views button[data-view]').forEach(function (b) { b.addEventListener('click', function () { setView(b.getAttribute('data-view')); }); });
    box.querySelectorAll('#pv-shape button').forEach(function (b) { b.addEventListener('click', function () {
      shape = b.getAttribute('data-shape'); try { localStorage.setItem('nibii-pv-shape', shape); } catch (e) {} mark();
      if (flat) { draw(); return; }
      if (loaded) { var c = plot._fullLayout.scene.camera; draw(); Plotly.relayout(plot, { 'scene.camera': c }); } }); });
    var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    function stopSpin() { spinning = false; clearInterval(spinT); $('pv-spin').setAttribute('aria-pressed', 'false'); }
    $('pv-spin').addEventListener('click', function () {
      if (spinning || !loaded && !flat) { stopSpin(); return; }
      if (view !== '3d') setView('3d');
      spinning = true; this.setAttribute('aria-pressed', 'true');
      if (flat) { spinT = setInterval(function () { flat.turn(reduce ? 0.02 : 0.012); }, reduce ? 120 : 40); return; }
      var e = plot._fullLayout.scene.camera.eye, r = Math.sqrt(e.x * e.x + e.y * e.y), a = Math.atan2(e.y, e.x);
      spinT = setInterval(function () { a += reduce ? 0.02 : 0.012; Plotly.relayout(plot, { 'scene.camera.eye': { x: r * Math.cos(a), y: r * Math.sin(a), z: e.z } }); }, reduce ? 120 : 40);
    });
    plot.addEventListener('pointerdown', function () { if (spinning) stopSpin(); });
    new MutationObserver(function () { if (flat) draw(); else if (loaded) { Plotly.purge(plot); draw(); } }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-mtl-theme'] });
    mark(); stats(rows());
    function load() {
      if (loaded || load.started) return; load.started = true;
      if (!hasGL()) { goFlat(); return; }
      var sc = document.createElement('script'); sc.src = 'https://cdn.jsdelivr.net/npm/plotly.js-dist-min@2.35.2/plotly.min.js';
      sc.onload = function () { loaded = true; wait.hidden = true; draw(); if (plot.querySelector('.no-webgl')) goFlat(); };
      sc.onerror = function () { wait.textContent = 'The 3D chart library did not load. Check the connection and reload the page.'; load.started = false; };
      document.head.appendChild(sc);
    }
    if ('IntersectionObserver' in window) {
      var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); load(); } }, { rootMargin: '400px' });
      io.observe(box);
    } else load();
  })();
  });

  // the weekly grid's top 15 as lines on one chart: daily closes (~6 months), or the grid's weekly closes
  // when the scan predates the daily ones; the stocks held now get a colour, the rest stay grey
  __g("L2466 (function () { var HT = D.heat, box = $(heat-ov); if (!box", function () { (function () {
    var HT = D.heat, box = $('heat-ov');
    if (!box || !window.mtlOverlay || !HT || !HT.tickers || !HT.tickers.length) { if (box) box.hidden = true; return; }
    var nm = {}; D.table.forEach(function (r) { nm[r.t] = r.n; });
    var assets = HT.tickers.map(function (t) { return [t, nm[t] || t]; }), HD = HT.daily, data;
    if (HD && HD.days && HD.days.length > 1) data = { days: HD.days, assets: assets, closes: HD.closes };
    else {
      var cl = {}; HT.tickers.forEach(function (t) { cl[t] = HT.cells[t].map(function (c) { return c && c[3] != null ? c[3] : null; }); });
      data = { days: HT.weeks, assets: assets, closes: cl };
    }
    var hl = D.holdings.map(function (h) { return h.t; }).filter(function (t) { return HT.tickers.indexOf(t) >= 0; });
    mtlOverlay(box, { title: 'Top ' + HT.tickers.length + ' on one chart', key: 'nibii-heat-ov', step: HD ? 'daily' : 'weekly', highlight: hl,
      note: (hl.length ? 'Coloured = held now (' + hl.join(', ') + '); grey = the rest of the top ' + HT.tickers.length + '. ' : '') +
            'Hover a name in the legend to bring its line forward; click it to hide the line.' }).set(data);
  })();
  });

  // table
  var T = { q: '', sec: '', sort: 'rank', dir: 1, all: false };
  __g("L2484 D.table.forEach(function (r) { r.revEps = r.rev && r.rev.eps", function () { D.table.forEach(function (r) { r.revEps = r.rev && r.rev.eps90 != null ? r.rev.eps90 : null; });
  });
  var secs = {}; __g("L2485 D.table.forEach(function (r) { if (r.sec) secs[r.sec] = 1; }", function () { D.table.forEach(function (r) { if (r.sec) secs[r.sec] = 1; });
  });
  __g("L2486 Object.keys(secs).sort().forEach(function (s) { var o = docu", function () { Object.keys(secs).sort().forEach(function (s) { var o = document.createElement('option'); o.value = s; o.textContent = s; $('sector').appendChild(o); });
  });
  function renderTable() {
    var q = T.q.trim().toLowerCase();
    var list = D.table.filter(function (r) { return (!T.sec || r.sec === T.sec) && (!q || r.t.toLowerCase().indexOf(q) >= 0 || r.n.toLowerCase().indexOf(q) >= 0); });
    list.sort(function (a, b) { var x = a[T.sort], y = b[T.sort]; if (x == null) return 1; if (y == null) return -1; return (x > y ? 1 : x < y ? -1 : 0) * T.dir; });
    var shown = T.all || q || T.sec ? list : list.slice(0, 30);
    $('count').textContent = list.length + ' of ' + D.table.length;
    $('more').hidden = shown.length === list.length;
    $('rows').innerHTML = shown.map(function (r) {
      return '<tr' + (held[r.t] ? ' class="held"' : '') + '><td class="num">' + r.rank + '</td><td class="l"><b>' + esc(r.t) + '</b>' + (r.ndx ? ' <span class="tag ndx">NDX</span>' : '') + '<span class="sub">' + esc(r.n) + '</span></td>' +
        '<td class="l hide-sm">' + esc(r.sec) + '</td><td class="num ' + tone(r.score) + '">' + pct(r.score, 0) + '</td><td class="num">' + pct(r.vsSpy, 0) + '</td>' +
        '<td class="num hide-sm ' + tone(r.r1m) + '">' + pct(r.r1m) + '</td><td class="num hide-sm ' + tone(r.r12m) + '">' + pct(r.r12m, 0) + '</td>' +
        '<td class="num">' + delta(r.d1w) + '</td><td class="num hide-sm">' + delta(r.d4w) + '</td><td class="num hide-sm">' + pct(r.offHigh) + '</td><td class="num">' + revCell(r.rev) + '</td><td>' + trend(r.trend) + '</td></tr>';
    }).join('') || '<tr><td colspan="12" class="l muted">No stocks match.</td></tr>';
    document.querySelectorAll('th button[data-sort]').forEach(function (b) { if (b.getAttribute('data-sort') === T.sort) b.setAttribute('data-dir', T.dir > 0 ? '↑' : '↓'); else b.removeAttribute('data-dir'); });
  }
  __g("L2502 $(q).oninput = function (e) { T.q = e.target.value; render", function () { $('q').oninput = function (e) { T.q = e.target.value; renderTable(); };
  });
  __g("L2503 $(sector).onchange = function (e) { T.sec = e.target.value", function () { $('sector').onchange = function (e) { T.sec = e.target.value; renderTable(); };
  });
  __g("L2504 $(more).onclick = function () { T.all = true; renderTable(", function () { $('more').onclick = function () { T.all = true; renderTable(); };
  });
  __g("L2505 document.querySelector(thead).onclick = function (e) { var", function () { document.querySelector('thead').onclick = function (e) {
    var b = e.target.closest('button[data-sort]'); if (!b) return; var k = b.getAttribute('data-sort');
    T.dir = T.sort === k ? -T.dir : (k === 'rank' || k === 't' || k === 'sec' ? 1 : -1); T.sort = k; renderTable();
  };
  });
  __g("L2509 renderTable();", function () { renderTable();
  });
  __g('error note', function () {
    if (!__errs.length) return;
    var box = document.createElement('div');
    box.id = 'page-errors'; box.className = 'card';
    box.setAttribute('role', 'alert');
    box.style.cssText = 'border-color: var(--neg); margin: 10px 0; font-size: .85rem';
    box.textContent = 'Part of this page failed to draw (' + __errs.length + '). The rest is fine and the plan is unaffected. Details: ' + __errs.join(' · ').slice(0, 600);
    var w = document.querySelector('.wrap'); if (w) w.insertBefore(box, w.firstChild);
  });
})();
(function () {
  var root = document.documentElement, sun = document.getElementById('icon-sun'), moon = document.getElementById('icon-moon');
  function apply(t) { if (t) root.setAttribute('data-mtl-theme', t); else root.removeAttribute('data-mtl-theme'); var dark = t !== 'light'; sun.toggleAttribute('hidden', dark); moon.toggleAttribute('hidden', !dark); }
  var saved = null; try { saved = localStorage.getItem('mtl-theme'); } catch (e) {}
  apply(saved);
  document.getElementById('theme-toggle').addEventListener('click', function () {
    var next = root.getAttribute('data-mtl-theme') === 'light' ? 'dark' : 'light'; apply(next); try { localStorage.setItem('mtl-theme', next); } catch (e) {}
  });
})();
</script>
<button type="button" class="jump-btn" id="jump-btn" aria-expanded="false" aria-controls="jump-panel">☰ Sections</button>
<nav class="jump-panel" id="jump-panel" aria-label="Page sections" hidden></nav>
<style>
.jump-btn { position: fixed; right: calc(14px + env(safe-area-inset-right, 0px)); bottom: calc(14px + env(safe-area-inset-bottom, 0px)); z-index: 60; font: inherit; font-size: .85rem; font-weight: 600; padding: 9px 14px; border-radius: 999px; border: 1px solid var(--hairline); background: var(--surface-2); color: var(--ink); box-shadow: 0 4px 16px rgba(0,0,0,.35); cursor: pointer; }
.jump-panel { position: fixed; right: calc(14px + env(safe-area-inset-right, 0px)); bottom: calc(62px + env(safe-area-inset-bottom, 0px)); z-index: 61; width: min(300px, calc(100vw - 28px)); max-height: min(70vh, 560px); overflow-y: auto; background: var(--surface); border: 1px solid var(--hairline); border-radius: 12px; box-shadow: 0 8px 28px rgba(0,0,0,.45); padding: 6px; }
.jump-panel a { display: block; padding: 8px 10px; border-radius: 8px; color: var(--ink); text-decoration: none; font-size: .88rem; line-height: 1.25; }
.jump-panel a:hover, .jump-panel a:focus-visible { background: var(--surface-2); outline: none; }
.jump-panel a.on { color: var(--accent); font-weight: 600; }
.jump-panel .jtop { color: var(--muted); font-size: .8rem; }
.jump-panel .jgrp { padding: 10px 10px 2px; color: var(--muted); font-size: .72rem; letter-spacing: .06em; text-transform: uppercase; }
</style>
<script>
(function () {   // the "Sections" menu: jump to any part of the page (owner's ask, Nov 21, 2026)
  var btn = document.getElementById('jump-btn'), panel = document.getElementById('jump-panel'), wrap = document.querySelector('.wrap');
  if (!btn || !wrap) return;
  var NAMES = { 'banner': 'This week’s trade', 'story': 'Today’s market', 'plan-holdings': 'What the plan holds', 'holdings': 'The top 5 stocks', 'optcheck': 'Option check',
    'watchrule': 'Watch rule and lessons', 'crosswatch': 'Weekly cross watch', 'events-recent': 'Recent events', 'news-forward': 'News forward test', 'dominoes': 'Dominoes and past times like now',
    'heatline': 'Fire and ice charts', 'spyall': 'Fire and ice by date', 'countries': 'Countries ranked', 'crowding': 'Crowded markets', 'flowbox': 'Money flow', 'events-find': 'Market events search', 'monthly-wrap': 'Monthly boost', 'mylog': 'Your plans and why',
    'stats': 'Track record', 'planwhere': 'Where the plan was', 'wallst': 'Wall Street tests', 'world': 'World markets', 'heat-ov': 'Top 15, week by week',
    'pv': 'Top 10 price and volume', 'growthRank': 'Growth ranking', 'widenet': 'Wide net', 'watch': 'Flags and stops', 'lab': 'Strategy lab',
    'winners': 'AI suppliers study', 'trk-card': 'Refresh the track record', 'pick-card': 'Any stock chart', 'issues': 'Issues' };
  var items = [];
  function build() {
    items = [];
    [].forEach.call(wrap.children, function (e) {
      if (e.offsetParent === null || (e.classList.contains('tab-off') ? e.scrollHeight : e.offsetHeight) < 60) return;
      var label = (e.id && NAMES[e.id]) || null;
      if (!label) {
        if (e.classList.contains('mclock')) label = 'Market chronograph';
        else if (e.classList.contains('tablebox')) label = 'Full ranking table';
        else if (e.classList.contains('heatbox') || e.classList.contains('udtrend') || e.tagName === 'FOOTER' || e.classList.contains('section-label')) return;
        else { var h = e.querySelector('.chart-title, h2, h3, summary'); label = h ? h.textContent.trim().replace(/\s+/g, ' ') : null; }
      }
      if (!label) return;
      if (label.length > 48) label = label.slice(0, 46) + '…';
      if (items.length && items[items.length - 1].label === label) return;
      items.push({ el: e, label: label, tab: window.mtlTabs ? window.mtlTabs.of(e) : null });
      if (e.id === 'heatline' && window.mtlTabs && document.getElementById('hl-market')) items.push({ el: e, label: label, tab: window.mtlTabs.of(e) === 'market' ? 'research' : 'market' });   // it is in both tabs
    });
    var TO = window.mtlTabs ? window.mtlTabs.order : [], TN = { today: 'Today', plan: 'Plan', market: 'Market', research: 'Research', mine: 'Mine' };
    var rank = function (it) { var r = TO.indexOf(it.tab); return r < 0 ? (it.tab === 'all' ? 99 : 98) : r; };
    items = items.map(function (it, i) { it.n = i; return it; }).sort(function (a, b) { return rank(a) - rank(b) || a.n - b.n; });
    panel.innerHTML = '<a href="#" class="jtop" data-i="-1">↑ Top of the page</a>' + items.map(function (it, i) { var g = TN[it.tab] && (i === 0 || items[i - 1].tab !== it.tab) ? '<div class="jgrp">' + TN[it.tab] + '</div>' : ''; return g + '<a href="#" data-i="' + i + '">' + it.label.replace(/[&<>]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;' }[c]; }) + '</a>'; }).join('');
    [].forEach.call(panel.querySelectorAll('a'), function (a) {
      a.onclick = function (ev) {
        ev.preventDefault(); close();
        var i = +a.dataset.i;
        if (i < 0) window.scrollTo({ top: 0, behavior: 'smooth' });
        else {
          var it = items[i];
          if (window.mtlTabs && it.tab && it.tab !== 'all' && it.tab !== window.mtlTabs.cur()) window.mtlTabs.show(it.tab);   // open its tab first
          setTimeout(function () { var y = it.el.getBoundingClientRect().top + window.pageYOffset - 70; window.scrollTo({ top: y, behavior: 'smooth' }); }, 30);
        }
      };
    });
  }
  function current() {
    var on = -1;
    items.forEach(function (it, i) { if (!it.el.classList.contains('tab-off') && (it.el.id !== 'heatline' || !window.mtlTabs || it.tab === window.mtlTabs.cur()) && it.el.getBoundingClientRect().top < window.innerHeight * 0.35) on = i; });
    [].forEach.call(panel.querySelectorAll('a[data-i]'), function (a) { a.classList.toggle('on', +a.dataset.i === on); });
  }
  function close() { panel.hidden = true; btn.setAttribute('aria-expanded', 'false'); }
  btn.onclick = function () {
    if (panel.hidden) { build(); current(); panel.hidden = false; btn.setAttribute('aria-expanded', 'true'); var on = panel.querySelector('a.on'); if (on) on.scrollIntoView({ block: 'nearest' }); }
    else close();
  };
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') close(); });
  document.addEventListener('click', function (e) { if (!panel.hidden && !panel.contains(e.target) && e.target !== btn) close(); });
})();
</script>
'''


GROWTH_PATH = os.path.join(ROOT, 'documents', 'growth_rank.json')


def growth_html():
    """The cross-asset growth ranking grid from the main page (documents/growth_rank.json,
    refreshed by the daily data fetch), or '' when the file is missing."""
    try:
        with open(GROWTH_PATH) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return ''
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from render_html import growth_rank_section
    sec = growth_rank_section(data)
    when = (data.get('fetchedAt') or '')[:10]
    fix = ('<style>#growthRank table.gr-table th { text-transform: none; letter-spacing: 0; white-space: normal; overflow-wrap: anywhere; }'
           ' #growthRank table.gr-table th.gr-label { white-space: nowrap; }</style>')
    return fix + sec.replace('<p class="section-label">Growth ranking</p>',
                       '<p class="section-label">Cross-asset growth ranking <span class="hint">Nasdaq, S&amp;P, dollar, oil, gold, 10-year notes'
                       + (f' · fetched {when}' if when else '') + '</span></p>', 1) if sec else ''


RESEARCH_PATH = os.path.join(ROOT, 'documents', 'winners_research.html')


IGNITION_PATH = os.path.join(ROOT, 'data', 'ignition_scan.json')
KIND_LABEL = {'ignition': 'Ignition', 'turnaround': 'Turnaround', 'breakout': 'Breakout', 'pocket': 'Pocket pivot',
              'all': 'Any liquid stock'}
KIND_TONE = {'ignition': 'buy', 'turnaround': 'buy', 'breakout': '', 'pocket': '', 'all': 'ndx'}
POCKET_SHOWN = 15
RECENT_SHOWN = 40

IGNITION_CSS = """<style>
#watch .card { margin-bottom: 12px; }
#watch p, #watch li { color: var(--ink-2); font-size: 0.86rem; }
#watch p { margin: 0 0 8px; }
#watch .tablebox { margin-bottom: 12px; }
#watch td .sub { max-width: 240px; }
#watch td.w, #watch th.w { white-space: normal; text-align: left; min-width: 120px; }
#watch details { background: var(--surface); border: 1px solid var(--hairline); border-radius: 12px; padding: 0 16px; margin-bottom: 10px; }
#watch summary { cursor: pointer; padding: 12px 0; font-weight: 600; color: var(--ink); }
#watch details[open] summary { border-bottom: 1px solid var(--hairline); margin-bottom: 10px; }
#watch details > :last-child { margin-bottom: 14px; }
#watch .grp { color: var(--gold); font-size: 0.7rem; font-weight: 600; margin-left: 4px; }
#watch ul { margin: 0 0 8px; padding-left: 20px; }
#watch .acts { display: grid; gap: 8px; margin-bottom: 12px; }
#watch .act { background: var(--surface); border: 1px solid var(--hairline); border-left: 4px solid var(--hairline); border-radius: 10px; padding: 10px 14px; }
#watch .act p { margin: 4px 0 0; }
#watch .act.new { border-left-color: var(--accent); } #watch .act.exit { border-left-color: var(--neg); }
#watch .act.trail { border-left-color: var(--gold); } #watch .act.profit { border-left-color: var(--pos); }
#watch .act .who { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; }
#watch .act .who .muted { font-size: 0.78rem; }
#watch .act .size { font-size: 0.8rem; color: var(--ink); }
#watch .act .why { margin: 6px 0 0; padding-left: 18px; font-size: 0.8rem; color: var(--ink-2); }
#watch .act .why li { margin-top: 2px; }
#watch .mkt { border-left: 4px solid var(--pos); } #watch .mkt.warn { border-left-color: var(--gold); } #watch .mkt.bad { border-left-color: var(--neg); }
#watch .acct { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 0.82rem; color: var(--ink-2); margin: 0 0 10px; }
#watch tr.wg td { background: var(--surface-2); padding-top: 10px; }
#watch .soon { color: var(--gold); }
#watch table.wl td.do { min-width: 200px; max-width: 300px; font-size: 0.78rem; color: var(--ink-2); }
#watch table.wl td .sub { max-width: 150px; }
#watch table.wl th, #watch table.wl td { padding: 7px 8px; }
#watch .acct input { font: inherit; width: 120px; padding: 5px 8px; border-radius: 8px; border: 1px solid var(--hairline); background: var(--surface-2); color: var(--ink); }
</style>"""


def _e(x):
    return html.escape(str(x or ''))


def _p(x, d=1, sign=True):
    if x is None:
        return '–'
    return f"{x * 100:+.{d}f}%" if sign else f"{x * 100:.{d}f}%"


def _x(v):
    return '–' if v is None else f'{v:.1f}x'


def _tone(x):
    return '' if x is None else ('pos' if x > 0 else 'neg' if x < 0 else '')


def _stock(r):
    sub = ' · '.join(filter(None, [r.get('n'), r.get('ind')]))
    return f'<b>{_e(r["t"])}</b>' + (f'<span class="sub">{_e(sub)}</span>' if sub else '')


def _tag(kind):
    return f'<span class="tag {KIND_TONE.get(kind, "")}">{KIND_LABEL.get(kind, _e(kind))}</span>'


ACT_LABEL = {'new': 'New', 'exit': 'Exit', 'trail': 'Sell the rest', 'profit': 'Take profit', 'hold': 'Hold'}
ACT_TONE = {'new': 'buy', 'exit': 'sell', 'trail': 'sell', 'profit': 'buy', 'hold': ''}

SIZE_JS = """<script>
(function () {
  var box = document.getElementById('acct'); if (!box) return;
  try { var v = localStorage.getItem('mtl-acct'); if (v) box.value = v; } catch (e) {}
  function fill() {
    var a = parseFloat(String(box.value).replace(/[^0-9.]/g, '')) || 0;
    try { localStorage.setItem('mtl-acct', box.value); } catch (e) {}
    document.querySelectorAll('#watch .size[data-close]').forEach(function (el) {
      var c = +el.getAttribute('data-close'), st = +el.getAttribute('data-stop');
      if (!a || !(c > st)) { el.textContent = ''; return; }
      var n = Math.floor(Math.min(a * 0.01 / (c - st), a * 0.25 / c));
      el.textContent = 'Size: ' + n + ' shares (~$' + Math.round(n * c).toLocaleString() + ') risks ~$' + Math.round(n * (c - st)).toLocaleString() + ' to the stop.';
    });
  }
  box.addEventListener('input', fill); fill();
})();
</script>"""


def _act(a):
    size = (f'<p class="size" data-close="{a["close"]}" data-stop="{a["stop"]}"></p>'
            if a['act'] == 'new' and a.get('close') and a.get('stop') else '')
    return (f'<div class="act {a["act"]}"><div class="who"><span class="tag {ACT_TONE[a["act"]]}">{ACT_LABEL[a["act"]]}</span>'
            f'<b>{_e(a["t"])}</b><span class="muted">{_e(a.get("n"))} · {KIND_LABEL.get(a["kind"], "")} {_e(a.get("d"))}</span></div>'
            f'<p>{_e(a["text"])}</p>'
            + (f'<ul class="why">' + ''.join(f'<li>{_e(w)}</li>' for w in a.get('why') or []) + '</ul>' if a.get('why') else '')
            + f'{size}</div>')


def _theme_line(scan):
    th = scan.get('themes') or []
    if not th:
        return ''
    em = [r['ind'] for r in th if r.get('emerging') or r.get('newTop')]
    return (f'<p><b>Hottest fields:</b> {", ".join(_e(r["ind"]) for r in th[:3])}'
            + (f' · <b>heating up:</b> {", ".join(_e(g) for g in em[:4])}' if em else '') + ' (see Hot industries below).</p>')


def plan_html(scan):
    sys.path.insert(0, ROOT)
    from mtl.ignition import market_note, plan
    acts = plan(scan)
    tone, note = market_note(scan.get('market'))
    main = [a for a in acts if a['act'] != 'hold']
    holds = [a for a in acts if a['act'] == 'hold']
    out = ['<p class="section-label">Action plan <span class="hint">rewritten every night from the scan · '
           'the swing playbook from the research below</span></p>',
           f'<div class="card mkt {tone}"><p><b>Market:</b> {_e(note)}</p>' + _theme_line(scan) + '</div>',
           '<label class="acct">Account size $<input id="acct" inputmode="decimal" placeholder="e.g. 25000">'
           '<span class="muted">sizes new ideas to risk 1% to the stop, max 25% of the account per stock</span></label>']
    if main:
        out.append('<div class="acts">' + ''.join(_act(a) for a in main) + '</div>')
    else:
        out.append('<p class="note">No new ignitions or turnarounds and nothing to sell tonight.</p>')
    if holds:
        out.append(f'<details><summary>Hold - {len(holds)} recent flag{"s" if len(holds) != 1 else ""} still above their stops</summary>'
                   '<div class="acts">' + ''.join(_act(a) for a in holds) + '</div></details>')
    return ''.join(out) + SIZE_JS


STATE_LABEL = {'up': ('Uptrend', 'pos'), 'mixed': ('Mixed', 'muted'), 'down': ('Downtrend', 'neg')}


def _earn_days(r, as_of):
    from datetime import date as _d
    if not r.get('earn') or not as_of:
        return None
    return (_d.fromisoformat(r['earn'][:10]) - _d.fromisoformat(as_of)).days


def _earn_cell(r, as_of):
    n = _earn_days(r, as_of)
    if n is None:
        return '<span class="muted">–</span>'
    from datetime import date as _d
    d = _d.fromisoformat(r['earn'][:10])
    txt = d.strftime('%b ') + str(d.day)
    return f'<b class="soon">{txt}</b> <span class="muted">{n}d</span>' if n <= 14 else f'{txt} <span class="muted">{n}d</span>'


def _watch_do(r, plan_by_t, as_of=None):
    n = _earn_days(r, as_of)
    pre = (f'<b>Earnings in {n} day{"s" if n != 1 else ""}</b> - the gap that matters often comes on the report; '
           'avoid buying right before it, act on the reaction. ') if n is not None and 0 <= n <= 14 else ''
    return pre + _watch_do_base(r, plan_by_t)


def _watch_do_base(r, plan_by_t):
    a = plan_by_t.get(r['t'])
    if a:
        return f'<b>{ACT_LABEL[a["act"]]}:</b> {_e(a["text"])}'
    f = r.get('flag')
    if f and f['days'] == 0:
        return f'Flagged {KIND_LABEL.get(f["kind"], f["kind"]).lower()} today: check the news; stop under today\'s low.'
    if r['state'] == 'up':
        return ('Uptrend, recent ' + KIND_LABEL.get(f['kind'], '').lower() + '. Hold; add on the next earnings gap-up.') if f else \
            'Uptrend: wait for a gap-up on earnings or a breakout on volume to buy.'
    if r['state'] == 'mixed':
        return 'Above its 50-day average but not a full uptrend: wait.'
    return 'Downtrend: avoid until it gets back above its 50-day average.'


def watch_html(scan):
    groups = scan.get('watch') or []
    if not groups:
        return ''
    sys.path.insert(0, ROOT)
    from mtl.ignition import plan
    plan_by_t = {a['t']: a for a in plan(scan)}
    body = []
    for g in groups:
        ranks = [r.get('indRank') for r in g['rows'] if r.get('indRank')]
        ind_rank = max(set(ranks), key=ranks.count) if ranks else None
        if ind_rank and ranks.count(ind_rank) * 2 < len(g['rows']):
            ind_rank = None                     # the group spans several industries
        body.append(f'<tr class="wg"><td colspan="10" class="l"><b>{_e(g["group"])}</b> <span class="muted">· {g["up"]} of {g["n"]} in an uptrend'
                    f' · median 3m vs SPY {_p(g.get("r63"), 0)}'
                    + (f' · industry rank #{ind_rank} of {scan.get("themeCount", "?")}' if ind_rank else '') + '</span></td></tr>')
        for r in g['rows']:
            if r.get('missing'):
                body.append(f'<tr><td class="l"><b>{_e(r["t"])}</b></td><td colspan="9" class="l muted">no price data</td></tr>')
                continue
            lab, tone = STATE_LABEL[r['state']]
            f = r.get('flag')
            flag = f'{_tag(f["kind"])} <span class="muted">{_e(f["d"][5:])}</span>' if f else '<span class="muted">–</span>'
            body.append(f'<tr><td class="l">{_stock(dict(t=r["t"], n=r.get("n")))}</td><td class="l {tone}">{lab}</td>'
                        f'<td class="num {_tone(r.get("chg"))}">{_p(r.get("chg"))}</td>'
                        f'<td class="num hide-sm {_tone(r.get("r21"))}">{_p(r.get("r21"), 0)}</td>'
                        f'<td class="num {_tone(r.get("r63"))}">{_p(r.get("r63"), 0)}</td>'
                        f'<td class="num">{"–" if r.get("rs") is None else r["rs"]}</td>'
                        f'<td class="num hide-sm">{_p(r.get("offHigh"), 0)}</td><td class="l hide-sm">{flag}</td>'
                        f'<td class="num">{_earn_cell(r, scan.get("asOf"))}</td><td class="l w do">{_watch_do(r, plan_by_t, scan.get("asOf"))}</td></tr>')
    return ('<p class="section-label">Watchlist: semis &amp; AI <span class="hint">nightly status · edit the list in '
            '<a href="https://github.com/danreed001-droid/NIBII/blob/main/data/watchlist.json">data/watchlist.json</a></span></p>'
            '<div class="tablebox"><table class="wl"><thead><tr><th class="l">Stock</th><th class="l">Trend</th><th>Day</th>'
            '<th class="hide-sm">1m vs SPY</th><th>3m vs SPY</th><th title="Relative strength percentile, 1-99">RS</th>'
            '<th class="hide-sm">Off 52w high</th><th class="l hide-sm">Latest flag</th><th>Earnings</th><th class="l w">Do</th></tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>')


THEMES_SHOWN = 12


def themes_html(scan):
    th = (scan.get('themes') or [])[:THEMES_SHOWN]
    if not th:
        return ''
    hot = [r for r in th if r.get('emerging') or r.get('newTop')]

    def badges(r):
        return ((' <span class="tag buy">Emerging</span>' if r.get('emerging') else '')
                + (' <span class="tag">New in top 10</span>' if r.get('newTop') else ''))
    rows = ''.join(
        f'<tr><td class="num">{i}</td><td class="l w"><b>{_e(r["ind"])}</b>{badges(r)}</td><td class="num">{r["heat"]}</td>'
        f'<td class="num hide-sm">{r["n"]}</td>'
        f'<td class="l w">{r["flags"]}{(" · " + ", ".join(_e(t) for t in r["flagged"])) if r["flagged"] else ""}</td>'
        f'<td class="num">{round(r["up"] * 100)}% <span class="{_tone(r["dUp"])}">({r["dUp"] * 100:+.0f})</span></td>'
        f'<td class="num hide-sm {_tone(r.get("r63"))}">{_p(r.get("r63"), 0)}</td>'
        f'<td class="l hide-sm">{", ".join(_e(t) for t in r.get("leaders") or [])}</td></tr>'
        for i, r in enumerate(th, 1))
    lead = (f'<p class="note"><b>Heating up:</b> ' + ' · '.join(_e(r['ind']) for r in hot) + '</p>') if hot else ''
    return ('<p class="section-label">Hot industries <span class="hint">which field is blowing up, whatever it is · '
            f'{scan.get("themeCount", len(th))} industries ranked by recent flags, share in an uptrend and 3-month return vs SPY</span></p>'
            + lead +
            '<div class="tablebox"><table><thead><tr><th>#</th><th class="l w">Industry</th>'
            '<th title="0-100: average rank of flag rate, uptrend share and 3-month return vs SPY">Heat</th>'
            '<th class="hide-sm">Stocks</th><th class="l w">Flags 20d</th>'
            '<th title="Share of its stocks in an uptrend now (change in points over 4 weeks)">In uptrend (4w Δ)</th>'
            '<th class="hide-sm">3m vs SPY</th><th class="l hide-sm">Strongest</th>'
            f'</tr></thead><tbody>{rows}</tbody></table></div>'
            '<p class="note"><b>Emerging</b> = its share of stocks in an uptrend rose 15+ points in 4 weeks and it ranks in the top '
            'quarter. <b>New in top 10</b> = not in the top 10 a week ago. A field that keeps showing up here, with its stocks gapping '
            'on earnings, is how the AI suppliers looked in 2023 - and how the next theme will look.</p>')


def ignition_html(scan=None):
    """The "Next big thing watch" block from data/ignition_scan.json (written
    nightly by scripts/ignition_scan.py), or '' when there is no scan yet."""
    if scan is None:
        try:
            with open(IGNITION_PATH) as f:
                scan = json.load(f)
        except (OSError, ValueError):
            return ''
    today = scan.get('today') or []
    pockets = [r for r in today if r['kind'] == 'pocket']
    shown = [r for r in today if r['kind'] != 'pocket'] + pockets[:POCKET_SHOWN]
    out = [IGNITION_CSS, '<section id="watch">',
           '<p class="section-label">Next big thing watch <span class="hint">'
           f'ignition scan · {scan.get("liquid", 0):,} liquid US stocks (NYSE + Nasdaq, $5+, $10M+/day) · close of {_e(scan.get("asOf"))}</span></p>',
           '<div class="card"><p>Every weekday after the close this scans every US-listed stock for the signatures that started the '
           'big 2021–2026 winners (research below): a <b>gap up on several times normal volume</b>, ideally in an uptrend near the high, '
           'stronger than the market, and <b>repeating</b> on later earnings. A flag is a reason to look closer, not a buy signal: '
           'check the news behind it (guidance raise, contract, first profit?) and see the hit rates at the bottom before sizing anything.</p>']
    if scan.get('mechanical'):
        out.append('<p class="note">Options-expiry / index-rebalance day: breakout and pocket-pivot flags are skipped (mechanical volume).</p>')
    out.append('</div>')
    out.append(plan_html(scan))
    out.append(watch_html(scan))
    out.append(themes_html(scan))

    rows = ''.join(
        f'<tr><td class="l">{_stock(r)}{"<span class=grp>▲ group</span>" if r.get("group") else ""}</td><td class="l">{_tag(r["kind"])}</td>'
        f'<td class="num">{r["score"]:.1f}</td><td class="num {_tone(r.get("chg"))}">{_p(r.get("chg"))}</td>'
        f'<td class="num hide-sm">{_p(r.get("gap"))}</td><td class="num">{_x(r.get("vr"))}</td>'
        f'<td class="num">{"–" if r.get("rs") is None else r["rs"]}</td><td class="num hide-sm">{_p(r.get("offHigh"))}</td>'
        f'<td class="num">{r.get("repeats") or "–"}</td></tr>' for r in shown)
    if not rows:
        rows = f'<tr><td colspan="9" class="l muted">Nothing flagged at the {_e(scan.get("asOf"))} close.</td></tr>'
    extra = len(pockets) - POCKET_SHOWN
    out.append('<p class="section-label">Flagged at the latest close <span class="hint">sorted by score: setup, relative strength, '
               'repeat gaps, closeness to the 52-week high, group move</span></p>'
               '<div class="tablebox"><table><thead><tr><th class="l">Stock</th><th class="l">Setup</th><th>Score</th><th>Day</th>'
               '<th class="hide-sm">Gap</th><th>Vol vs 50d</th><th title="Relative strength percentile, 1-99">RS</th>'
               '<th class="hide-sm">Off 52w high</th><th title="Qualifying gap-ups (ignition or turnaround) in the last 12 months">Gaps 12m</th>'
               f'</tr></thead><tbody>{rows}</tbody></table></div>'
               + (f'<p class="note">+{extra} more pocket pivots not shown.</p>' if extra > 0 else ''))

    groups = scan.get('groups') or []
    if groups:
        out.append('<p class="note"><b>Group moves</b> (2+ stocks in one industry flagged in the last 5 sessions): '
                   + ' · '.join(f'{_e(g)}: {", ".join(_e(t) for t in ts)}' for g, ts in groups) + '</p>')

    recent = (scan.get('recent') or [])[:RECENT_SHOWN]
    if recent:
        rr = ''.join(
            f'<tr><td class="num l">{_e(r["d"])}</td><td class="l">{_stock(r)}</td><td class="l">{_tag(r["kind"])}</td>'
            f'<td class="num {_tone(r.get("since"))}">{_p(r.get("since"))}</td><td class="num hide-sm {_tone(r.get("ex"))}">{_p(r.get("ex"))}</td>'
            f'<td>{"<span class=pos>holding</span>" if r.get("held") else "<span class=neg>lost it</span>"}</td></tr>' for r in recent)
        out.append(f'<details><summary>Flags from the last {scan.get("rules", {}).get("recent", 20)} sessions and how they have done</summary>'
                   '<div class="tablebox"><table><thead><tr><th class="l">Flagged</th><th class="l">Stock</th><th class="l">Setup</th>'
                   '<th>Since</th><th class="hide-sm">vs SPY</th><th title="Still above the flag day\'s low - the usual stop">Flag-day low</th>'
                   f'</tr></thead><tbody>{rr}</tbody></table></div></details>')

    st = scan.get('stats') or {}
    if st:
        sr = ''.join(
            f'<tr><td class="l">{_tag(k)}</td><td class="num">{v.get("n", 0):,}</td>'
            f'<td class="num {_tone(v.get("ex20"))}">{_p(v.get("ret20"))} <span class="muted">({_p(v.get("ex20"))})</span></td>'
            f'<td class="num {_tone(v.get("ex60"))}">{_p(v.get("ret60"))} <span class="muted">({_p(v.get("ex60"))})</span></td>'
            f'<td class="num hide-sm {_tone(v.get("ex120"))}">{_p(v.get("ret120"))} <span class="muted">({_p(v.get("ex120"))})</span></td>'
            f'<td class="num">{_p(v.get("beat60"), 0, False)}</td><td class="num">{_p(v.get("up50"), 0, False)}</td>'
            f'<td class="num hide-sm neg">{_p(v.get("mae60"))}</td></tr>'
            for k, v in st.items() if v.get('n'))
        out.append(f'<details open><summary>Hit rates: every flag since {_e(scan.get("statsFrom"))}, replayed with the same rules</summary>'
                   '<div class="tablebox"><table><thead><tr><th class="l">Setup</th><th>Flags</th><th>Median 20d (vs SPY)</th>'
                   '<th>60d (vs SPY)</th><th class="hide-sm">120d (vs SPY)</th><th>Beat SPY 60d</th>'
                   '<th title="Share of flags whose close reached +50% at some point within 120 sessions">Hit +50% in 120d</th>'
                   '<th class="hide-sm" title="Median of the lowest close within 60 sessions vs the flag-day close">Typical dip 60d</th>'
                   f'</tr></thead><tbody>{sr}</tbody></table></div>'
                   '<p class="note">How to read it: compare each setup with <b>Any liquid stock</b> (a random pick over the same days). '
                   'The <b>median</b> flag goes nowhere special; the edge, if any, is in the <b>tail</b> '
                   '(the share that reach +50%) and in cutting the losers early. Only stocks listed today are replayed, so companies that '
                   'went bust or were delisted are missing, which flatters these numbers. Not investment advice.</p></details>')
    out.append('</section>')
    return '\n'.join(out)


WALLST_PATH = os.path.join(ROOT, 'data', 'wall_street_tests.json')
WALLST_ROWS = {   # measure, what it means
    'return': ('Return a year (after tax)', 'Average yearly growth from 2000. After tax = a taxable account (37% short-term, 20% long-term).'),
    'sharpe': ('Sharpe ratio', 'Return above cash for each unit of ups and downs. Above 1 is excellent for a stock strategy; the market is about 0.4.'),
    'sortino': ('Sortino ratio', 'Like Sharpe, but only the downside swings count as risk, so big up-days are not punished.'),
    'maxdd': ('Worst drop', 'The biggest fall from a high before it recovered: −28%; before the Nov 2, 2026 rules, −33% from Jan to Nov 2006 (back by Sep 2007), when its stocks fell while the S&P 500 rose 7%; −31% from April to July 2010. Expect to sit through drops like this.'),
    'calmar': ('Calmar ratio', 'Yearly return divided by the worst drop: how much you earn for the worst pain. SPY earns 0.15.'),
    'ulcer': ('Ulcer index', 'How deep and how long the drops last, combined into one number. Lower is calmer.'),
    'omega': ('Omega ratio', 'Gains in up months divided by losses in down months (above cash): $3.28 gained for every $1 lost.'),
    'capture': ('Up / down capture', 'In months SPY rose, the plan rose about 1.4x as much; in months SPY fell, it rose a little on average.'),
    'var': ('Bad month (VaR / CVaR 95%)', 'One month in 20 loses at least the first number; the second is the average of those bad months.'),
    'worst3': ('Worst 3 years', 'The weakest three-year stretch, per year (2000–2002 for SPY).'),
    'under': ('Longest underwater', 'The longest wait below a previous high before getting back to it, on month-end closes (the plan: Jan 2006 to Sep 2007, 17 full months below; SPY: March 2000 to October 2006). Every drop is listed under Back to the peak below.'),
    'alpha': ('Alpha after factors', 'Return left over after taking out what the market, size, value, quality, momentum, bonds and gold explain. A t-stat above 2 means it is unlikely to be luck.'),
    'alphadec': ('Alpha 2000s / 2010s / 2020s', 'The same by decade: strong in the 2000s and 2020s, weakest in the 2010s.'),
}
WALLST_MC = {
    'typical': ('Typical return a year (after tax)', 'The middle outcome of the simulated futures.'),
    'bad': ('Bad case (1 in 20)', 'Only 5% of simulated futures did worse than this per year.'),
    'spy': ('SPY, typical', 'The same simulation for SPY, for comparison.'),
    'beatSpy': ('Chance of beating SPY', 'Share of simulated futures in which the plan ended ahead of SPY.'),
    'beatSpyTax': ('... after tax', 'The plan after tax against SPY untaxed.'),
    'beatSpyHalf': ('... with half the edge', 'If the plan only keeps half of its historical lead over SPY: the realistic check for a backtest tuned on this history.'),
    'beatPrev': ('Chance of beating the previous plan', 'Share of simulated futures in which the plan beat the previous plan (the same plan without the earnings-jump weighting, the default until Nov 2, 2026).'),
    'dd': ('Typical worst drop', 'The middle worst drop within each simulated future.'),
    'dd50': ('Chance of a −50% drop', 'Share of simulated futures with a drop of half or more at some point.'),
    'dd50Half': ('... with half the edge', 'The same with half of the historical lead.'),
    'under': ('Typical longest wait for a new high', 'The middle of each simulated future’s longest stretch below a previous high.'),
    'underBad': ('... bad case (1 in 20)', 'Only 5% of simulated futures had a longer wait at some point.'),
    'under2y': ('Chance of a wait over 2 years', 'Share of simulated futures with at least one stretch of more than 24 months below a previous high.'),
    'underSpy': ('SPY, typical longest wait', 'The same for SPY, for comparison.'),
}
WALLST_OTHER = {
    'pbo': lambda o: f'<b>Overfitting test (PBO, {o.get("n")} versions):</b> a {_e(o["v"])} chance that the best-looking version is a fluke, judged on years it was not picked on. Under 50% means picking the best version helped.',
    'dsr': lambda o: f'<b>Deflated Sharpe ratio ({o.get("n"):,} versions):</b> a {_e(o["v"])} chance the edge is real after allowing for how many versions were tried. '
                     f'Luck alone would give the best of that many versions a Sharpe ratio of about {_e(o["luck"])}; the plan’s is {_e(o["sharpe"])}. Above 95% is the usual bar.',
    'nearPbo': lambda o: f'<b>The same tests among close versions only</b> ({o["n"]} versions of the current plan tried on the real member lists, {_e(o["d"])}: every rule switched off in turn and every variation tested that day): the deflated Sharpe ratio is still {_e(o["dsr"])} (luck alone would give about {_e(o["luck"])}; the plan’s is {_e(o["sharpe"])}), so the edge over doing nothing is real. But the overfitting test is {_e(o["pbo"])} ({_e(o["pboFam"])} among the {o["nFam"]} within 10 points of the best), and re-picking the best version each year made {_e(o["walk"])} a year in 2005–2026 against {_e(o["typical"])} for the typical one: picking between close versions is a coin flip, so each small rule added on probation is not proven by the backtest and is judged on the paper record.',
    'walk': lambda o: f'<b>Walk-forward:</b> re-picking the best version each year, using only the years before it, earned {_e(o["v"])} a year in 2005–2025 against {_e(o["typical"])} for the typical version.',
    'pickT': lambda o: f'<b>The 6-month pick on its own:</b> adds about {_e(o["v"])}; a t-stat under 2 means the gain is not proven, so it is on probation.',
    'cashT': lambda o: f'<b>The narrow-market cash week on its own:</b> {_e(o["v"])}. Month by month the gain is not proven (most months it does nothing); judged on its cash weeks against random weeks it is unlikely to be luck. It was found on 2012–2026, went 1 for 3 on the 2006–07 years it was not built on, and did not carry over abroad (below), so it is on probation.',
    'billsT': lambda o: f'<b>No T-bills on its own</b> (gold or bonds if up over 6 months, else cash; 3 months since Oct 19, 2026; DBMF managed futures instead of cash since Oct 20, 2026): {_e(o["v"])}. The gain is lumpy (bonds in late 2008, gold in the 2024–2025 cash weeks; gold cost about 40 points of 2026\'s gain), so count on it doing about as well as T-bills.',
    'bills3T': lambda o: f'<b>The 3-month look on its own</b> (gold or bonds by their 3-month gain instead of 6, wherever the plan would hold T-bills; default since Oct 19, 2026): {_e(o["v"])}. Most of the gain is a few stretches (2026, 2009, 2017) and it cost 15 points in 2025, so it is on probation.',
    'fzT': lambda o: f'<b>The buy freeze and green light on their own</b> (default since Oct 26, 2026): {_e(o["v"])}. A coin flip on the history, so they are on probation; the paper record decides.',
    'reT': lambda o: f'<b>The break re-entry rule on its own</b> (default since Oct 27, 2026): {_e(o["v"])}. It rests on 7 trades and was shaped after seeing a failure on the same history (the daily break alone bought back in two weeks before Lehman), so it is on probation.',
    'fdT': lambda o: f'<b>The Fed-day hold on its own</b> (a move out of stocks waits one session when its trade would land just before a scheduled Fed decision day; default since Oct 31, 2026): {_e(o["v"])}. It acted 6 times in 26 years, so it is on probation.',
    'vwT': lambda o: f'<b>The buying-volume weighting on its own</b> (twice the money for a held stock whose up-day volume over down-day volume is in the top third of the S&amp;P 500; default since Nov 2, 2026): {_e(o["v"])}. It held at every nearby setting tested but did not show up in eight foreign markets, so it is on probation.',
    'ejT': lambda o: f'<b>The earnings-jump weighting on its own</b> (twice the money for a held stock that jumped 3%+ on its last earnings report within 3 months; default since Nov 2, 2026): {_e(o["v"])}. Nearly all the gain came in 2016–2026, so it is on probation.',
    'nearT': lambda o: f'<b>The third Nov 2 change on its own</b> (the near-the-high weighting with a 40% cap, the hot-commodity buy skip and the unemployment step-aside; default since Nov 2, 2026): {_e(o["v"])}. On probation.',
    'nhT': lambda o: f'<b>The near-the-high doubling off in a down market on its own</b> (no 2× for a stock near its high while SPY is under its 150-day average; default since Nov 2, 2026): {_e(o["v"])}. The 100- and 200-day averages gave about the same, but the gain is not proven, so it is on probation.',
    'vsT': lambda o: f'<b>Heavy-volume selling on its own</b> (no new buy within 5 sessions of a down close on 4× volume, and a holding that closes 6%+ down on 4× volume is sold; default since Nov 3, 2026): {_e(o["v"])}. On probation.',
    'cap50T': lambda o: f'<b>The 50% cap per stock</b> (no stock above half the account, up from 40%; since Nov 7, 2026): {_e(o["v"])}. On probation.',
    'capT': lambda o: f'<b>The candle re-entry rule’s 30% cap</b> (rule 19 no longer acts once the market has fallen more than 30%, a crash; since Nov 7, 2026): {_e(o["v"])}. Still on probation.',
    'crashT': lambda o: f'<b>The crash-rebound ranking on its own</b> (after a 30%+ crash, once the market turns up, the stocks most likely to rebound ranked first; default since Nov 9, 2026): {_e(o["v"])}. On probation.',
    'runupT': lambda o: f'<b>The run-up skip on its own</b> (while the market is falling, no new buy of a stock that has just shot up; default since Nov 6, 2026): {_e(o["v"])}. On probation.',
    'candleT': lambda o: f'<b>The candle re-entry rule on its own</b> (after a deep drop, two down days at a fresh low and then a day that undoes them put the plan in stocks for two weeks over the other rules; default since Nov 5, 2026): {_e(o["v"])}. On probation.',
    'orderT': lambda o: f'<b>The rule order on its own</b> (the break re-entry wins over the unemployment step-aside, the lower-high exit over the rebound rule; default since Nov 3, 2026): {_e(o["v"])}. On probation.',
    'swT': lambda o: f'<b>The stretched-and-warned exit on its own</b> (the haven for 20 sessions when 3+ dominoes are down and SPY is stretched 2+ standard errors above its 52-week trend line; default since Nov 2, 2026): {_e(o["v"])}. One trade caught by a line set after seeing it, so it is on probation.',
    'nsT': lambda o: f'<b>The whipsaw switch without SPY on its own</b> (TLT or GLD only, else DBMF or cash; default since Oct 28, 2026): {_e(o["v"])}. It rests on a few stretches and is too small to call proven, so it is on probation.',
    'pbreakT': lambda o: f'<b>The price-break rule on its own:</b> {_e(o["v"])}. It rests on a handful of breaks (99 haven days in 27 years) and one idea tried many ways, so it is on probation.',
    'mfT': lambda o: f'<b>Managed futures instead of cash on its own</b> (DBMF, a fund that follows trends in stock, bond, currency and commodity futures, wherever the no-T-bills pick finds neither gold nor bonds up; default since Oct 20, 2026): {_e(o["v"])}. The fund began in May 2019, so the gain is from then on; it rests on a few stretches and is on probation.',
    'reboundT': lambda o: f'<b>The rebound rule on its own:</b> {_e(o["v"])}. Month by month the gain is not proven; it rests on a handful of bear-market bottoms (most of it late October 2008) and was picked after many timing tests, so it is on probation.',
    'lowerT': lambda o: f'<b>The lower-high exit on its own:</b> {_e(o["v"])}. Month by month the gain is not proven (most months it does nothing); the point is the smaller drops. It was designed after looking at the 2007–2011 and 2022 drops, so it is on probation.',
    'fadeT': lambda o: f'<b>The fading-energy filter on its own:</b> {_e(o["v"])}. It was found by studying the plan\'s own losing picks, so it is on probation.',
    'abroad': lambda o: f'<b>Other countries</b> (the same rules on each market\'s own stocks, without the cash week): {_e(o["v"])}.',
    'abroadCash': lambda o: f'<b>The cash week abroad</b> (rebuilt with an equal-weight basket of each index\'s current stocks and the US VIX or the index\'s own volatility; on US data these stand-ins kept most of the gain): {_e(o["v"])}. It fired less often abroad and, in Germany and Japan, at the wrong times, so it looks specific to the US since 2012.',
    'y1927': lambda o: f'<b>Before the data it was built on:</b> {_e(o["v"])}.',
    'plan': lambda o: f'<b>What to plan on:</b> {_e(o["v"])}. The rules were picked on the same history they are tested on, so the headline numbers are the best case.',
}


def highs_html(H):
    """How often each one made a new high (Jan 2000 on, daily closes): new highs a year, the typical and 1-in-10 gap
    between them, and the longest wait."""
    if not H:
        return ''
    labs = (('plan', 'Plan'), ('prev', 'Previous plan'), ('spy', 'SPY'), ('qqq', 'QQQ'))
    def wk(d): return f'{d} days' if d < 14 else f'{round(d / 7)} weeks' if d < 120 else f'{d / 30.44:.0f} months'
    rows = ''.join(f'<tr><td class="l"><b>{lab}</b></td><td class="num">{H[k]["n"]:,}</td><td class="num">{H[k]["perYear"]}</td>'
                   f'<td class="num">{wk(H[k]["gapMedianDays"])}</td><td class="num hide-sm">{wk(H[k]["gap90Days"])}</td><td class="num">{wk(H[k]["gapMaxDays"])}</td></tr>'
                   for k, lab in labs if H.get(k))
    return ('<div class="tablebox"><table><thead><tr><th class="l">How often it made a new high</th><th>New highs</th><th>A year</th>'
            '<th>Typical gap</th><th class="hide-sm">9 in 10 within</th><th>Longest wait</th></tr></thead><tbody>' + rows + '</tbody></table></div>')


def recovery_html(rc):
    """Back to the peak: how long the plan took to get back to a previous high after each 15%+ drop, or ''."""
    drops = (rc or {}).get('drops') or []
    if not drops:
        return ''
    MN = ('Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec')
    def md(d): return f'{MN[int(d[5:7]) - 1]} {d[:4]}' if d else 'not yet'
    def mo(x): return f'{x:.0f}' if x >= 0.95 else 'under 1'
    def pc(v): return f'{v * 100:.0f}%'.replace('-', '−')
    top, rest = drops[:8], drops[8:]
    rows = ''.join(f'<tr><td class="num">{pc(x["depth"])}</td><td class="l">{md(x["peak"])}</td><td class="l hide-sm">{md(x["low"])}</td>'
                   f'<td class="l">{md(x["back"])}</td><td class="num"><b>{mo(x["total"])}</b></td>'
                   f'<td class="num hide-sm">{mo(x["down"])}</td><td class="num hide-sm">{mo(x["up"])}</td></tr>' for x in top)
    L, now = rc.get('longest') or {}, rc.get('now') or {}
    lo_, hi_ = (min(x['total'] for x in rest), max(x['total'] for x in rest)) if rest else (0, 0)
    tail = f'The other {len(rest)} took {mo(lo_)} to {mo(hi_)} months each. ' if rest else ''
    cmp_ = ''.join(f'{lab} waited <b>{L[k]["months"]} months</b> ({md(L[k]["peak"])} to {md(L[k]["back"])}). ' for k, lab in (('spy', 'SPY'), ('qqq', 'QQQ')) if L.get(k))
    nowtxt = (f'At the end of the audit ({md(rc.get("end"))}) the plan was {abs(now["below"]) * 100:.1f}% below its high of {md(now["since"])}. ' if now.get('below', 0) < -0.001 else '')
    return ('<p class="section-label" style="margin-top:4px">Back to the peak <span class="hint">how long the plan took to get back to a previous high · '
            f'every drop of {rc.get("cut", 0.15) * 100:.0f}% or more · daily closes from Jan 2000</span></p>'
            f'<p class="note" style="margin:0 0 8px">{rc.get("count")} drops of {rc.get("cut", 0.15) * 100:.0f}% or more in {rc.get("years")} years. '
            f'The typical one took about <b>{mo(rc.get("median", 0))} months</b> from the peak back to it: about {mo(rc.get("medianDown", 0))} falling and {mo(rc.get("medianUp", 0))} climbing back. '
            f'The longest was <b>{L.get("plan", {}).get("months")} months</b>. For comparison, {cmp_}'
            f'Between those drops, half of the plan’s {rc.get("newHighs", 0):,} new highs came within {rc.get("gapMedianDays")} days of the one before, and 90% within {round(rc.get("gap90Days", 0) / 7)} weeks.</p>'
            '<div class="tablebox"><table><thead><tr><th>Drop</th><th class="l">Peak</th><th class="l hide-sm">Low</th><th class="l">Back</th>'
            '<th>Months</th><th class="hide-sm">Months falling</th><th class="hide-sm">Months back</th></tr></thead><tbody>' + rows + '</tbody></table></div>'
            + f'<p class="note" style="margin:-4px 0 12px">Back = when the plan was back at its peak; months = from the peak to then, split on wider screens into months falling and months back. The {len(top)} longest waits, longest first. {tail}{nowtxt}A backtest, so expect real waits to run a little longer.</p>' + highs_html(rc.get('highs')))


FITNESS_PATH = os.path.join(ROOT, 'data', 'market_fitness.json')
FIT_MODE = {'plan': 'the full plan', 'pick': 'the simple 12-month pick', 'index': 'the index'}


def fitness_html(fit=None):
    """The yearly market-fitness review of the S&P 500 (data/market_fitness.json, mtl/market_fit.py), information
    only, or ''."""
    if fit is None:
        try:
            with open(FITNESS_PATH) as f:
                fit = json.load(f)
        except (OSError, ValueError):
            return ''
    rev = fit.get('reviews') or []
    if not rev:
        return ''
    r = rev[-1]
    pc = lambda x: '–' if x is None else f'{x * 100:+.1f}%'
    p0 = lambda x: '–' if x is None else f'{x * 100:.0f}%'
    gate = fit.get('gate', 0.25)
    ok = not fit.get('alarm') and not fit.get('watch')
    status = ('<b class="pos">Healthy</b>: the review keeps the S&amp;P 500 on the full plan.' if ok else
              ('<b class="neg">Alarm</b>: two reviews in a row point away from the full plan (' if fit.get('alarm') else
               '<b class="neg">Watch</b>: this review points to ' + _e(FIT_MODE.get(fit.get('choice'), '')) + '; a second review in a row would raise the alarm (')
              + _e('; '.join(fit.get('why') or [])) + '). Information only: the plan is not changed by this; you decide.')
    hist = ' · '.join(f'{x["year"]}: {"plan" if x["mode"] == "plan" else x["mode"]}' for x in rev[-8:])
    good = fit.get('good', 2.0)
    rows = (f'<tr><td class="l w"><b>Runner quality</b><span class="msub">doublers that gave back half their gain within 6 months</span></td><td class="num"><b>{p0(r.get("giveBack"))}</b></td><td class="l m">gate {p0(gate)}: above it, picking stocks is not trusted (the Russell 2000 reads 30–36%)</td></tr>'
            f'<tr><td class="l w"><b>Good doublers</b><span class="msub">a month on average: doubled over a year and kept at least half the gain over the next 6 months</span></td><td class="num"><b>{r.get("good", "–")}</b></td><td class="l m">{good:g} or more: the full plan; fewer: a simple 12-month pick (thin markets read 0.1–1.7)</td></tr>'
            f'<tr><td class="l w"><b>Spikiness</b><span class="msub">share of a doubler\'s gain made on its 5 biggest days</span></td><td class="num"><b>{p0(r.get("spike"))}</b></td><td class="l m">shown for context; the Russell 2000 reads about 65%</td></tr>'
            f'<tr><td class="l w"><b>Last {fit.get("win", 7)} years</b><span class="msub">a year: the full plan\'s backtest</span></td><td class="num"><b>{pc(r.get("plan"))}</b></td><td class="l m">shown, not used: the simple 12-month pick {pc(r.get("pick"))}, the S&amp;P 500 {pc(r.get("index"))}</td></tr>')
    return ('<style>.fit td.w { white-space: normal; } .fit .msub { display: block; font-weight: 400; font-size: 0.74rem; color: var(--muted); margin-top: 3px; } '
            '@media (max-width: 640px) { .fit tr { display: grid; grid-template-columns: 1fr auto; border-bottom: 1px solid var(--hairline); padding: 8px 0; } .fit tr:last-child { border-bottom: 0; } .fit td { border: 0; padding: 2px 10px; white-space: normal; } .fit td.m { grid-column: 1 / -1; font-size: 0.76rem; } }</style>'
            '<div class="card fit" style="margin-bottom:14px"><p class="chart-title">Market fitness <span class="hint">yearly review · information only</span></p>'
            f'<p class="chart-sub">Review of {_e(fit.get("review", ""))}, from the {fit.get("win", 7)} years before it, on the real S&amp;P 500 member lists. {status}</p>'
            '<div class="tablebox"><table><tbody>' + rows + '</tbody></table></div>'
            f'<p class="note">The rule, from the doublers alone: if more than {p0(gate)} of the stocks that doubled gave back half their gain within 6 months, the index; '
            f'otherwise {good:g} or more good doublers a month over the last {fit.get("win", 7)} years: the full plan, fewer: a simple 12-month pick; a change needs two reviews in a row. '
            'Replayed walk-forward 2012–2026 on 13 markets it kept the S&amp;P 500 on the full plan every year, sent thin markets (UK, Germany, France, Canada, Australia, Spain, Italy, Sweden) to the 12-month pick and kept the Russell 2000 on its index: 24.6% a year on average vs 11.0% for the index, ahead of the index in 12 of 13. '
            'Reviews more often than yearly switched 3–10 times as often and did worse. Reviewed in January by the track-record refresh. Past reviews: ' + _e(hist) + '.</p></div>')


def wallst_html(ws=None):
    """The Wall Street tests (risk scorecard, Monte Carlo, overfitting) from data/wall_street_tests.json, or ''."""
    if ws is None:
        try:
            with open(WALLST_PATH) as f:
                ws = json.load(f)
        except (OSError, ValueError):
            return ''
    rows = [r for r in ws.get('scorecard') or [] if r.get('k') in WALLST_ROWS]
    if not rows:
        return ''
    has_q = any(r.get('qqq') for r in rows)
    sc = ''.join(f'<tr><td class="l w"><b>{_e(WALLST_ROWS[r["k"]][0])}</b><span class="msub">{_e(WALLST_ROWS[r["k"]][1])}</span></td>'
                 f'<td class="num"><b>{_e(r.get("plan"))}</b></td><td class="num hide-sm">{_e(r.get("prev"))}</td><td class="num">{_e(r.get("spy"))}</td>'
                 + (f'<td class="num hide-sm">{_e(r.get("qqq"))}</td>' if has_q else '')
                 + f'<td class="l m hide-sm">{_e(WALLST_ROWS[r["k"]][1])}</td></tr>' for r in rows)
    mc = ws.get('monteCarlo') or {}
    hz = mc.get('horizons') or []
    mrows = ''.join(f'<tr><td class="l w"><b>{_e(WALLST_MC[r["k"]][0])}</b><span class="msub">{_e(WALLST_MC[r["k"]][1])}</span></td>'
                    + ''.join(f'<td class="num{" hide-sm" if i == 0 else ""}">{_e(v)}</td>' for i, v in enumerate(r.get('v') or []))
                    + f'<td class="l m hide-sm">{_e(WALLST_MC[r["k"]][1])}</td></tr>' for r in mc.get('rows') or [] if r.get('k') in WALLST_MC)
    other = ''.join(f'<li>{WALLST_OTHER[o["k"]](o)}</li>' for o in ws.get('other') or [] if o.get('k') in WALLST_OTHER)
    return ('<style>#wallst table td.m { min-width: 260px; max-width: 420px; white-space: normal; font-size: 0.78rem; color: var(--ink-2); }'
            ' #wallst td.w { min-width: 170px; white-space: normal; } #wallst ul { margin: 10px 0 0; padding-left: 20px; font-size: 0.84rem; color: var(--ink-2); }'
            ' #wallst li { margin-bottom: 6px; } #wallst .tablebox { margin-bottom: 12px; } #wallst .msub { display: none; }'
            ' @media (max-width: 640px) { #wallst td.w { min-width: 120px; } #wallst td.num { white-space: normal; font-size: 0.76rem; } #wallst th { white-space: normal; } #wallst td, #wallst th { padding-left: 7px; padding-right: 7px; } #wallst .msub { display: block; font-weight: 400; font-size: 0.74rem; color: var(--muted); margin-top: 3px; max-width: 230px; } }</style>'
            '<section id="wallst"><p class="section-label">Wall Street tests <span class="hint">the standard checks a fund manager would run on the '
            f'default plan · {_e(ws.get("period"))} backtest, before tax unless noted · run {_e(ws.get("asOf"))}</span></p>'
            '<div class="tablebox"><table><thead><tr><th class="l">Measure</th><th>Plan</th><th class="hide-sm">Previous plan</th><th>SPY</th>'
            + ('<th class="hide-sm">QQQ</th>' if has_q else '') +
            '<th class="l hide-sm">What it means</th></tr></thead><tbody>' + sc + '</tbody></table></div>'
            f'<p class="note" style="margin:-4px 0 12px"><b>Plan</b> = {_e(ws.get("plan"))}. <b>Previous plan</b> = {_e(ws.get("previous"))}. '
            f'{_e(ws.get("source"))}.</p>'
            + recovery_html(ws.get('recovery'))
            + (f'<p class="section-label" style="margin-top:4px">Monte Carlo <span class="hint">{mc.get("paths", 0):,} simulated futures, built by '
               'reshuffling the plan\'s own months in blocks of about a year; the same months for every column</span></p>'
               '<div class="tablebox"><table><thead><tr><th class="l">Result</th>' + ''.join(f'<th{" class=hide-sm" if i == 0 else ""}>{_e(h)}</th>' for i, h in enumerate(hz))
               + '<th class="l hide-sm">What it means</th></tr></thead><tbody>' + mrows + '</tbody></table></div>' if mrows else '')
            + (f'<ul>{other}</ul>' if other else '') + '</section>')


LAB_PATH = os.path.join(ROOT, 'data', 'strategy_backtest.json')
LAB_NOTES = {
    'Current system': 'what the dashboard trades: S&P 500 picks, Boost list + exits + fading-energy filter + rotation + whipsaw + cash week + lower-high exit + rebound rule, no T-bills (managed futures instead of cash)',
    '+ Ignition boost': 'an Ignition in the last 4 weeks also jumps the queue',
    'Top 2 sectors': 'only stocks from the 2 strongest sectors',
    'Top 3 industries': 'only stocks from the 3 strongest industries',
    'Ignition stocks only': 'only stocks with an Ignition in the last 3 months',
    'Repeat gappers': 'only stocks with 2+ big gap-ups in 12 months',
    'Trend leaders near highs': 'only uptrends within 5% of the 52-week high',
    'Semis & AI watchlist': 'only the watchlist names (hindsight)',
    'News gappers only': 'only stocks with a 12%+ news gap in the last 4 weeks',
    'News gappers when SPY up': 'news-gap stocks only while SPY is above its 200-day, else the current picks',
    'Boost only when SPY up': 'current system, news boost switched off while SPY is below its 200-day',
    'News gappers, cash when SPY down': 'news-gap stocks above SPY\'s 200-day, cash (0%) below; no rotation',
    'Top 5 alone': 'the plain stock rule: no boost, exits or rotation',
}


def lab_html(lab=None):
    """The Strategy lab table from data/strategy_backtest.json (scripts/backtest_strategies.py), or ''."""
    if lab is None:
        try:
            with open(LAB_PATH) as f:
                lab = json.load(f)
        except (OSError, ValueError):
            return ''
    periods = lab.get('periods') or {}
    if not periods:
        return ''
    base_name = lab.get('base') or 'Current system'
    keys = list(periods)
    names = list(next(iter(periods.values()))['rows'])
    skip = set(lab.get('hindsight') or [])
    best = {}
    for k in keys:
        cand = [(v.get('annual') or -9, n) for n, v in periods[k]['rows'].items()
                if not v.get('bench') and not v.get('ref') and n not in skip]
        best[k] = max(cand)[1] if cand else None
    head = ''.join(f'<th>{_e(k)}+ /yr</th><th class="hide-sm">after tax</th><th class="hide-sm">worst</th>' for k in keys)
    body = []
    for n in names:
        cells = []
        for k in keys:
            v = periods[k]['rows'].get(n) or {}
            cur = (periods[k]['rows'].get(base_name) or {}).get('annual')
            a = v.get('annual')
            diff = '' if a is None or cur is None or n == base_name or v.get('bench') else \
                f' <span class="{_tone(a - cur)}">({(a - cur) * 100:+.0f})</span>'
            b = ' style="font-weight:700"' if best.get(k) == n else ''
            cells.append(f'<td class="num"{b} title="total {_p(v.get("total"), 0)}">{_p(a)}{diff}</td>'
                         f'<td class="num hide-sm">{_p(v.get("afterTax"))}</td>'
                         f'<td class="num hide-sm neg">{_p(v.get("maxDD"), 0)}</td>')
        row0 = next(iter(periods.values()))['rows'].get(n) or {}
        muted = row0.get('bench') or row0.get('ref')
        label = f'<b>{_e(n)}</b>' if n == base_name else _e(n)
        note = LAB_NOTES.get(n, 'buy and hold' if row0.get('bench') else '')
        body.append(f'<tr{" class=bench" if muted else ""}><td class="l w">{label}<span class="sub">{_e(note)}</span></td>{"".join(cells)}</tr>')
    tax = lab.get('taxRate')
    return ('<style>#lab tr.bench td { color: var(--muted); } #lab td.w { min-width: 210px; } #lab td .sub { max-width: 260px; white-space: normal; }</style>'
            '<section id="lab"><p class="section-label">Strategy lab <span class="hint">new ideas inside the current system '
            '(the live plan\'s own rules: S&P 500 members, Boost list, exits, fading-energy filter, rotation, whipsaw, narrow-market cash week, lower-high exit, rebound rule and no-T-bills swap; only which stocks may be bought changes) · weekly, 0.05% cost · '
            f'to {_e(lab.get("asOf"))}</span></p>'
            '<div class="tablebox"><table><thead><tr><th class="l">Strategy</th>' + head + '</tr></thead><tbody>'
            + ''.join(body) + '</tbody></table></div>'
            '<p class="note">Per-year return from each start to today, before tax (difference vs the current system in points); '
            f'<b>after tax</b> = a regular taxable account, each year\'s gain taxed at {round((tax or 0.35) * 100)}% as short-term '
            '(losses carried forward; buy-and-hold rows taxed once at 20%) - in an IRA / Roth use the before-tax column; '
            'worst = biggest peak-to-trough drop. Bold = best per start, ignoring the watchlist and reference rows. '
            '<b>Caveats:</b> stocks that left the indexes or went bust are missing, which flatters every row, more so from 2000. '
            'The Semis &amp; AI watchlist was picked in 2026 knowing AI won, so its row is hindsight. Rebuilt every 3 months by '
            '<code>scripts/backtest_strategies.py</code>. Not investment advice.</p></section>')


def research_html():
    """The five-year winners research section (documents/winners_research.html,
    a static HTML fragment), or '' when the file is missing."""
    try:
        with open(RESEARCH_PATH) as f:
            return f.read()
    except OSError:
        return ''


def overlay_lib():
    """The shared overlay line chart (CSS + mtlOverlay script) from render_html."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from render_html import OVERLAY_CSS, OVERLAY_JS
    return OVERLAY_CSS + OVERLAY_JS


TRACK_PATH = os.path.join(ROOT, 'data', 'track_record.json')
TRACK_KEYS = ('rotation', 'boost100', 'strategy', 'SPY', 'QQQ')
REPLAY_ONLY = ('plan', 'boost', 'cushion', 'calls', 'cushionCalls', 'monthly', 'monthlyBoost', 'steps', 'guard')


def calendar_years(curve):
    """{year: return} from [[date, value], ...]: each year's last value over the year before's (the first year
    from the first value)."""
    out, prev, cur_y, last = {}, curve[0][1] if curve else None, None, None
    for d, v in curve:
        y = d[:4]
        if cur_y is not None and y != cur_y:
            out[cur_y] = round(last / prev - 1, 4)
            prev = last
        cur_y, last = y, v
    if cur_y is not None:
        out[cur_y] = round(last / prev - 1, 4)
    return out


def with_track_record(scan, path=TRACK_PATH):
    """The track record from the point-in-time backtest (data/track_record.json: the stocks in the S&P 500 at each
    date that have price history - 58% of members in 2000 rising to over 90% since 2020 -, 0.15% slippage, from 2000) instead of the scan's replay, which only knows today's
    index members and so flatters every year. Each backtest line carries on with the replay's own daily moves after
    the backtest ends. Lines with no backtest behind them leave the track record."""
    try:
        with open(path) as f:
            T = json.load(f)
    except (OSError, ValueError):
        return scan
    curves = scan.get('curves') or {}
    if not curves.get('strategy'):
        return scan
    out, C, Y = dict(scan), dict(curves), dict(scan.get('years') or {})
    for k in TRACK_KEYS:
        line = [list(p) for p in (T.get('series') or {}).get(k) or []]
        if not line:
            continue
        end, base = line[-1][0], line[-1][1]
        rep_ = curves.get(k) or []
        anchor = next((v for d, v in reversed(rep_) if d <= end), None)
        if anchor:
            line += [[d, round(base * v / anchor, 4)] for d, v in rep_ if d > end]
        C[k] = line
        Y[k] = calendar_years(line)
    for k in REPLAY_ONLY:
        C.pop(k, None)
        Y.pop(k, None)
    out['curves'], out['years'] = C, Y
    TS = T.get('stats') or {}
    out['track'] = dict(source=T.get('source'), start=T.get('start'), end=T.get('end'), stats=TS)
    if TS.get('strategy'):
        out['stats'] = dict(scan.get('stats') or {}, strategy=dict((scan.get('stats') or {}).get('strategy') or {}, annual=TS['strategy']['annual'], maxDD=TS['strategy']['maxDD']))
    return out


PLAN_HIST_PATH = os.path.join(ROOT, 'data', 'plan_history.json')
def _r4(v):
    return float(f'{v:.5g}') if v else None


PC_DAILY_YEARS = 5   # older than this the chart keeps one close a week (the page stays small; 27 years daily is ~250 KB)


def _week_key(d):
    y, w, _ = date.fromisoformat(d).isocalendar()
    return y, w


def plan_chart_data(scan, path=PLAN_HIST_PATH, timeline=None, live_from=None, plan_values=None, top5=None):
    """The "Where the plan was" chart's data: SPY, gold and bond closes from 2000 (the backtest's own lines in
    data/plan_history.json, carried on after the backtest ends with the scan's last 300 sessions, matched at the last
    day both have), where the default plan was (mtl/plan_history.py: the backtest of today's rules, then the paper
    record's live decisions) and the plan's own value (the same split: the track record's default line, then the live
    paper account) and Boost 100% (the plan's stock list always fully invested, no haven timing: the scan's curve,
    the backtest's line carried on with the live replay by with_track_record). Daily for the last PC_DAILY_YEARS years, one close a week (the week's last) before that.
    None when the file has no closes yet (made before the track refresh wrote them)."""
    try:
        with open(path) as f:
            H = json.load(f)
    except (OSError, ValueError):
        return None
    P = H.get('prices') or {}
    dates = list(P.get('dates') or [])
    if not dates:
        return None
    cols = {k: list(P.get(k) or [None] * len(dates)) for k in ('SPY', 'gold', 'bonds')}
    hv = scan.get('havens') or {}
    hd = hv.get('dates') or []
    if hd and hd[-1] > dates[-1]:
        last = dates[-1]
        for k, t in (('SPY', 'SPY'), ('gold', 'GLD'), ('bonds', 'TLT')):
            live = dict(zip(hd, hv.get(t) or []))
            bt = dict(zip(dates, cols[k]))
            ref = next((d for d in reversed(dates) if bt.get(d) and live.get(d)), None)
            k_ = bt[ref] / live[ref] if ref else None
            cols[k] += [round(live[d] * k_, 4) if (k_ and live.get(d)) else None for d in hd if d > last]
        dates += [d for d in hd if d > last]
    cut = f'{int(dates[-1][:4]) - PC_DAILY_YEARS}{dates[-1][4:]}'
    keep = []
    for i, d in enumerate(dates):
        if d >= cut or i + 1 == len(dates) or _week_key(dates[i + 1]) != _week_key(d):
            keep.append(i)
    if timeline is None:
        sys.path.insert(0, ROOT)
        from mtl import plan_history as ph
        from mtl.calendar_nyse import next_trading_day
        timeline = ph.load()
        ents = [e for e in (ph._load(ph.LEDGER) or {}).get('entries') or [] if e.get('w')]
        live_from = next_trading_day(min(e['d'] for e in ents)).isoformat() if ents else None   # the paper record's first fill
    if plan_values is None:
        sys.path.insert(0, ROOT)
        from mtl import plan_history as ph
        paper = (((scan.get('plan') or {}).get('paper') or {}).get('curve')) or []
        plan_values = ph.values(ph._load(ph.TRACK), ph._load(ph.LEDGER), paper)
    if top5 is None:
        top5 = dict((scan.get('curves') or {}).get('boost100') or [])
    first = dates[keep[0]]
    tl = [[f, *sh] for f, sh in timeline]
    start = max([i for i, r in enumerate(tl) if r[0] <= first] or [0])
    return dict(d=[dates[i] for i in keep], s=[cols['SPY'][i] for i in keep], g=[cols['gold'][i] for i in keep],
                b=[cols['bonds'][i] for i in keep], p=[_r4(plan_values.get(dates[i])) for i in keep],
                k=[_r4(top5.get(dates[i])) for i in keep],
                h=tl[start:], bt=H.get('end'), live=live_from)


PLANCHART_SECTION = r'''<section id="planwhere"><p class="section-label">Where the plan was <span class="hint">the default plan, its stocks alone (Boost 100%), SPY, gold and bonds since 2000, shaded by what the plan held</span></p>
<div class="card pc">
  <div class="pc-bar">
    <span class="seg" id="pc-pre" role="group" aria-label="Range"><button type="button" data-y="1">1Y</button><button type="button" data-y="3">3Y</button><button type="button" data-y="5">5Y</button><button type="button" data-y="10">10Y</button><button type="button" data-y="all">All</button></span>
    <label>Years <select id="pc-from" aria-label="From year"></select></label><label>to <select id="pc-to" aria-label="To year"></select></label>
    <span class="seg" id="pc-scale" role="group" aria-label="Scale"><button type="button" data-v="linear">Linear</button><button type="button" data-v="log">Log</button><button type="button" data-v="shape" title="Each line stretched to its own low and high in the range, to compare turns">Shape</button></span>
  </div>
  <div class="legend pc-legend" id="pc-legend"></div>
  <div class="pc-wrap"><svg class="pc-axis" id="pc-axis" aria-hidden="true"></svg><div class="pc-scroll" id="pc-scroll"><div class="chart" id="pc-chart"></div></div></div>
  <p class="chart-sub" id="pc-note"></p>
</div>
<style>
#planwhere .pc-bar { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; font-size: 0.8rem; color: var(--ink-2); margin-bottom: 6px; }
#planwhere select { font: inherit; padding: 3px 6px; border-radius: 8px; border: 1px solid var(--hairline); background: var(--surface-2); color: var(--ink); }
#planwhere .pc-legend i.ln { width: 16px; height: 3px; border-radius: 2px; background: var(--c); display: inline-block; }
#planwhere .pc-legend i.bd { width: 12px; height: 12px; border-radius: 3px; background: color-mix(in srgb, var(--c) 28%, transparent); border: 1px solid color-mix(in srgb, var(--c) 60%, transparent); display: inline-block; }
#planwhere .pc-legend .sep { width: 1px; height: 14px; background: var(--hairline); }
#planwhere .pc-wrap { display: grid; grid-template-columns: 50px 1fr; position: relative; }
#planwhere .pc-axis { width: 50px; display: block; overflow: visible; }
#planwhere .pc-axis text, #planwhere .pc-x text { font-size: 11px; fill: var(--muted); font-family: ui-monospace, monospace; }
#planwhere .pc-scroll { overflow-x: auto; overflow-y: hidden; -webkit-overflow-scrolling: touch; }
#planwhere .pc-scroll .chart svg { width: auto; max-width: none; }
#planwhere .band { stroke: none; }
#planwhere .pl { fill: none; stroke-width: 2; stroke-linejoin: round; }
#planwhere .pl.spy { stroke-width: 2.2; }
#planwhere .pl.plan { stroke-width: 2.8; }
#planwhere .pl.top5 { stroke-width: 1.8; stroke-dasharray: 6 4; }
#planwhere .pc-legend i.ln.dash { background: repeating-linear-gradient(90deg, var(--c) 0 6px, transparent 6px 9px); }
#planwhere .tip .row i.dash { background: repeating-linear-gradient(90deg, var(--c) 0 4px, transparent 4px 6px); }
#planwhere .pc-legend i.ln.thick { height: 4px; }
#planwhere .tip .held { margin-top: 5px; padding-top: 5px; border-top: 1px solid color-mix(in srgb, var(--bg) 30%, transparent); white-space: normal; max-width: 220px; }
#planwhere .tip .row i.bd { width: 10px; height: 10px; border-radius: 2px; }
</style>
<script type="application/json" id="pc-data">__PCDATA__</script>
<script>
(function () {
  var $ = function (id) { return document.getElementById(id); }, NS = 'http://www.w3.org/2000/svg';
  var P = JSON.parse($('pc-data').textContent), DAY = 864e5;
  var T = P.d.map(function (d) { return Date.parse(d + 'T12:00:00Z'); });
  var LINES = [['p', 'Plan', 'var(--ink)', 'plan'], ['k', 'Boost 100% (Top 5)', 'var(--ink-2)', 'top5'], ['s', 'SPY', 'var(--pc-stocks)', 'spy'], ['g', 'Gold', 'var(--pc-gold)', 'gold'], ['b', 'Bonds', 'var(--pc-bonds)', 'bonds']];
  var HIDE = {};
  try { HIDE = JSON.parse(localStorage.getItem('nibii-pc-hide') || '{}') || {}; } catch (e) {}
  var KINDS = ['stocks', 'gold', 'bonds', 'cash', 'futures'], KNAME = { stocks: 'Stocks', gold: 'Gold', bonds: 'Bonds', cash: 'Cash', futures: 'Managed futures' };
  var HT = P.h.map(function (r) { return Date.parse(r[0] + 'T12:00:00Z'); });
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var pre = '3', scale = 'auto', from = null, to = null;   // auto: log over 5 years (the plan's line dwarfs the others), linear below
  try { pre = localStorage.getItem('nibii-pc-range') || '3'; scale = localStorage.getItem('nibii-pc-scale') || 'auto'; } catch (e) {}
  function el(n, a) { var e = document.createElementNS(NS, n); for (var k in a) e.setAttribute(k, a[k]); return e; }
  function fmt(t) { var d = new Date(t); return MON[d.getUTCMonth()] + ' ' + d.getUTCDate() + ', ' + d.getUTCFullYear(); }
  function pct(v) { if (Math.abs(v) < 0.05) return '0%'; return (v > 0 ? '+' : '−') + Math.abs(v).toFixed(v > -10 && v < 10 ? 1 : 0) + '%'; }
  function chg(ix) { var x = ix / 100; return ix >= 300 ? '×' + (x >= 100 ? Math.round(x).toLocaleString() : x.toFixed(x >= 10 ? 0 : 1).replace(/\.0$/, '')) : pct(ix - 100); }   // 3x and up as a multiple
  function mainKind(r) { var k = 0; for (var i = 1; i < 6; i++) if (r[i] > r[k + 1]) k = i - 1; return KINDS[k]; }
  function heldAt(t) { var lo = -1, hi = HT.length - 1; while (lo < hi) { var m = (lo + hi + 1) >> 1; if (HT[m] < t) lo = m; else hi = m - 1; } return lo >= 0 ? P.h[lo] : null; }
  var y0 = new Date(T[0]).getUTCFullYear(), yN = new Date(T[T.length - 1]).getUTCFullYear();
  ['pc-from', 'pc-to'].forEach(function (id) { for (var y = y0; y <= yN; y++) { var o = document.createElement('option'); o.value = o.textContent = y; $(id).appendChild(o); } });
  function setPreset(p) {
    pre = p; to = T[T.length - 1];
    from = p === 'all' ? T[0] : Math.max(T[0], to - (+p) * 365.25 * DAY);
    try { localStorage.setItem('nibii-pc-range', p); } catch (e) {}
  }
  function legend() {
    var h = LINES.map(function (l) { return '<button type="button" class="lg" data-k="' + l[0] + '" aria-pressed="' + String(!HIDE[l[0]]) + '"><i class="ln' + (l[0] === 'p' ? ' thick' : l[0] === 'k' ? ' dash' : '') + '" style="--c:' + l[2] + '"></i>' + l[1] + '</button>'; }).join('') + '<span class="sep" aria-hidden="true"></span><span class="muted">Plan held:</span>' +
      KINDS.map(function (k) { return '<span><i class="bd" style="--c:var(--pc-' + k + ')"></i>' + KNAME[k] + '</span>'; }).join('');
    $('pc-legend').innerHTML = h;
  }
  function draw() {
    document.querySelectorAll('#pc-pre button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-y') === pre)); });
    var span0 = (Math.min(to, T[T.length - 1]) - Math.max(from, T[0])) / (365.25 * DAY), eff = scale === 'auto' ? (span0 > 5 ? 'log' : 'linear') : scale;
    document.querySelectorAll('#pc-scale button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === eff)); });
    $('pc-from').value = new Date(from).getUTCFullYear(); $('pc-to').value = new Date(to).getUTCFullYear();
    var i0 = 0, i1 = T.length - 1;
    while (i0 < T.length - 1 && T[i0] < from) i0++;
    while (i1 > 0 && T[i1] > to) i1--;
    if (i1 <= i0) return;
    var box = $('pc-chart'), scr = $('pc-scroll'); box.innerHTML = '';
    var span = (T[i1] - T[i0]) / (365.25 * DAY), vw = Math.max(280, scr.clientWidth);
    var W = Math.round(Math.max(vw, span > 3 ? span * 110 : 0)), H = Math.round(Math.min(360, Math.max(230, vw * 0.48))), m = { t: 10, b: 24, r: 10 };
    // each line as % change from its first close in the range
    var ser = LINES.filter(function (l) { return !HIDE[l[0]] && P[l[0]]; }).map(function (l) {
      var a = P[l[0]], base = null, pts = [];
      for (var i = i0; i <= i1; i++) { if (a[i] == null) continue; if (base === null) base = a[i]; pts.push([T[i], a[i] / base * 100, i]); }
      return { k: l[0], name: l[1], c: l[2], cls: l[3], pts: pts };
    }).filter(function (s) { return s.pts.length; });
    // p[3] is what gets plotted: the % change, or with Shape each line stretched to its own low (0) and high (100) in the range,
    // on a log scale so a 10% move is the same height early and late in a long range
    var shape = eff === 'shape';
    ser.forEach(function (s) {
      var mn = Infinity, mx = -Infinity;
      s.pts.forEach(function (p) { var v = Math.log(p[1]); mn = Math.min(mn, v); mx = Math.max(mx, v); });
      s.pts.forEach(function (p) { p[3] = !shape ? p[1] : mx > mn ? (Math.log(p[1]) - mn) / (mx - mn) * 100 : 50; });
    });
    var lo = Infinity, hi = -Infinity;
    ser.forEach(function (s) { s.pts.forEach(function (p) { lo = Math.min(lo, p[3]); hi = Math.max(hi, p[3]); }); });
    if (!ser.length) return;
    var log = eff === 'log', f = log ? Math.log : function (v) { return v; };
    var ticks = [];
    if (shape) { lo = 0; hi = 100; ticks = [0, 50, 100]; }
    else {
    if (log) {   // 1-2-5 steps, thinned to at most 8
      for (var e10 = Math.floor(Math.log10(lo)); e10 <= Math.ceil(Math.log10(hi)); e10++) [1, 2, 5].forEach(function (q) { var v = q * Math.pow(10, e10); if (v >= lo * 0.92 && v <= hi * 1.08) ticks.push(v); });
      while (ticks.length > 8) ticks = ticks.filter(function (v, j) { return j % 2 === 0; });
    }
    if (!log || ticks.length < 3) { ticks = []; var st = Math.pow(10, Math.floor(Math.log10((hi - lo) / 4 || 1))); st = (hi - lo) / st > 20 ? st * 5 : (hi - lo) / st > 8 ? st * 2 : st; for (var v = Math.ceil(lo / st) * st; v <= hi; v += st) ticks.push(v); }
    }
    var ya = f(Math.min(lo, ticks[0])), yb = f(Math.max(hi, ticks[ticks.length - 1]));
    function X(t) { return (t - T[i0]) / (T[i1] - T[i0] || 1) * (W - m.r) ; }
    function Y(v) { return m.t + (1 - (f(v) - ya) / (yb - ya || 1)) * (H - m.t - m.b); }
    var svg = el('svg', { width: W, height: H, viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': 'SPY, gold and bonds from ' + fmt(T[i0]) + ' to ' + fmt(T[i1]) + ', shaded by what the default plan held' });
    // bands: what the plan held after each close, until its next change
    var bands = el('g', {});
    P.h.forEach(function (r, k) {
      var a = Math.max(HT[k], T[i0]), b = Math.min(k + 1 < HT.length ? HT[k + 1] : T[i1], T[i1]);
      if (b <= a) return;
      var kind = mainKind(r);
      bands.appendChild(el('rect', { class: 'band', x: X(a).toFixed(1), y: m.t, width: Math.max(0.5, X(b) - X(a)).toFixed(1), height: H - m.t - m.b, style: 'fill:var(--pc-' + kind + ');fill-opacity:' + (kind === 'stocks' ? 0.1 : 0.2) }));
    });
    svg.appendChild(bands);
    var g = el('g', { class: 'grid' });
    ticks.forEach(function (v) { g.appendChild(el('line', { x1: 0, x2: W - m.r, y1: Y(v), y2: Y(v) })); });
    svg.appendChild(g);
    if (!shape) svg.appendChild(el('line', { class: 'base', x1: 0, x2: W - m.r, y1: Y(100), y2: Y(100) }));
    var xg = el('g', { class: 'pc-x' }), d0 = new Date(T[i0]), d1 = new Date(T[i1]);
    if (span > 2) { for (var yr = d0.getUTCFullYear() + 1; yr <= d1.getUTCFullYear(); yr++) { var t0 = Date.UTC(yr, 0, 1), tx = el('text', { x: X(t0), y: H - 6, 'text-anchor': 'middle' }); tx.textContent = yr; xg.appendChild(tx); xg.appendChild(el('line', { x1: X(t0), x2: X(t0), y1: H - m.b, y2: H - m.b + 4, style: 'stroke:var(--muted)' })); } }
    else { for (var mo = new Date(Date.UTC(d0.getUTCFullYear(), d0.getUTCMonth() + 1, 1)); mo <= d1; mo = new Date(Date.UTC(mo.getUTCFullYear(), mo.getUTCMonth() + (span > 1 ? 2 : 1), 1))) { var tm = el('text', { x: X(mo.getTime()), y: H - 6, 'text-anchor': 'middle' }); tm.textContent = MON[mo.getUTCMonth()] + (mo.getUTCMonth() === 0 ? ' ' + String(mo.getUTCFullYear()).slice(2) : ''); xg.appendChild(tm); } }
    svg.appendChild(xg);
    ser.slice().reverse().forEach(function (s) { svg.appendChild(el('path', { class: 'pl ' + s.cls, d: s.pts.map(function (p, j) { return (j ? 'L' : 'M') + X(p[0]).toFixed(1) + ' ' + Y(p[3]).toFixed(1); }).join(''), style: 'stroke:' + s.c })); });
    var cross = el('line', { class: 'cross', y1: m.t, y2: H - m.b, visibility: 'hidden' }); svg.appendChild(cross);
    var dots = ser.map(function (s) { var c = el('circle', { class: 'dotm', r: 4, style: 'fill:' + s.c, visibility: 'hidden' }); svg.appendChild(c); return c; });
    var tip = document.createElement('div'); tip.className = 'tip'; tip.hidden = true;
    box.appendChild(svg); $('pc-wrap-tip') && $('pc-wrap-tip').remove(); tip.id = 'pc-wrap-tip'; document.querySelector('#planwhere .pc-wrap').appendChild(tip);
    // the y axis stays put while the chart scrolls sideways
    var ax = $('pc-axis'); ax.innerHTML = ''; ax.setAttribute('height', H); ax.setAttribute('viewBox', '0 0 50 ' + H);
    ticks.forEach(function (v) { var t = el('text', { x: 44, y: Y(v) + 4, 'text-anchor': 'end' }); t.textContent = shape ? (v === 100 ? 'High' : v === 0 ? 'Low' : 'Mid') : chg(v); ax.appendChild(t); });
    function at(s, t) { var a = 0, b = s.pts.length - 1; if (t < s.pts[0][0]) return null; while (a < b) { var mid = (a + b + 1) >> 1; if (s.pts[mid][0] <= t) a = mid; else b = mid - 1; } return s.pts[a]; }
    function move(e) {
      var r = svg.getBoundingClientRect(), px = (e.clientX - r.left) / r.width * W, t = T[i0] + px / (W - m.r) * (T[i1] - T[i0]);
      var k = i0; while (k < i1 && T[k + 1] <= t) k++; var tt = T[k], sx = X(tt);
      cross.setAttribute('x1', sx); cross.setAttribute('x2', sx); cross.setAttribute('visibility', 'visible');
      tip.textContent = ''; var hd = document.createElement('div'); hd.textContent = fmt(tt); hd.style.marginBottom = '4px'; tip.appendChild(hd);
      ser.forEach(function (s, j) {
        var p = at(s, tt), row = document.createElement('div'); row.className = 'row';
        var key = document.createElement('i'); key.style.setProperty('--c', s.k === 'p' || s.k === 'k' ? 'var(--bg)' : s.c); if (s.k === 'k') key.className = 'dash'; row.appendChild(key);   // the plan's line is ink: on the ink tooltip its key is the background colour
        var b = document.createElement('b'); b.textContent = p ? chg(p[1]) : '–'; row.appendChild(b);
        row.appendChild(document.createTextNode(' ' + s.name)); tip.appendChild(row);
        if (p) { dots[j].setAttribute('cx', X(p[0])); dots[j].setAttribute('cy', Y(p[3])); dots[j].setAttribute('visibility', 'visible'); } else dots[j].setAttribute('visibility', 'hidden');
      });
      var hr = heldAt(tt), hdv = document.createElement('div'); hdv.className = 'held';
      if (hr) {
        var parts = KINDS.map(function (kk, q) { return [kk, hr[q + 1]]; }).filter(function (x) { return x[1] > 0.004; });
        var txt = parts.map(function (x) { return KNAME[x[0]].toLowerCase() + (parts.length > 1 ? ' ' + Math.round(x[1] * 100) + '%' : ''); }).join(', ');
        hdv.textContent = 'Plan held: ' + txt.charAt(0).toUpperCase() + txt.slice(1);
      } else hdv.textContent = 'Plan held: –';
      tip.appendChild(hdv);
      tip.hidden = false;
      var wrap = document.querySelector('#planwhere .pc-wrap').getBoundingClientRect(), bx = r.left - wrap.left + sx / W * r.width, left = bx + 14;
      if (left + tip.offsetWidth > wrap.width) left = bx - tip.offsetWidth - 14;
      tip.style.left = Math.max(0, left) + 'px'; tip.style.top = '8px';
    }
    svg.addEventListener('pointermove', move);
    svg.addEventListener('pointerleave', function () { tip.hidden = true; cross.setAttribute('visibility', 'hidden'); dots.forEach(function (d) { d.setAttribute('visibility', 'hidden'); }); });
    scr.scrollLeft = scr.scrollWidth;
  }
  $('pc-pre').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; setPreset(b.getAttribute('data-y')); draw(); };
  $('pc-legend').onclick = function (e) {
    var b = e.target.closest('button[data-k]'); if (!b) return;
    var k = b.getAttribute('data-k'), shown = LINES.filter(function (l) { return !HIDE[l[0]]; }).length;
    if (!HIDE[k] && shown <= 1) return;   // keep at least one line
    if (HIDE[k]) delete HIDE[k]; else HIDE[k] = 1;
    try { localStorage.setItem('nibii-pc-hide', JSON.stringify(HIDE)); } catch (x) {}
    legend(); draw();
  };
  $('pc-scale').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; scale = b.getAttribute('data-v'); try { localStorage.setItem('nibii-pc-scale', scale); } catch (x) {} draw(); };
  function years() {
    var a = +$('pc-from').value, b = +$('pc-to').value;
    if (b < a) { var c = a; a = b; b = c; }
    pre = ''; from = Math.max(T[0], Date.UTC(a, 0, 1)); to = Math.min(T[T.length - 1], Date.UTC(b, 11, 31, 23));
    draw();
  }
  $('pc-from').onchange = years; $('pc-to').onchange = years;
  var LIVE = P.live ? Date.parse(P.live + 'T12:00:00Z') : null;
  $('pc-note').textContent = 'Lines: the plan\'s value, Boost 100% (dashed: the same stock list always fully invested, never in a haven) and daily closes as % change from the start of the range (×3 and up as a multiple; one close a week before ' + (yN - __DAILY_YEARS__) + '). Gold before Nov 2004 and bonds before Jul 2002 are the gold futures and Treasury fund the backtest used. Shading: what the default plan held after each close' +
    (LIVE ? ', the backtest of today\'s rules until ' + fmt(LIVE) + ', then the paper record\'s live decisions' : ', from the backtest of today\'s rules') + '. Shape stretches each line to its own low and high in the range (in % moves), so turns line up whatever the size of the move; the tooltip still shows the real change. Hover or tap for the day; long ranges scroll sideways.';
  legend(); setPreset(pre === '' ? '3' : pre); draw();
  var rt; window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(draw, 150); });
})();
</script></section>
'''


def plan_chart_html(scan):
    """The "Where the plan was" card (PLANCHART_SECTION), or '' without the closes in data/plan_history.json."""
    try:
        data = plan_chart_data(scan)
    except Exception as e:   # the chart is information only: a bad file must not stop the page
        print(f'  plan chart skipped: {e}', file=sys.stderr)
        return ''
    if not data:
        return ''
    return (PLANCHART_SECTION.replace('__DAILY_YEARS__', str(PC_DAILY_YEARS))
            .replace('__PCDATA__', json.dumps(data, separators=(',', ':')).replace('</', '<\\/')))


WORLD_PATH = os.path.join(ROOT, 'data', 'world_trend.json')
FITWORLD_PATH = os.path.join(ROOT, 'data', 'market_fitness_world.json')
WORLD_SECTION = r'''<section id="world"><p class="section-label">World markets <span class="hint">the S&amp;P 500 next to __WMNEXT__, each in its own currency · information only</span></p>
<div class="card wm">
  <div class="wm-bar">
    <span class="seg" id="wm-pre" role="group" aria-label="Range"><button type="button" data-y="1">1Y</button><button type="button" data-y="3">3Y</button><button type="button" data-y="5">5Y</button><button type="button" data-y="10">10Y</button><button type="button" data-y="all">All</button></span>
    <span class="seg" id="wm-scale" role="group" aria-label="Scale"><button type="button" data-v="linear">Linear</button><button type="button" data-v="log">Log</button><button type="button" data-v="shape" title="Each line stretched to its own low and high in the range, to compare turns">Shape</button><button type="button" data-v="rel" title="Each index divided by the S&amp;P 500: rising means beating it">vs S&amp;P 500</button></span>
  </div>
  <div class="legend" id="wm-legend"></div>
  <div class="wm-wrap"><div class="chart" id="wm-chart"></div></div>
  <p class="chart-sub" id="wm-note"></p>
</div>
__WMTABLE__
__WMFIT__
<style>
#world { --wm-0: #4a8ee0; --wm-1: #e0a43a; --wm-2: #d55181; --wm-3: #9277e6; --wm-4: #3fb8a0; --wm-5: #9aa86a; --wm-6: #e5605a; --wm-7: #f2d03b; --wm-8: #4fd1e8; --wm-9: #c3c2b7; --wm-10: #ff8a3d; }
:root[data-mtl-theme="light"] #world { --wm-0: #2a78d6; --wm-1: #b7791f; --wm-2: #c2457a; --wm-3: #6d44d4; --wm-4: #13866f; --wm-5: #6b7a33; --wm-6: #c43232; --wm-7: #8a6d00; --wm-8: #0a8aa3; --wm-9: #52514e; --wm-10: #c2500a; }
#world .wm-bar { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; margin-bottom: 6px; }
#world .wm-wrap { position: relative; }
#world .legend i.ln { width: 16px; height: 3px; border-radius: 2px; background: var(--c); display: inline-block; }
#world .wl { fill: none; stroke-width: 1.8; stroke-linejoin: round; }
#world .wl.us { stroke-width: 2.6; }
#world .wm-x text, #world .wm-y text { font-size: 11px; fill: var(--muted); font-family: ui-monospace, monospace; }
#world .tablebox { margin-top: 12px; }
#world td.w { min-width: 150px; white-space: normal; }
#world td.m { min-width: 220px; max-width: 380px; white-space: normal; font-size: 0.78rem; color: var(--ink-2); }
#world .sw { display: inline-block; width: 10px; height: 10px; border-radius: 2px; background: var(--c); margin-right: 6px; vertical-align: -1px; }
#world .tr-up { color: var(--pos); font-weight: 600; } #world .tr-down { color: var(--neg); font-weight: 600; } #world .tr-mixed { color: var(--muted); font-weight: 600; }
#world svg.sp { width: 96px; height: 24px; display: block; overflow: visible; }
#world svg.sp polyline { fill: none; stroke: var(--ink-2); stroke-width: 1.5; }
#world svg.sp line { stroke: var(--grid); stroke-width: 1; stroke-dasharray: 2 2; }
</style>
<script type="application/json" id="wm-data">__WMDATA__</script>
<script>
(function () {
  var $ = function (id) { return document.getElementById(id); }, NS = 'http://www.w3.org/2000/svg';
  var P = JSON.parse($('wm-data').textContent), DAY = 864e5;
  var T = P.d.map(function (d) { return Date.parse(d + 'T12:00:00Z'); });
  var M = P.markets.map(function (m, j) { m.c = 'var(--wm-' + j + ')'; return m; });
  var US = M.filter(function (m) { return m.t === '^GSPC'; })[0];
  var ON = {}; M.forEach(function (m) { ON[m.t] = !!m.on; });
  var pre = '10', scale = 'log';
  try { var s = JSON.parse(localStorage.getItem('nibii-wm-on') || 'null'); if (s) for (var k in s) if (k in ON) ON[k] = !!s[k]; pre = localStorage.getItem('nibii-wm-range') || '10'; scale = localStorage.getItem('nibii-wm-scale') || 'log'; } catch (e) {}
  if (scale === 'rel' && !US) scale = 'log';
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function el(n, a) { var e = document.createElementNS(NS, n); for (var k in a) e.setAttribute(k, a[k]); return e; }
  function fmt(t) { var d = new Date(t); return MON[d.getUTCMonth()] + ' ' + d.getUTCDate() + ', ' + d.getUTCFullYear(); }
  function pct(v) { if (Math.abs(v) < 0.05) return '0%'; return (v > 0 ? '+' : '−') + Math.abs(v).toFixed(Math.abs(v) < 10 ? 1 : 0) + '%'; }
  function legend() {
    $('wm-legend').innerHTML = M.map(function (m) { return '<button type="button" class="lg" data-k="' + m.t + '" aria-pressed="' + String(ON[m.t]) + '"><i class="ln" style="--c:' + m.c + '"></i>' + m.name + '</button>'; }).join('');
  }
  function draw() {
    document.querySelectorAll('#wm-pre button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-y') === pre)); });
    document.querySelectorAll('#wm-scale button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-v') === scale)); });
    var i1 = T.length - 1, from = pre === 'all' ? T[0] : T[i1] - (+pre) * 365.25 * DAY, i0 = 0;
    while (i0 < i1 && T[i0] < from) i0++;
    var rel = scale === 'rel', shape = scale === 'shape', log = scale === 'log';
    var ser = M.filter(function (m) { return ON[m.t]; }).map(function (m) {
      var pts = [], base = null;
      for (var i = i0; i <= i1; i++) {
        var v = m.v[i]; if (v == null) continue;
        if (rel) { if (US.v[i] == null) continue; v = v / US.v[i]; }
        if (base === null) base = v;
        pts.push([T[i], v / base * 100, i]);
      }
      var mn = Infinity, mx = -Infinity;
      pts.forEach(function (p) { var l = Math.log(p[1]); mn = Math.min(mn, l); mx = Math.max(mx, l); });
      pts.forEach(function (p) { p[3] = !shape ? p[1] : mx > mn ? (Math.log(p[1]) - mn) / (mx - mn) * 100 : 50; });
      return { m: m, pts: pts };
    }).filter(function (s) { return s.pts.length > 1; });
    var box = $('wm-chart'); box.innerHTML = '';
    if (!ser.length) return;
    var W = Math.max(280, box.clientWidth), H = Math.round(Math.min(340, Math.max(220, W * 0.42))), m = { l: 46, t: 10, b: 24, r: 8 };
    var lo = Infinity, hi = -Infinity;
    ser.forEach(function (s) { s.pts.forEach(function (p) { lo = Math.min(lo, p[3]); hi = Math.max(hi, p[3]); }); });
    var f = log ? Math.log : function (v) { return v; }, ticks = [];
    if (shape) { lo = 0; hi = 100; ticks = [0, 50, 100]; }
    else {
      if (log) { for (var e10 = Math.floor(Math.log10(lo)); e10 <= Math.ceil(Math.log10(hi)); e10++) [1, 2, 5].forEach(function (q) { var v = q * Math.pow(10, e10); if (v >= lo * 0.92 && v <= hi * 1.08) ticks.push(v); }); }
      if (!log || ticks.length < 3) { ticks = []; var st = Math.pow(10, Math.floor(Math.log10((hi - lo) / 4 || 1))); st = (hi - lo) / st > 20 ? st * 5 : (hi - lo) / st > 8 ? st * 2 : st; for (var v = Math.ceil(lo / st) * st; v <= hi; v += st) ticks.push(v); }
    }
    var ya = f(Math.min(lo, ticks[0])), yb = f(Math.max(hi, ticks[ticks.length - 1]));
    function X(t) { return m.l + (t - T[i0]) / (T[i1] - T[i0] || 1) * (W - m.l - m.r); }
    function Y(v) { return m.t + (1 - (f(v) - ya) / (yb - ya || 1)) * (H - m.t - m.b); }
    var svg = el('svg', { width: W, height: H, viewBox: '0 0 ' + W + ' ' + H, role: 'img', 'aria-label': 'World stock indexes from ' + fmt(T[i0]) + ' to ' + fmt(T[i1]) });
    var g = el('g', { class: 'grid' }), ya_ = el('g', { class: 'wm-y' });
    ticks.forEach(function (v) {
      g.appendChild(el('line', { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v) }));
      var tx = el('text', { x: m.l - 6, y: Y(v) + 4, 'text-anchor': 'end' }); tx.textContent = shape ? (v === 100 ? 'High' : v === 0 ? 'Low' : 'Mid') : pct(v - 100); ya_.appendChild(tx);
    });
    svg.appendChild(g); svg.appendChild(ya_);
    if (!shape) svg.appendChild(el('line', { class: 'base', x1: m.l, x2: W - m.r, y1: Y(100), y2: Y(100) }));
    var xg = el('g', { class: 'wm-x' }), d0 = new Date(T[i0]), d1 = new Date(T[i1]), span = (T[i1] - T[i0]) / (365.25 * DAY);
    if (span > 2) { var stp = Math.max(1, Math.ceil(span * 40 / (W - m.l - m.r))); for (var yr = d0.getUTCFullYear() + 1; yr <= d1.getUTCFullYear(); yr += 1) { if (yr % stp) continue; var tx = el('text', { x: X(Date.UTC(yr, 0, 1)), y: H - 6, 'text-anchor': 'middle' }); tx.textContent = yr; xg.appendChild(tx); } }
    else { for (var mo = new Date(Date.UTC(d0.getUTCFullYear(), d0.getUTCMonth() + 1, 1)); mo <= d1; mo = new Date(Date.UTC(mo.getUTCFullYear(), mo.getUTCMonth() + (span > 1 ? 3 : 2), 1))) { var tm = el('text', { x: X(mo.getTime()), y: H - 6, 'text-anchor': 'middle' }); tm.textContent = MON[mo.getUTCMonth()] + (mo.getUTCMonth() === 0 ? ' ' + String(mo.getUTCFullYear()).slice(2) : ''); xg.appendChild(tm); } }
    svg.appendChild(xg);
    ser.slice().reverse().forEach(function (s) { svg.appendChild(el('path', { class: 'wl' + (s.m.t === '^GSPC' ? ' us' : ''), d: s.pts.map(function (p, j) { return (j ? 'L' : 'M') + X(p[0]).toFixed(1) + ' ' + Y(p[3]).toFixed(1); }).join(''), style: 'stroke:' + s.m.c })); });
    var cross = el('line', { class: 'cross', y1: m.t, y2: H - m.b, visibility: 'hidden' }); svg.appendChild(cross);
    var dots = ser.map(function (s) { var c = el('circle', { class: 'dotm', r: 4, style: 'fill:' + s.m.c, visibility: 'hidden' }); svg.appendChild(c); return c; });
    box.appendChild(svg);
    var tip = $('wm-tip'); if (!tip) { tip = document.createElement('div'); tip.className = 'tip'; tip.id = 'wm-tip'; tip.hidden = true; document.querySelector('#world .wm-wrap').appendChild(tip); }
    function at(s, i) { var a = 0, b = s.pts.length - 1; if (i < s.pts[0][2]) return null; while (a < b) { var mid = (a + b + 1) >> 1; if (s.pts[mid][2] <= i) a = mid; else b = mid - 1; } return s.pts[a]; }
    svg.addEventListener('pointermove', function (e) {
      var r = svg.getBoundingClientRect(), px = (e.clientX - r.left) / r.width * W, t = T[i0] + (px - m.l) / (W - m.l - m.r) * (T[i1] - T[i0]);
      var k = i0; while (k < i1 && T[k + 1] <= t) k++;
      var sx = X(T[k]); cross.setAttribute('x1', sx); cross.setAttribute('x2', sx); cross.setAttribute('visibility', 'visible');
      tip.textContent = ''; var hd = document.createElement('div'); hd.textContent = 'Week to ' + fmt(T[k]) + (rel ? ' · vs the S&P 500' : ''); hd.style.marginBottom = '4px'; tip.appendChild(hd);
      ser.map(function (s, j) { return [s, j, at(s, k)]; }).sort(function (a, b) { return (b[2] ? b[2][1] : -1e9) - (a[2] ? a[2][1] : -1e9); }).forEach(function (x) {
        var s = x[0], p = x[2], row = document.createElement('div'); row.className = 'row';
        var key = document.createElement('i'); key.style.setProperty('--c', s.m.c); row.appendChild(key);
        var b = document.createElement('b'); b.textContent = p ? pct(p[1] - 100) : '–'; row.appendChild(b);
        row.appendChild(document.createTextNode(' ' + s.m.name)); tip.appendChild(row);
        if (p) { dots[x[1]].setAttribute('cx', X(p[0])); dots[x[1]].setAttribute('cy', Y(p[3])); dots[x[1]].setAttribute('visibility', 'visible'); } else dots[x[1]].setAttribute('visibility', 'hidden');
      });
      tip.hidden = false;
      var wr = document.querySelector('#world .wm-wrap').getBoundingClientRect(), bx = r.left - wr.left + sx / W * r.width, left = bx + 14;
      if (left + tip.offsetWidth > wr.width) left = bx - tip.offsetWidth - 14;
      tip.style.left = Math.max(0, left) + 'px'; tip.style.top = '8px';
    });
    svg.addEventListener('pointerleave', function () { tip.hidden = true; cross.setAttribute('visibility', 'hidden'); dots.forEach(function (d) { d.setAttribute('visibility', 'hidden'); }); });
  }
  $('wm-pre').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; pre = b.getAttribute('data-y'); try { localStorage.setItem('nibii-wm-range', pre); } catch (x) {} draw(); };
  $('wm-scale').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; scale = b.getAttribute('data-v'); if (scale === 'rel' && !US) scale = 'log'; try { localStorage.setItem('nibii-wm-scale', scale); } catch (x) {} draw(); };
  $('wm-legend').onclick = function (e) {
    var b = e.target.closest('button[data-k]'); if (!b) return;
    var k = b.getAttribute('data-k'), shown = M.filter(function (m) { return ON[m.t]; }).length;
    if (ON[k] && shown <= 1) return;
    ON[k] = !ON[k]; try { localStorage.setItem('nibii-wm-on', JSON.stringify(ON)); } catch (x) {}
    legend(); draw();
  };
  $('wm-note').textContent = 'Weekly closes of each stock index as % change from the start of the range, in its own currency and without dividends (price indexes; the DAX already includes them). Log: the same % move is the same height early and late. Shape: each line stretched to its own low and high in the range, to compare turns. vs S&P 500: each index divided by the S&P 500, so a rising line is beating it. Tap the names to add or remove markets; hover or tap for the week. Prices to ' + fmt(T[T.length - 1]) + '.';
  legend(); draw();
  var rt; window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(draw, 150); });
})();
</script>
</section>
'''
WM_TREND = {'up': ('Up', 'above a rising 200-day average'), 'down': ('Down', 'below a falling 200-day average'),
            'mixed': ('Mixed', 'the 200-day average and the price disagree')}
WM_CHOICE = {'plan': 'the full plan', 'pick': 'a simple 12-month pick', 'index': 'the index'}


def _wm_pc(x, d=1):
    return '–' if x is None else f'<span class="{"pos" if x > 0 else "neg" if x < 0 else ""}">{x * 100:+.{d}f}%</span>'


def _wm_table(W):
    """The trend table under the world chart: one row per index."""
    ms = [m for m in W.get('markets') or [] if m.get('trend')]
    if not ms:
        return ''
    us = next((m['trend'] for m in ms if m['t'] == '^GSPC'), None)
    rows = []
    for j, m in enumerate(W['markets']):
        tr = m.get('trend')
        if not tr:
            continue
        lab, why = WM_TREND.get(tr.get('trend'), ('–', ''))
        vs = None if not us or tr.get('m12') is None or us.get('m12') is None or m['t'] == '^GSPC' else (1 + tr['m12']) / (1 + us['m12']) - 1
        rows.append(f'<tr><td class="l w"><i class="sw" style="--c:var(--wm-{j})"></i><b>{_e(m["name"])}</b> <span class="muted">{_e(m["country"])}</span></td>'
                    f'<td class="l"><span class="tr-{_e(tr.get("trend"))}" title="{_e(why)}">{lab}</span></td>'
                    f'<td class="num hide-sm">{_wm_pc(tr.get("m1"))}</td><td class="num">{_wm_pc(tr.get("m6"))}</td><td class="num">{_wm_pc(tr.get("m12"))}</td>'
                    f'<td class="num">{"–" if m["t"] == "^GSPC" else _wm_pc(vs)}</td><td class="num hide-sm">{_wm_pc(tr.get("vsMa"))}</td><td class="num hide-sm">{_wm_pc(tr.get("offHigh"))}</td></tr>')
    return ('<div class="tablebox"><table><thead><tr><th class="l">Index</th><th class="l">Trend</th><th class="hide-sm">1 month</th><th>6 months</th><th>12 months</th>'
            '<th>12 months vs S&amp;P 500</th><th class="hide-sm">vs 200-day avg</th><th class="hide-sm">Off 1-year high</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>'
            '<p class="note">Trend: <b>Up</b> above a rising 200-day average, <b>Down</b> below a falling one, <b>Mixed</b> otherwise. '
            '12 months vs S&amp;P 500: how far the index is ahead of (+) or behind (−) the S&amp;P 500 over the year, each in its own currency.</p>')


def _wm_spark(vals):
    """A small line of one market's good doublers a month by review year, scaled to its own range."""
    pts = [(y, v) for y, v in vals if v is not None]
    if len(pts) < 2:
        return ''
    lo, hi = min(v for _, v in pts), max(v for _, v in pts)
    n = len(pts) - 1
    xy = ' '.join(f'{2 + i / n * 92:.1f},{22 - (0.5 if hi == lo else (v - lo) / (hi - lo)) * 20:.1f}' for i, (_, v) in enumerate(pts))
    title = ' · '.join(f'{y}: {v:.1f}' for y, v in pts)
    return f'<svg class="sp" viewBox="0 0 96 24" role="img" aria-label="{_e(title)}"><title>{_e(title)}</title><polyline points="{xy}"/></svg>'


def _wm_fit(F):
    """The runner-quality table: the latest yearly market-fitness readings of each market."""
    ms = F.get('markets') or []
    if not ms:
        return ''
    gate, good = F.get('gate', 0.25), F.get('good', 2.0)
    p0 = lambda x: '–' if x is None else f'{x * 100:.0f}%'
    rows, yr = [], None
    for m in ms:
        rv = m.get('reviews') or []
        if not rv:
            continue
        r = rv[-1]; yr = yr or r.get('year')
        n = 500 if m['k'] == 'US' else m.get('stocks')
        per = None if not n or r.get('good') is None else r['good'] / n * 100
        gb = r.get('giveBack')
        gcls = 'neg' if gb is not None and gb > gate else ''
        ok = (r.get('good') or 0) >= good
        rows.append(f'<tr><td class="l w"><b>{_e(m["country"])}</b> <span class="muted">{_e(m["index"])}</span></td>'
                    f'<td class="num"><b class="{"pos" if ok else ""}">{r.get("good", 0):.1f}</b></td>'
                    f'<td class="num">{"–" if per is None else f"{per:.1f}"}</td>'
                    f'<td class="num"><b class="{gcls}">{p0(gb)}</b></td>'
                    f'<td class="num hide-sm">{p0(r.get("spike"))}</td>'
                    f'<td class="l">{_e(WM_CHOICE.get(r.get("choice"), "–"))}</td>'
                    f'<td class="hide-sm">{_wm_spark([(x.get("year"), x.get("good")) for x in rv if (x.get("year") or 0) >= 2012])}</td></tr>')
    if not rows:
        return ''
    return ('<p class="section-label" style="margin-top:14px">Runner quality by market <span class="hint">the market-fitness readings of the '
            f'S&amp;P 500 above, for each market · {yr} review, from the {F.get("win", 7)} years before it · information only</span></p>'
            '<div class="tablebox"><table><thead><tr><th class="l">Market</th><th>Good doublers a month</th><th>Per 100 stocks</th><th>Runner quality (give-back)</th>'
            '<th class="hide-sm">Spikiness</th><th class="l">Review points to</th><th class="hide-sm">Good doublers by year</th></tr></thead><tbody>' + ''.join(rows) + '</tbody></table></div>'
            f'<p class="note"><b>Good doublers a month</b>: stocks that doubled over a year and kept at least half the gain over the next 6 months, on average a month; '
            f'{good:g} or more is enough for the full plan, fewer points to a simple 12-month pick. <b>Per 100 stocks</b>: the same, for a list of 100, so a 40-stock market can be compared with the S&amp;P 500. '
            f'<b>Runner quality</b>: the share of doublers that gave back half their gain within 6 months; above {p0(gate)} (red), picking stocks is not trusted and the review points to the index. '
            '<b>Spikiness</b>: the share of a doubler\'s gain made on its 5 biggest days. The line: good doublers a month at each yearly review since 2012, on its own scale (hover for the numbers). '
            'The S&amp;P 500 uses its real member lists at each date; the other markets use their current members, so stocks that left those indexes are missing and their give-back reads a little better than it was. '
            'Prices in local currency. Built from the backtest data; refreshed when that data is.</p>')


def world_html():
    """The world markets section (WORLD_SECTION): the index chart and trend table from data/world_trend.json and the
    runner-quality table from data/market_fitness_world.json, or '' without either file."""
    try:
        with open(WORLD_PATH) as f:
            W = json.load(f)
    except (OSError, ValueError):
        W = None
    try:
        with open(FITWORLD_PATH) as f:
            F = json.load(f)
    except (OSError, ValueError):
        F = None
    if not W or not W.get('markets'):
        if not F:
            return ''
        return '<section id="world">' + _wm_fit(F).replace('style="margin-top:14px"', '', 1) + '</section>'
    try:
        tbl, fit = _wm_table(W), (_wm_fit(F) if F else '')
    except Exception as e:   # information only: a bad file must not stop the page
        print(f'  world section skipped: {e}', file=sys.stderr)
        return ''
    data = dict(d=W['d'], markets=[dict(t=m['t'], name=m['name'], country=m['country'], on=m.get('on'), v=m['v']) for m in W['markets']])
    on = [('Japan\'s ' if m['country'] == 'Japan' else 'the ') + _e(m['name']) for m in W['markets'] if m.get('on') and m['t'] != '^GSPC']
    more = len(W['markets']) - 1 - len(on)
    parts = on + ([f'{more} more'] if more > 0 else [])
    nxt = ', '.join(parts[:-1]) + (' and ' if len(parts) > 1 else '') + parts[-1] if parts else 'other markets'
    return (WORLD_SECTION.replace('__WMNEXT__', nxt, 1).replace('__WMTABLE__', tbl, 1).replace('__WMFIT__', fit, 1)
            .replace('__WMDATA__', json.dumps(data, separators=(',', ':')).replace('</', '<\\/'), 1))


FLOWBOX_PATH = os.path.join(ROOT, 'data', 'flow_box.json')
PAPER_PATH = os.path.join(ROOT, 'data', 'paper_ledger.json')


def _wr_date(d):
    """'Nov 10, 2026' from an ISO date."""
    from datetime import date as _dt
    x = _dt.fromisoformat(d)
    return x.strftime('%b ') + str(x.day) + x.strftime(', %Y')


CROSSWATCH_PATH = os.path.join(ROOT, 'data', 'cross_watch.json')
CROSSWATCH_CSS = '''<style>
#crosswatch .cw { padding: 14px 16px; } #crosswatch .cw .cw-head { margin: 0 0 6px; line-height: 1.5; }
#crosswatch .cw .cw-item { border-top: 1px solid var(--hairline); padding: 12px 0 4px; margin-top: 10px; }
#crosswatch .cw .cw-item h4 { margin: 0 0 6px; font-size: .95rem; } #crosswatch .cw .cw-item h4 small { color: var(--muted); font-weight: 500; }
#crosswatch .cw .cw-tag { display: inline-block; font-size: .72rem; font-weight: 600; padding: 2px 9px; border-radius: 999px; margin-left: 6px; vertical-align: 1px; }
#crosswatch .cw .cw-tag.wait { background: rgba(37, 125, 224, .14); color: var(--accent); } #crosswatch .cw .cw-tag.buy { background: rgba(63, 191, 95, .16); color: var(--pos); }
#crosswatch .cw .cw-item ul { margin: 6px 0 8px 18px; padding: 0; font-size: .85rem; } #crosswatch .cw .cw-item li { margin: 3px 0; line-height: 1.45; }
#crosswatch .cw .cw-chart { overflow-x: auto; direction: rtl; } #crosswatch .cw svg { direction: ltr; display: block; width: 100%; min-width: 520px; height: auto; max-width: 720px; } #crosswatch .cw svg text { font-size: 11px; fill: var(--muted); }
#crosswatch .cw .cw-key { color: var(--muted); font-size: .74rem; margin: 2px 0 0; }
#crosswatch .cw details { margin-top: 10px; font-size: .82rem; } #crosswatch .cw summary { cursor: pointer; font-weight: 600; color: var(--accent); padding: 6px 0; }
#crosswatch .cw table { width: 100%; border-collapse: collapse; font-size: .8rem; } #crosswatch .cw th { text-align: left; color: var(--muted); font-weight: 600; font-size: .72rem; border-bottom: 1px solid var(--hairline); padding: 4px; }
#crosswatch .cw td { border-bottom: 1px solid var(--hairline); padding: 5px 4px; vertical-align: top; } #crosswatch .cw td small { display: block; color: var(--muted); font-size: .72rem; }
#crosswatch .cw td, #crosswatch .cw th { text-align: left; white-space: normal; text-transform: none; letter-spacing: 0; }
@media (max-width: 560px) {
  #crosswatch .cw table, #crosswatch .cw tbody { display: block; } #crosswatch .cw thead { display: none; }
  #crosswatch .cw tr { display: grid; grid-template-columns: repeat(3, 1fr); gap: 2px 10px; padding: 8px 0; border-bottom: 1px solid var(--hairline); }
  #crosswatch .cw td { border: 0; padding: 0; } #crosswatch .cw td:first-child, #crosswatch .cw td:nth-child(3) { grid-column: 1 / -1; }
  #crosswatch .cw td[data-l]::before { content: attr(data-l); display: block; color: var(--muted); font-size: .68rem; }
}
#crosswatch .cw .cw-note { color: var(--muted); font-size: .78rem; line-height: 1.45; margin: 10px 0 0; }
</style>'''


def _cw_money(x):
    return '–' if x is None else f'${x:,.2f}'


def _cw_pct(x, d=1):
    return '–' if x is None else ('+' if x >= 0 else '−') + f'{abs(x) * 100:.{d}f}%'


def _cw_day(d):
    from datetime import date as _d
    x = _d.fromisoformat(d)
    return x.strftime('%a %b ') + str(x.day) + (x.strftime(', %Y') if x.year != _d.today().year else '')


def _cw_chart(C, stop=None):
    """One setup's weekly candles with its support line, channel top, weekly line and stop as an inline SVG ('' without
    chart data). C: mtl/crossline.chart()."""
    import math
    if not C or not C.get('w'):
        return ''
    W_, H_, L_, R_, T_, B_ = 720, 250, 6, 64, 8, 18
    n = max(C['w'][-1][1], C['line'][2]) + 1
    vals = [v for w in C['w'] for v in (w[3], w[4])] + [C['top'][3], C['top'][1], C['line'][1]]
    lo, hi = math.log(min(vals) * 0.99), math.log(max(vals) * 1.01)
    X = lambda i: L_ + (i + 0.5) / n * (W_ - L_ - R_)
    Y = lambda p: T_ + (hi - math.log(p)) / (hi - lo) * (H_ - T_ - B_)
    buy = C.get('buy')
    out = [f'<div class="cw-chart"><svg viewBox="0 0 {W_} {H_}" role="img" aria-label="Weekly candles with the support line, the channel top and the stop">']
    for a, e, o, h, l, c in C['w']:
        cross = a == C['cross'][0]
        col = 'var(--ink)' if cross else 'var(--pos)' if c >= o else 'var(--neg)'
        xm, x0, x1 = (X(a) + X(e)) / 2, X(a) - 1.2, X(e) + 1.2
        out.append(f'<line x1="{xm:.1f}" x2="{xm:.1f}" y1="{Y(h):.1f}" y2="{Y(l):.1f}" style="stroke:{col}" stroke-width="1"/>'
                   f'<rect x="{x0:.1f}" y="{min(Y(o), Y(c)):.1f}" width="{max(x1 - x0, 1.5):.1f}" height="{max(abs(Y(o) - Y(c)), 1):.1f}" style="fill:{col}"/>')
    seg = lambda q, style: (f'<line x1="{X(q[0]):.1f}" y1="{Y(q[1]):.1f}" x2="{X(q[2]):.1f}" y2="{Y(q[3]):.1f}" {style}/>')
    out.append(seg(C['wline'], 'style="stroke:var(--gold)" stroke-width="1" opacity=".8"'))
    out.append(seg(C['line'], 'style="stroke:var(--accent)" stroke-width="1.6"'))
    out.append(seg(C['top'], 'style="stroke:var(--accent)" stroke-width="1.2" stroke-dasharray="5 4"'))
    for i, p in C.get('pts') or []:
        out.append(f'<circle cx="{X(i):.1f}" cy="{Y(p):.1f}" r="4.5" fill="none" style="stroke:var(--accent)" stroke-width="1.6"/>')
    for i, p in C.get('wpts') or []:
        out.append(f'<circle cx="{X(i):.1f}" cy="{Y(p):.1f}" r="2.2" style="fill:var(--gold)"/>')
    s = stop or C['lo']
    out.append(f'<line x1="{X(C["cross"][0]):.1f}" x2="{W_ - R_:.1f}" y1="{Y(s):.1f}" y2="{Y(s):.1f}" style="stroke:var(--neg)" stroke-width="1" stroke-dasharray="2 3"/>')
    if buy:
        out.append(f'<path d="M{X(buy[0]):.1f} {Y(buy[1]) + 4:.1f} l-5 9 h10 z" style="fill:var(--ink)"/>')
    yt, ys = Y(C['top'][3]), Y(s)
    out.append(f'<text x="{W_ - R_ + 4}" y="{yt + 3:.1f}">top {C["top"][3]:,.2f}</text><text x="{W_ - R_ + 4}" y="{ys + 3:.1f}">stop {s:,.2f}</text>')
    out.append(f'<text x="{L_}" y="{H_ - 4}">{html.escape(_cw_day(C["d0"]))}</text><text x="{W_ - R_}" y="{H_ - 4}" text-anchor="end">{html.escape(_cw_day(C["d1"]))}</text></svg></div>')
    return ''.join(out) + ('<p class="cw-key">Weekly candles; the one that is neither green nor red is the cross week. Blue line: support through the circled lows, '
                           'dashed blue: the channel top, gold: the weekly-chart line, red dots: the stop'
                           + (', triangle: the paper buy' if buy else '') + '.</p>')


def crosswatch_html(path=None):
    """The weekly-cross watch and its paper record (data/cross_watch.json, mtl/crossline.py): what is waiting for its buy
    week, the open paper trades and every setup logged so far. On the Today tab while anything is waiting or was bought
    in the last week, else under Research. '' without the file. Watch only: the plan never trades on it."""
    try:
        with open(path or CROSSWATCH_PATH) as fh:
            D = json.load(fh)
    except (OSError, ValueError):
        return ''
    try:
        rows = D.get('setups') or []
        asof = D.get('asOf')
        if not asof:
            return ''
        nm = lambda r: f'{html.escape(r.get("name") or r["t"])} <small>({html.escape(r["t"])})</small>'
        waiting = [r for r in rows if r['status'] == 'waiting']
        opened = [r for r in rows if r['status'] == 'open']
        fresh = [r for r in opened if (date.fromisoformat(asof) - date.fromisoformat(r['buy']['d'])).days <= 7]
        items = []
        for r in waiting:
            can = r.get('maxBuy') is not None and r['maxBuy'] > r['hi']
            items.append(
                f'<div class="cw-item"><h4>{nm(r)} <span class="cw-tag wait">waiting for the buy week</span></h4><ul>'
                f'<li>The cross week ended {_cw_day(r["cross"])}: high {_cw_money(r["hi"])}, low {_cw_money(r["lo"])}.</li>'
                + (f'<li><b>It becomes a buy only if</b> the week after closes above {_cw_money(r["hi"])} and above its own open, '
                   f'never trades under {_cw_money(r["lo"])}, and closes at or under about {_cw_money(r["maxBuy"])} '
                   '(higher than that leaves less room to the channel top than the drop to the stop).</li>' if can else
                   f'<li><b>It will be skipped:</b> the channel top (about {_cw_money(r["top"])}) is too close, so even a buy just above '
                   f'{_cw_money(r["hi"])} would leave less room up than the drop to the stop.</li>')
                + f'<li>Stop: {_cw_money(r["lo"])} (the cross week\'s low). Channel top now: about {_cw_money(r["top"])}. '
                f'Last close {_cw_money((r.get("last") or {}).get("c"))}.</li></ul>{_cw_chart(r.get("chart"))}</div>')
        for r in opened:
            b, la, op = r['buy'], r.get('last') or {}, r.get('opt') or {}
            C = r.get('chart')
            opt_txt = (f'{_cw_pct(op.get("ret"), 0)} (ended {_cw_day(op["d"])} at the ' + {"top": "channel top", "stop": "stop", "expiry": "expiry"}.get(op.get("why"), "end") + ')'
                       if op.get('ret') is not None else f'{_cw_pct(op.get("last"), 0)} so far')
            items.append(
                f'<div class="cw-item"><h4>{nm(r)} <span class="cw-tag buy">{"new paper buy" if r in fresh else "paper trade open"}</span></h4><ul>'
                f'<li>Bought on paper at the close of {_cw_day(b["d"])}: {_cw_money(b["px"])}'
                + (f' (the next open was {_cw_money(b["nextOpen"])})' if b.get('nextOpen') else '') + '.</li>'
                f'<li>Stop {_cw_money(r["lo"])} ({_cw_pct(-b["gap"])} from the buy). Channel top now about {_cw_money(la.get("top") or b["top"])}; '
                f'room to the top was {b["ratio"]:.1f} times the drop to the stop.</li>'
                f'<li>Shares so far: <b class="{"pos" if (la.get("ret") or 0) >= 0 else "neg"}">{_cw_pct(la.get("ret"))}</b> after {la.get("n", 0)} sessions. '
                f'Modelled 3-month option: {opt_txt} (a model price, not a real quote).</li></ul>'
                f'{_cw_chart(C)}</div>')
        S = D.get('summary') or {}
        if waiting or opened:
            parts = ([f'{len(waiting)} waiting for {"its" if len(waiting) == 1 else "their"} buy week'] if waiting else []) + \
                    ([f'{len(opened)} paper trade{"s" if len(opened) != 1 else ""} open'] if opened else [])
            head = f'<b>{" and ".join(parts).capitalize()}.</b> Checked {D.get("scanned", "the")} S&amp;P 500 stocks at the close of {_cw_day(asof)}.'
        else:
            head = (f'<b>Nothing to watch tonight.</b> No S&amp;P 500 stock has a cross week sitting on a rising support line '
                    f'(checked {D.get("scanned", "all")} stocks at the close of {_cw_day(asof)}). In the test it showed up less than once a year.')
        outcome = {'waiting': 'waiting for the buy week', 'failed': 'no buy', 'skipped': 'skipped', 'open': 'paper trade open', 'closed': 'closed'}
        why = {'top': 'sold at the channel top', 'stop': 'stopped out', 'time': 'sold after a year'}
        log = []
        for r in reversed(rows):
            b, op = r.get('buy') or {}, r.get('opt') or {}
            det = (why.get((r.get('exit') or {}).get('why'), '') + f' {_cw_day(r["exit"]["d"])}' if r['status'] == 'closed' else r.get('why') or '')
            sh = r.get('ret') if r['status'] == 'closed' else (r.get('last') or {}).get('ret') if r['status'] == 'open' else None
            ov = op.get('ret') if op.get('ret') is not None else op.get('last')
            log.append(f'<tr><td>{nm(r)}</td><td data-l="Cross week">{_cw_day(r["cross"])}</td><td>{outcome[r["status"]]}<small>{html.escape(det)}</small></td>'
                       f'<td data-l="Paper buy">{_cw_money(b.get("px")) if b else "–"}</td>'
                       f'<td data-l="Shares" class="{"" if sh is None else "pos" if sh >= 0 else "neg"}">{_cw_pct(sh)}</td>'
                       f'<td data-l="Option (model)" class="{"" if ov is None else "pos" if ov >= 0 else "neg"}">{_cw_pct(ov, 0)}</td></tr>')
        tally = (f'{S.get("closed", 0)} closed: {S.get("won", 0)} made money, average {_cw_pct(S.get("avg"))} on shares'
                 + (f' and {_cw_pct(S.get("optAvg"), 0)} on the modelled option' if S.get('optAvg') is not None else '') + '.') if S.get('closed') else 'No paper trade has closed yet.'
        record = (f'<details><summary>Paper record: {len(rows)} setup{"s" if len(rows) != 1 else ""} since {_cw_day(D.get("start") or asof)}</summary>'
                  f'<p class="cw-note" style="margin-top:0">{tally}</p>'
                  '<div style="overflow-x:auto"><table><thead><tr><th>Stock</th><th>Cross week</th><th>Outcome</th><th>Paper buy</th><th>Shares</th><th>Option (model)</th></tr></thead><tbody>'
                  + ''.join(log) + '</tbody></table></div></details>') if rows else \
            f'<p class="cw-note">Paper record: nothing logged yet. Every setup from {_cw_day(D.get("start") or asof)} on is written down before its outcome is known.</p>'
        note = ('<p class="cw-note">The pattern: after a red week, a small cross week whose low sits on a rising support line through three '
                'earlier lows, on both the daily and the weekly chart. The buy is the next week closing green above the cross high, the stop is '
                'the cross low and the sale is at the channel top. In the test (S&amp;P 500 members at each date, 2000 to 2026) that gave 8 trades: '
                '5 made money, and with 5% of the account in a 3-month option each time the plan made 62.3% a year against 60.2% without. '
                'Two trades carried most of that, so it is too thin to trade on. Watch only: the plan does not act on it, and paper buys are '
                'logged at the Friday close.</p>')
        tab = 'today' if (waiting or fresh) else 'research'
        return (f'  <i class="tabmark" data-tab="{tab}"></i>\n<section id="crosswatch">{CROSSWATCH_CSS}<p class="section-label">Weekly cross watch '
                '<span class="hint">a cross week on a rising support line · watch only, not part of the plan</span></p>\n'
                f'  <div class="card cw"><p class="cw-head">{head}</p>{"".join(items)}{record}{note}</div></section>\n')
    except Exception as e:   # information only: a bad file must not stop the page
        print(f'  cross watch card skipped: {e}', file=sys.stderr)
        return ''


def watchrule_html():
    """The watch rule and the lessons from the owner's review picks (mtl/watchrule.py), from data/flow_box.json's daily
    closes and the paper record's latest decision; '' without the data. Information only."""
    try:
        with open(FLOWBOX_PATH) as f:
            D = json.load(f)
        try:
            with open(PAPER_PATH) as f:
                entries = json.load(f).get('entries') or []
        except (OSError, ValueError):
            entries = []
        from mtl import watchrule
        W = watchrule.compute(D, entries)
    except Exception as e:   # information only: the page builds without it
        print(f'  watch rule skipped ({e})')
        return ''
    H = watchrule.HAVEN_NAME
    held = 'stocks' if W['plan'] == 's' else H.get(W['plan'], W['plan'])
    pct = lambda v, d=1: ('+' if v >= 0 else '−') + f'{abs(v) * 100:.{d}f}%'
    if W['verdict'] == 'differ':
        status = f"Different from the plan: the watch rule says step out of stocks into {H[W['rule']]}; the plan holds stocks."
    elif W['verdict'] == 'haven':
        status = f"Both out of stocks: the watch rule prefers {H[W['rule']]}, the plan holds {held}."
    elif W['rule']:
        status = f"Agrees with the plan: both in {H[W['rule']]}."
    else:
        status = f"Agrees with the plan: the watch rule has no haven call, so the plan's own decision stands ({held})."
    c, b = W['conds'], W['back']
    li = lambda ok, t: f'<li class="{"y" if ok else "n"}">{t}</li>'
    out = ''.join([
        li(c['cross'], f"SPY's 50-day average under its 200-day ({W['spy50']:.1f} against {W['spy200']:.1f})"),
        li(c['gold'], f"Gold up over the last month ({pct(W['gold1m'])})" if W['gold1m'] is not None else 'Gold up over the last month'),
        li(c['chan'], f"SPY closes under the channel drawn from its recent 5% swings (position {W['chan5']:.2f}; 0 is the lower line, 1 the upper)" if W['chan5'] is not None else "SPY closes under its 5% swing channel")])
    back = ''.join([
        li(b['chan'], f"SPY in the upper half of its 3% swing channel (position {W['chan3']:.2f})" if W['chan3'] is not None else 'SPY in the upper half of its 3% swing channel'),
        li(b['high'], f"SPY closes above its last 3% swing high ({W['lastHigh3']:.2f})" if W['lastHigh3'] else 'SPY closes above its last 3% swing high')])
    last = ''
    if W['switches']:
        dte, frm, to = W['switches'][-1]
        last = (f"Last call: back to the plan on {_wr_date(dte)} (from {H.get(frm, frm)})." if to is None
                else f"Last call: out of stocks into {H[to]} on {_wr_date(dte)}.")
    if W['rule']:
        now = f'<p class="wr-h">Back to the plan when either holds (after at least 3 sessions)</p><ul>{back}</ul>'
    else:
        now = f'<p class="wr-h">Out of stocks when all three hold (now: {sum(c.values())} of 3)</p><ul>{out}</ul>' \
              f'<p class="note">Haven if it fires today: {H[W["havenNow"]]} (TLT while above its 50-day average, else the haven up most over a month, else cash).</p>'
    # lessons from the review picks
    les = []
    tlt = f"TLT is {'above' if W['tltUp'] else 'under'} its 50-day average and {pct(W['tlt1m'])} this month" if W['tlt1m'] is not None else 'TLT'
    if W['plan'] == 'c':
        les.append(('w', f"Leave for TLT, not cash: the plan is in cash. Your cash calls lost in 5 of 7 and cost about 2 points a year; {tlt}."))
    elif W['tltUp']:
        les.append(('i', f"Leave for TLT, not cash: {tlt}, so it is the haven your TLT calls earned on (66.0% a year with TLT calls only)."))
    else:
        les.append(('i', f"Leave for TLT, not cash: {tlt}; when TLT was falling, your gold and DBMF calls roughly broke even."))
    near = f"SPY is {abs(W['dd252']) * 100:.1f}% under its 1-year high" if W['dd252'] is not None else 'SPY'
    if W['pull'] == 'deep':
        les.append(('i', f"Act early near the highs: {near}. Calls this deep in a fall added nothing in your picks (60.2% a year against 64.4% for calls within 10% of the high)."))
    elif W['pull'] == 'early':
        les.append(('w', f"Act early near the highs: a pullback signal is on, day {W['pullAge']} ({near}, RSI {W['rsi']:.0f}, {pct(W['spy5'])} over the week, low in its short channel). This is when your calls worked best."))
    elif W['pull'] == 'late':
        les.append(('w', f"Act early near the highs: the pullback signal has been on for {W['pullAge']} sessions ({near})."))
    else:
        les.append(('i', f"Act early near the highs: no pullback signal ({near}, RSI {W['rsi']:.0f}, {pct(W['spy5'])} over the week, at {W['chan3'] * 100:.0f}% of its short channel). The signal is RSI under 50, a down week and the lower 40% of the short channel, within 10% of the high." if W['chan3'] is not None and W['rsi'] is not None else f"Act early near the highs: no pullback signal ({near})."))
    if W['pull'] == 'late':
        les.append(('w', f"A call a week late is worse than no call: this signal is {W['pullAge']} sessions old. Your calls moved 5 sessions later made 57.1% a year against 64.1%, below the plan."))
    elif W['pull'] == 'early':
        les.append(('i', f"A call a week late is worse than no call: the signal is {W['pullAge']} session{'s' if W['pullAge'] != 1 else ''} old, so a call now is on time; after 5 sessions it is late."))
    else:
        les.append(('i', "A call a week late is worse than no call: there is no signal to time now. Your calls moved 5 sessions later made 57.1% a year against 64.1%."))
    lessons = ''.join(f'<li class="{k}">{_e(t)}</li>' for k, t in les)
    return (f'<section class="card wr {W["verdict"]}" id="watchrule"><p class="section-label" style="margin-top:0">Watch rule and lessons from your review picks '
            f'<span class="hint">information only · data to {_e(_wr_date(W["asOf"]))} · the plan decides the trade</span></p>'
            f'<p class="wr-status">{_e(status)}</p>{now}<p class="note">{_e(last)} Strict test from 2000: 63.2% a year against the plan\'s 60.4% '
            '(worst drop −26%, t 1.38, better in 8 years and worse in 4). Since 2002 it was out of stocks on 5% of days and overruled the plan\'s stocks 30 times (2% of days). It is the best of 425,355 rules '
            'tried on your picks, so most of that margin is selection: watch list only.</p>'
            f'<p class="wr-h">Lessons from your review picks</p><ul>{lessons}</ul></section>')
FLOWBOX_SECTION = r"""<section id="flowbox"><p class="section-label">Money flow <span class="hint">stocks, long bonds, gold, managed futures and cash, week by week since 2000 · data to __FBASOF__ · information only</span></p>
<style>
#flowbox .fb-card { background: var(--surface); border: 1px solid var(--hairline); border-radius: 12px; padding: 12px; display: grid; gap: 10px; }
#flowbox .fb-trendbox { border-radius: 10px; overflow: hidden; background: var(--surface); border: 1px solid var(--hairline); }
#flowbox .fb-tchips { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; padding: 10px 12px 0; max-width: 820px; margin-inline: auto; font-size: 0.75rem; color: var(--muted); }
#flowbox .fb-tchips button { font: inherit; font-size: 0.75rem; border: 1px solid var(--hairline); background: var(--surface-2); color: var(--muted); padding: 3px 10px 3px 8px; border-radius: 999px; cursor: pointer; display: inline-flex; align-items: center; gap: 6px; }
#flowbox .fb-tchips button::before { content: ""; width: 9px; height: 9px; border-radius: 50%; border: 1.5px solid var(--c); background: transparent; }
#flowbox .fb-tchips button[aria-pressed="true"] { color: var(--ink); border-color: var(--c); }
#flowbox .fb-tchips button[aria-pressed="true"]::before { background: var(--c); }
#flowbox .fb-trendbox canvas { display: block; margin-inline: auto; touch-action: pan-y; }
#flowbox .fb-flist { display: flex; flex-wrap: wrap; gap: 6px 8px; align-items: center; padding: 8px 12px 10px; border-top: 1px solid var(--hairline); font: 500 0.75rem/1.3 ui-monospace, "SF Mono", Menlo, monospace; color: var(--ink-2); min-height: 36px; max-width: 820px; margin-inline: auto; }
#flowbox .fb-flist b { font: 600 0.75rem "Space Grotesk", system-ui, sans-serif; color: var(--ink); margin-right: 2px; }
#flowbox .fb-flist span { display: inline-flex; align-items: center; gap: 5px; white-space: nowrap; }
#flowbox .fb-flist i { display: inline-block; width: 18px; height: 6px; border-radius: 3px; background: linear-gradient(90deg, var(--a), var(--b)); }
#flowbox .fb-stage { border-radius: 10px; overflow: hidden; background: var(--surface); }
#flowbox canvas#fb-cv { display: block; width: 100%; height: auto; margin-inline: auto; }
#flowbox .fb-ctl { display: flex; flex-wrap: wrap; gap: 8px 10px; align-items: center; }
#flowbox .fb-btn, #flowbox .fb-seg button { font: inherit; font-size: 0.8rem; border: 1px solid var(--hairline); background: var(--surface-2); color: var(--ink); padding: 5px 12px; border-radius: 999px; cursor: pointer; }
#flowbox .fb-btn.play { background: var(--ink); color: var(--bg); border-color: var(--ink); font-weight: 600; min-width: 76px; }
#flowbox .fb-btn.tog[aria-pressed="true"] { background: var(--neg); border-color: var(--neg); color: #fff; font-weight: 600; }
#flowbox .fb-seg { display: inline-flex; flex-wrap: wrap; gap: 2px; border: 1px solid var(--hairline); border-radius: 999px; padding: 2px; background: var(--surface-2); }
#flowbox .fb-seg button { border: 0; padding: 4px 10px; color: var(--ink-2); background: none; }
#flowbox .fb-seg button[aria-pressed="true"] { background: var(--ink); color: var(--bg); font-weight: 600; }
#flowbox button:focus-visible, #flowbox input:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
#flowbox .fb-time { display: grid; gap: 4px; }
#flowbox .fb-time input { width: 100%; accent-color: var(--ink); }
#flowbox #fb-strip { width: 100%; height: 10px; display: block; border-radius: 3px; }
#flowbox .fb-tl { display: flex; justify-content: space-between; font: 0.7rem ui-monospace, "SF Mono", Menlo, monospace; color: var(--muted); }
#flowbox .fb-key { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 8px 16px; font-size: 0.8rem; color: var(--ink-2); margin: 0; padding: 0; list-style: none; }
#flowbox .fb-key b { color: var(--ink); }
#flowbox .fb-shead { display: flex; flex-wrap: wrap; gap: 8px 12px; align-items: center; }
#flowbox .fb-sh-t { margin: 0; flex: 1 1 240px; font-size: 0.9rem; color: var(--ink); }
#flowbox .fb-sh-t span { color: var(--muted); font-size: 0.78rem; }
#flowbox .fb-sh-lede { margin: 0; font-size: 0.82rem; color: var(--ink-2); max-width: 90ch; }
#flowbox #fb-sh-cv { display: block; margin-inline: auto; max-width: 100%; }
#flowbox .fb-btn:disabled { opacity: 0.7; cursor: progress; }
#flowbox .fb-sw { display: inline-block; width: 9px; height: 9px; border-radius: 50%; background: var(--c); margin: 0 4px 0 8px; vertical-align: 0; }
</style>
<div class="fb-card">
  <div class="fb-trendbox"><div class="fb-tchips" id="fb-tchips" role="group" aria-label="Show on the 6-month chart"><span>Show:</span><button type="button" data-q="0" style="--c:var(--ink)">SPY</button><button type="button" data-q="1" style="--c:var(--pc-bonds)">TLT</button><button type="button" data-q="2" style="--c:var(--pc-gold)">GLD</button><button type="button" data-q="4" style="--c:var(--pc-futures)">DBMF</button></div><canvas id="fb-trend" role="img" aria-label="The 6 months up to the animation's week for SPY, TLT, GLD and DBMF, each drawn from its own 6-month low to its high"></canvas></div>
  <div class="fb-stage"><canvas id="fb-cv" width="800" height="560" role="img" aria-label="Animated bubbles for stocks, long bonds, gold, managed futures and cash with the money flowing between them"></canvas><div class="fb-flist" id="fb-flist" aria-live="polite"></div></div>
  <div class="fb-ctl">
    <button type="button" class="fb-btn play" id="fb-play">Play</button> <button type="button" class="fb-btn" id="fb-gif" title="Record 5 seconds of the chart and the box as a GIF to paste anywhere">Save GIF</button>
    <span class="fb-seg" id="fb-spd" role="group" aria-label="Speed"><button type="button" data-v="0.5" title="2 seconds a week">Slow</button><button type="button" data-v="2" title="2 weeks a second">Normal</button><button type="button" data-v="8" title="8 weeks a second">Fast</button></span>
    <span class="fb-seg" id="fb-mode" role="group" aria-label="Flow by"><button type="button" data-v="mom">1 + 3 months</button><button type="button" data-v="rsid">RSI daily</button><button type="button" data-v="rsiw">RSI weekly</button></span>
    <span class="fb-seg" id="fb-look" role="group" aria-label="Look"><button type="button" data-v="dots">Dots</button><button type="button" data-v="bubbles">Bubbles</button><button type="button" data-v="both">Both</button></span>
    <span class="fb-seg" id="fb-size" role="group" aria-label="Size by"><button type="button" data-v="share">Size: flow share</button><button type="button" data-v="rsi">RSI</button><button type="button" data-v="rng">52-wk range</button><button type="button" data-v="mkt">Market size</button></span>
    <button type="button" class="fb-btn tog" id="fb-red" aria-pressed="false">1-week flow in red</button>
    <span class="fb-seg" id="fb-jump" role="group" aria-label="Jump to"><button type="button" data-d="2007-09-01">2008 crash</button><button type="button" data-d="2019-12-01">2020</button><button type="button" data-d="2022-04-01">2022</button><button type="button" data-d="2024-10-01">2025</button><button type="button" data-d="end">Now</button></span>
  </div>
  <div class="fb-time">
    <input type="range" id="fb-pos" min="0" max="1" step="1" value="0" aria-label="Week">
    <canvas id="fb-strip" width="800" height="10" aria-hidden="true"></canvas>
    <div class="fb-tl"><span id="fb-t0"></span><span>strip: what the plan held</span><span id="fb-t1"></span></div>
  </div>
</div>
<div class="fb-card fb-shift" id="fb-shift" style="margin-top:12px">
  <div class="fb-shead"><p class="fb-sh-t"><b>Where the value moved</b> <span id="fb-sh-sub"></span></p>
    <span class="fb-seg" id="fb-sh-lb" role="group" aria-label="Compare with"><button type="button" data-v="-1">Yesterday</button><button type="button" data-v="1">1 week</button><button type="button" data-v="4">1 month</button><button type="button" data-v="13">3 months</button><button type="button" data-v="52">1 year</button></span>
    <button type="button" class="fb-btn" id="fb-sh-gif" title="Record 5 seconds of this chart as a GIF to paste anywhere">Save GIF</button></div>
  <p class="fb-sh-lede" id="fb-sh-lede" aria-live="polite"></p>
  <canvas id="fb-sh-cv" role="img" aria-label="Markets that lost share of all the money since the earlier week on the left, markets that gained it on the right, with the dollars that shifted between them"></canvas>
</div>
<ul class="fb-key" style="margin-top:10px">
  <li><b>Where the value moved</b>: the five markets’ combined size this week against the session before (Yesterday: each size moved back by its own last-session price change, stocks with SPY, gold with GLD, bonds with 3/8 of TLT; cash and managed futures stay flat within a week), 1 week, 1 month, 3 months or 1 year earlier, with each market’s share of the total then and now. Holding the earlier mix, a market whose share fell is on the left and one whose share rose on the right; each bar is the dollars it lost or gained, and the ribbons split each loser’s dollars across the gainers in proportion, with the money riding them as dots. It follows the animation’s week. <b>Save GIF</b> records about 5 seconds of a chart (the 6-month chart and the box together, or this one) as an animated GIF you can paste into a chat.</li>
  <li><b>6-month shape chart</b>: the 6 months up to the week the animation is on, each line from its own low (bottom) to its high (top) on a log scale; it moves with the animation, and the end labels give each one's spot (100% = at its 6-month high). Hover for any day; tap a name above it to hide or show that line (SPY is drawn in white here).</li>
  <li><b>Bubble size</b>: each one's share of the "money" by recent strength, scored on its last 1 and 3 months against the others. Each frame is one week and both windows roll forward weekly, so the picture can change several times inside a month. Cash always scores 0%.</li>
  <li><b>Airflow</b>: each flow is one ribbon from a giver's OUT door to a taker's IN door, as wide as the flow and coloured from giver to taker, with an arrowhead where it lands and a label (from → to, and its share of the flows or, in market-size mode, its dollars); the air rides along the ribbons only. Money only flows into one that is rising (its last month and its 1 + 3 month score both positive). Anything falling sends money out, in its own colour, to the risers or to cash; with nothing rising it all goes to cash, and when most are rising cash empties into them. The ones pulling money in glow.</li>
  <li><b>Doors</b>: each asset has one door, facing the middle of the box. Money leaves only through an OUT door (arrow pointing away) and arrives only through an IN door (arrow pointing in); a grey door is shut. In market-size mode the doors show the dollars, and the box's own door at the bottom shows value that vanished or new value that appeared.</li>
  <li><b>Dots</b>: the box holds a fixed number of dots, the money. Each cloud holds its share (shown next to its name); when money moves, dots fly from one cloud to another and change colour on the way. Bubbles shows solid circles with airflow; Both draws each cloud inside its bubble.</li>
  <li><b>Size by RSI or 52-week range</b>: clouds and bubbles shrink toward nothing at RSI 0 or the 52-week low and grow toward RSI 100 or the 52-week high (52 weeks of weekly closes). Cash sits in the middle.</li>
  <li><b>Size by market size</b>: each basket at the size of its whole market, in dollars, and the flows become dollars too: every dot is the same amount of money, a market that lost value sends its dots to the ones that gained, losses nobody gained fly out of the box (that value is gone), and gains bigger than everyone's losses come in from the edge (new value). Sizes: stocks = the market value of corporate stock (Federal Reserve Z.1); bonds = US federal debt held by the public, moved by 3/8 of TLT's price change since the last quarter end (the whole Treasury market is about that much less sensitive to rates than TLT's long bonds); gold = all above-ground gold (World Gold Council tonnes, approximate) at the gold price; managed futures = the industry's assets (BarclayHedge, approximate, so it is a speck); cash = money market funds. Quarterly figures from FRED (data/market_sizes.json), with stocks and gold moving with SPY and GLD in between.</li>
  <li><b>RSI flow</b>: RSI above 50 draws money in, below 50 sends it out (daily: 14-day RSI at the week's close; weekly: 14-week RSI). Cash is the sidelines: money leaves it when most are above 50 and piles into it when most are below. Bubble size follows RSI too.</li>
  <li><b>1-week flow in red</b>: thin red ribbons, with red air riding them, from the ones that fell last week to the ones that rose (or to cash if none rose; in market-size mode to “gone”, or in from “new value”), over whichever flow is showing, listed under the box; a solid red ring marks the week's big winners, a dashed one its big losers.</li>
  <li><span class="fb-sw" style="--c:var(--pc-stocks);margin-left:0"></span>stocks (SPY)<span class="fb-sw" style="--c:var(--pc-bonds)"></span>long bonds (TLT)<span class="fb-sw" style="--c:var(--pc-gold)"></span>gold (GLD)<span class="fb-sw" style="--c:var(--pc-futures)"></span>managed futures (DBMF, from May 2019)<span class="fb-sw" style="--c:var(--pc-cash)"></span>cash. Flows follow price moves, not fund-flow data, and the plan does not act on them (tested as a stocks / haven switch and as the haven picker: neither beat it).</li>
</ul>
<script type="application/json" id="fb-data">__FBDATA__</script>
<script>
__FBJS__
</script>
<script>
__SHIFTJS__
</script>
<script>
__GIFJS__
</script>
</section>
"""


def flowbox_html():
    """The money flow animation (FLOWBOX_SECTION) from data/flow_box.json (scripts/flow_box.py), or '' without it."""
    try:
        with open(FLOWBOX_PATH) as f:
            D = json.load(f)
    except (OSError, ValueError):
        return ''
    if not D.get('d') or len(D['d']) < 30:
        return ''
    data = {k: D[k] for k in ('d', 's', 'b', 'g', 'f', 'h', 'rs', 'rb', 'rg', 'rf', 'dd', 'ds', 'db', 'dg', 'df', 'vs', 'vb', 'vg', 'vf', 'vc') if k in D}
    return (FLOWBOX_SECTION.replace('__FBASOF__', _e(D.get('asOf') or D['d'][-1]), 1)
            .replace('__FBDATA__', json.dumps(data, separators=(',', ':')).replace('</', '<\\/'), 1)
            .replace('__FBJS__', FLOWBOX_JS, 1).replace('__SHIFTJS__', SHIFT_JS, 1).replace('__GIFJS__', GIF_JS, 1))


SHIFT_JS = r"""(function () {
  // "Where the value moved": which markets lost share of all the money since an earlier week and which gained it,
  // with the dollars that shifted between them (holding the earlier mix), following the money flow animation's week.
  var $ = function (id) { return document.getElementById(id); };
  var A = JSON.parse($('fb-data').textContent), N = A.d.length;
  var box = $('fb-shift');
  if (!A.vs || !box) { if (box) box.hidden = true; return; }
  var AS = [{ k: 's', n: 'Stocks', v: 'vs', c: '--pc-stocks' }, { k: 'b', n: 'Bonds', v: 'vb', c: '--pc-bonds' },
            { k: 'g', n: 'Gold', v: 'vg', c: '--pc-gold' }, { k: 'f', n: 'Managed futures', v: 'vf', c: '--pc-futures' },
            { k: 'c', n: 'Cash', v: 'vc', c: '--pc-cash' }];
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var LBN = { '-1': 'the session before', 1: 'a week', 4: 'a month', 13: '3 months', 52: 'a year' };
  var cv = $('fb-sh-cv'), cx = cv.getContext('2d'), CS;
  var lb = 52, W = 0, H = 0, dpr = 1, key = '', L = null, seen = true, loopOn = false, clock = 0, last = 0;
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  try { lb = +(localStorage.getItem('nibii-shift-lb') || 52) || 52; } catch (e) {}
  if (!LBN[lb] || (lb === -1 && !A.dd)) lb = 52;
  function col(v) { return CS.getPropertyValue(v).trim(); }
  function rgba(h, a) { h = h.replace('#', ''); return 'rgba(' + parseInt(h.slice(0, 2), 16) + ',' + parseInt(h.slice(2, 4), 16) + ',' + parseInt(h.slice(4, 6), 16) + ',' + a + ')'; }
  function money(b) { b = Math.abs(b); return b >= 1000 ? '$' + (b / 1000).toFixed(b >= 10000 ? 1 : 2) + 'T' : '$' + (b >= 10 ? Math.round(b) : b.toFixed(1)) + 'B'; }
  function pc(x) { return (x * 100).toFixed(1) + '%'; }
  function day(d) { return MON[+d.slice(5, 7) - 1] + ' ' + (+d.slice(8, 10)) + ', ' + d.slice(0, 4); }
  function week() { var i = window.nibiiFlowWeek; return (i == null || i < 0 || i >= N) ? N - 1 : i; }
  function dayIx(d) { var lo = 0, hi = A.dd.length - 1; while (lo < hi) { var m = (lo + hi + 1) >> 1; if (A.dd[m] <= d) lo = m; else hi = m - 1; } return lo; }
  // the session before: each market's size moved back by its own price change over the last session (stocks with
  // SPY, gold with GLD, bonds with 3/8 of TLT's move, as the sizes are carried between quarter ends; cash and managed
  // futures have no daily price and stay flat within a week)
  function back1(a, i) {
    var k = dayIx(A.d[i]), now = A[a.v][i];
    if (k < 1 || now == null) return null;
    var r = function (x) { var p = A[x][k - 1], q = A[x][k]; return p && q ? p / q : null; };
    if (a.k === 's') { var f = r('ds'); return f == null ? null : now * f; }
    if (a.k === 'g') { f = r('dg'); return f == null ? null : now * f; }
    if (a.k === 'b') { f = r('db'); return f == null ? null : now * Math.pow(f, 0.375); }
    if (a.k === 'f' && (A.df[k - 1] == null)) return null;
    return now;
  }
  function compute(i) {
    var day1 = lb === -1, j = day1 ? i : Math.max(0, i - lb), rows = [], Tn = 0, Tt = 0;
    var thenDate = day1 ? A.dd[Math.max(0, dayIx(A.d[i]) - 1)] : A.d[j];
    AS.forEach(function (a) {
      var now = A[a.v][i], then = day1 ? back1(a, i) : A[a.v][j];
      if (now == null || then == null || !(now > 0) || !(then > 0)) return;
      if (a.k === 'f' && (A.f[j] == null || A.f[i] == null || (day1 && then == null))) return;   // managed futures only once DBMF trades
      rows.push({ a: a, now: now, then: then }); Tn += now; Tt += then;
    });
    rows.forEach(function (r) { r.sn = r.now / Tn; r.st = r.then / Tt; r.shift = r.now - r.st * Tn; });
    var lose = rows.filter(function (r) { return r.shift < 0; }).sort(function (x, y) { return x.shift - y.shift; });
    var gain = rows.filter(function (r) { return r.shift > 0; }).sort(function (x, y) { return y.shift - x.shift; });
    var G = gain.reduce(function (s, r) { return s + r.shift; }, 0), flows = [], big = null;
    lose.forEach(function (l) { gain.forEach(function (g) { var v = -l.shift * g.shift / (G || 1); var f = { l: l, g: g, v: v }; flows.push(f); if (!big || v > big.v) big = f; }); });
    return { i: i, j: j, thenDate: thenDate, Tn: Tn, Tt: Tt, lose: lose, gain: gain, G: G, flows: flows, big: big };
  }
  function layout() {
    var w = Math.min(860, box.clientWidth - 24); if (w < 280) w = 280;
    var PH = w < 560, h = PH ? 430 : 400;
    dpr = Math.min(2, window.devicePixelRatio || 1);
    if (W !== w || H !== h) { W = w; H = h; cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr); cv.style.width = W + 'px'; cv.style.height = H + 'px'; }
    var R = compute(week()), top = PH ? 74 : 64, bot = PH ? 34 : 20, gap = 10;
    var xl = Math.round(W * (PH ? 0.34 : 0.33)), xr = Math.round(W * (PH ? 0.66 : 0.67)), bw = 10;
    var nl = R.lose.length, ng = R.gain.length, avail = H - top - bot - gap * (Math.max(nl, ng) - 1);
    var sc = R.G > 0 ? avail / R.G : 0;
    function place(list, x) {
      var y = top, used = list.reduce(function (s, r) { return s + Math.max(3, Math.abs(r.shift) * sc); }, 0) + gap * (list.length - 1);
      y = top + Math.max(0, (H - top - bot - used) / 2);
      list.forEach(function (r) { r.h = Math.max(3, Math.abs(r.shift) * sc); r.x = x; r.y = y; r.off = 0; y += r.h + gap; });
    }
    place(R.lose, xl - bw); place(R.gain, xr);
    R.flows.forEach(function (f) {
      f.w = Math.max(0.6, f.v * sc); f.y0 = f.l.y + f.l.off + f.w / 2; f.l.off += f.w;
    });
    R.gain.forEach(function (g) { R.flows.filter(function (f) { return f.g === g; }).forEach(function (f) { f.y1 = g.y + g.off + f.w / 2; g.off += f.w; }); });
    R.x0 = xl; R.x1 = xr; R.bw = bw; R.PH = PH; R.top = top;
    L = R;
    var hd = $('fb-sh-sub'), le = $('fb-sh-lede');
    var ago = lb === -1 ? 'the session before' : LBN[lb] + ' earlier';
    if (hd) hd.textContent = (lb === -1 ? 'close of ' : 'week of ') + day(A.d[R.i]) + ' against ' + ago + ' (' + day(R.thenDate) + ')';
    if (le) {
      var ch = R.Tn / R.Tt - 1;
      le.textContent = 'All five markets: ' + money(R.Tn) + ' against ' + money(R.Tt) + ' (' + (ch >= 0 ? '+' : '−') + Math.abs(ch * 100).toFixed(1) + '%). Holding the mix of ' + ago + ', ' + money(R.G) + ' of ' + (lb === -1 ? 'that day’s' : 'this week’s') + ' value shifted between them' +
        (R.big ? '; the biggest shift was ' + R.big.l.a.n + ' → ' + R.big.g.a.n + ' (' + money(R.big.v) + ').' : '.');
    }
  }
  function bez(f, u) {   // centre line of a ribbon: a cubic from the loser's right edge to the gainer's left edge
    var x0 = L.x0, x1 = L.x1, m = (x0 + x1) / 2, a = 1 - u;
    return [a * a * a * x0 + 3 * a * a * u * m + 3 * a * u * u * m + u * u * u * x1, a * a * a * f.y0 + 3 * a * a * u * f.y0 + 3 * a * u * u * f.y1 + u * u * u * f.y1];
  }
  function draw() {
    CS = getComputedStyle(document.documentElement);
    var k = week() + ':' + lb + ':' + box.clientWidth;
    if (k !== key) { key = k; layout(); }
    var R = L, ink = col('--ink'), mut = col('--muted'), fs = R.PH ? 10.5 : 11.5;
    cx.setTransform(dpr, 0, 0, dpr, 0, 0); cx.clearRect(0, 0, W, H);
    cx.font = '600 ' + (R.PH ? 10 : 11) + 'px ui-monospace, Menlo, monospace'; cx.fillStyle = mut; cx.textBaseline = 'alphabetic';
    cx.textAlign = 'right'; cx.fillText('LOST SHARE', R.x0, R.PH ? 16 : 18);
    cx.textAlign = 'left'; cx.fillText('GAINED SHARE', R.x1, R.PH ? 16 : 18);
    cx.font = '500 ' + (R.PH ? 10 : 11) + 'px ui-monospace, Menlo, monospace'; cx.textAlign = 'center';
    cx.fillText((lb === -1 ? day(A.d[R.i]) + ' vs ' + day(R.thenDate) : 'week of ' + day(A.d[R.i]) + ' vs ' + LBN[lb] + ' earlier'), W / 2, R.PH ? 34 : 38);
    cx.fillText(money(R.G) + ' shifted', W / 2, R.PH ? 48 : 52);
    // ribbons
    R.flows.forEach(function (f) {
      var c0 = col(f.l.a.c), c1 = col(f.g.a.c), g = cx.createLinearGradient(R.x0, 0, R.x1, 0);
      g.addColorStop(0, rgba(c0, 0.5)); g.addColorStop(1, rgba(c1, 0.5));
      var m = (R.x0 + R.x1) / 2, hw = f.w / 2;
      cx.beginPath(); cx.moveTo(R.x0, f.y0 - hw); cx.bezierCurveTo(m, f.y0 - hw, m, f.y1 - hw, R.x1, f.y1 - hw);
      cx.lineTo(R.x1, f.y1 + hw); cx.bezierCurveTo(m, f.y1 + hw, m, f.y0 + hw, R.x0, f.y0 + hw); cx.closePath();
      cx.fillStyle = g; cx.fill();
    });
    // the money riding the ribbons: dotted lines moving from the loser to the gainer
    cx.fillStyle = 'rgba(255,255,255,0.85)';
    R.flows.forEach(function (f) {
      if (f.w < 1.2) return;
      var r = Math.max(1, Math.min(2.6, Math.sqrt(f.w) * 0.5)), n = Math.max(6, Math.round((R.x1 - R.x0) / 16)), sh = (clock * 0.12) % 1;
      for (var q = 0; q < n; q++) { var u = (q / n + sh) % 1, p = bez(f, u); cx.beginPath(); cx.arc(p[0], p[1], r, 0, 6.2832); cx.fill(); }
    });
    // nodes and labels
    function node(r, left) {
      cx.fillStyle = col(r.a.c); cx.fillRect(r.x, r.y, R.bw, r.h);
      var tx = left ? r.x - 8 : r.x + R.bw + 8, ty = r.ly + 4, mid = r.y + r.h / 2;
      if (Math.abs(r.ly - mid) > 6) { cx.strokeStyle = mut; cx.lineWidth = 1; cx.beginPath(); cx.moveTo(left ? r.x - 2 : r.x + R.bw + 2, mid); cx.lineTo(left ? r.x - 6 : r.x + R.bw + 6, r.ly); cx.stroke(); }
      cx.textAlign = left ? 'right' : 'left';
      cx.fillStyle = ink; cx.font = '600 ' + (fs + 1) + 'px "Space Grotesk", system-ui, sans-serif'; cx.fillText(r.a.n, tx, ty - (R.PH ? 12 : 7));
      cx.font = '500 ' + fs + 'px ui-monospace, Menlo, monospace';
      var v = (left ? '−' : '+') + money(r.shift), s = pc(r.st) + ' → ' + pc(r.sn);
      if (R.PH) { cx.fillText(v, tx, ty + 1); cx.fillStyle = col('--ink-2') || ink; cx.fillText(s, tx, ty + 13); }
      else { cx.fillText(v + ' · ' + s + ' of all', tx, ty + 7); }
    }
    function spread(list) {   // label lines: at each bar's middle, pushed apart so they never overlap, kept inside the canvas
      var gapL = R.PH ? 40 : 30, lo = R.top + 4, hi = H - (R.PH ? 30 : 16);
      list.forEach(function (r) { r.ly = r.y + r.h / 2; });
      for (var q = 1; q < list.length; q++) list[q].ly = Math.max(list[q].ly, list[q - 1].ly + gapL);
      if (list.length && list[list.length - 1].ly > hi) { list[list.length - 1].ly = hi; for (q = list.length - 2; q >= 0; q--) list[q].ly = Math.min(list[q].ly, list[q + 1].ly - gapL); }
      list.forEach(function (r) { r.ly = Math.max(lo, r.ly); });
    }
    spread(R.lose); spread(R.gain);
    R.lose.forEach(function (r) { node(r, true); }); R.gain.forEach(function (r) { node(r, false); });
    if (!R.flows.length) { cx.textAlign = 'center'; cx.fillStyle = mut; cx.fillText('No change in the mix.', W / 2, H / 2); }
  }
  function frame(now) {
    var dt = Math.min(0.05, (now - (last || now)) / 1000); last = now;
    if (!reduce) clock += dt;
    draw();
    if (seen) requestAnimationFrame(frame); else loopOn = false;
  }
  function kick() { if (!loopOn) { loopOn = true; last = 0; requestAnimationFrame(frame); } }
  var seg = $('fb-sh-lb');
  function setLb(v) { lb = v; key = ''; [].forEach.call(seg.querySelectorAll('button'), function (b) { b.setAttribute('aria-pressed', String(+b.dataset.v === lb)); }); try { localStorage.setItem('nibii-shift-lb', String(lb)); } catch (e) {} kick(); }
  seg.addEventListener('click', function (e) { var b = e.target.closest('button'); if (b) setLb(+b.dataset.v); });
  setLb(lb);
  if ('IntersectionObserver' in window) new IntersectionObserver(function (es) { seen = es[0].isIntersecting; if (seen) kick(); }).observe(cv);
  window.addEventListener('resize', function () { key = ''; kick(); });
  window.nibiiShiftCanvas = cv;
  kick();
})();
"""

GIF_JS = r"""(function () {
  // Save GIF: records about 5 seconds of an animation from its canvases and downloads it as an animated GIF
  // (a 256-colour palette built from the recorded frames, LZW-coded; nothing leaves the browser).
  function palette(frames) {
    var hist = new Uint32Array(65536), i, f, d;
    for (f = 0; f < frames.length; f += 2) { d = frames[f]; for (i = 0; i < d.length; i += 16) hist[((d[i] >> 3) << 11) | ((d[i + 1] >> 2) << 5) | (d[i + 2] >> 3)]++; }
    var keys = [];
    for (i = 0; i < 65536; i++) if (hist[i]) keys.push(i);
    keys.sort(function (a, b) { return hist[b] - hist[a]; });
    keys = keys.slice(0, 256);
    var pal = keys.map(function (k) { return [((k >> 11) << 3) + 4, (((k >> 5) & 63) << 2) + 2, ((k & 31) << 3) + 4]; });
    while (pal.length < 256) pal.push([0, 0, 0]);
    return pal;
  }
  function lzw(ix, out) {
    var minc = 8, clear = 256, eoi = 257, size = 9, next = 258, cur = 0, sh = 0, bytes = [];
    var tab = lzw.tab || (lzw.tab = new Int32Array(1 << 20)), gen = lzw.gen || (lzw.gen = new Int32Array(1 << 20)), g = (lzw.g = (lzw.g || 0) + 1);
    function emit(c) { cur |= c << sh; sh += size; while (sh >= 8) { bytes.push(cur & 255); cur >>>= 8; sh -= 8; } }
    emit(clear);
    var ib = ix[0];
    for (var i = 1; i < ix.length; i++) {
      var k = ix[i], key = (ib << 8) | k;
      if (gen[key] === g) { ib = tab[key]; continue; }
      emit(ib);
      if (next === 4096) { emit(clear); next = 258; size = 9; g = (lzw.g = lzw.g + 1); }
      else { if (next >= (1 << size)) size++; tab[key] = next++; gen[key] = g; }
      ib = k;
    }
    emit(ib); emit(eoi);
    if (sh > 0) bytes.push(cur & 255);
    out.push(minc);
    for (var p = 0; p < bytes.length; p += 255) { var n = Math.min(255, bytes.length - p); out.push(n); for (var q = 0; q < n; q++) out.push(bytes[p + q]); }
    out.push(0);
  }
  function encode(frames, w, h, delay, colours) {   // delay: hundredths of a second, one for all or one per frame; colours: a fixed palette of 256
    var pal = colours || palette(frames), map = new Int16Array(65536).fill(-1), out = [], i;
    function idx(r, g, b) {
      var k = ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3), m = map[k];
      if (m >= 0) return m;
      var best = 0, bd = 1e9;
      for (var p = 0; p < 256; p++) { var c = pal[p], d = (c[0] - r) * (c[0] - r) * 2 + (c[1] - g) * (c[1] - g) * 4 + (c[2] - b) * (c[2] - b) * 3; if (d < bd) { bd = d; best = p; } }
      map[k] = best; return best;
    }
    function u16(v) { out.push(v & 255, (v >> 8) & 255); }
    'GIF89a'.split('').forEach(function (c) { out.push(c.charCodeAt(0)); });
    u16(w); u16(h); out.push(0xF7, 0, 0);
    pal.forEach(function (c) { out.push(c[0], c[1], c[2]); });
    out.push(0x21, 0xFF, 0x0B); 'NETSCAPE2.0'.split('').forEach(function (c) { out.push(c.charCodeAt(0)); }); out.push(3, 1, 0, 0, 0);
    var ix = new Uint8Array(w * h);
    frames.forEach(function (d, fi) {
      out.push(0x21, 0xF9, 4, 0x04); u16(delay.length ? delay[fi] : delay); out.push(0, 0);
      out.push(0x2C); u16(0); u16(0); u16(w); u16(h); out.push(0);
      for (i = 0; i < w * h; i++) ix[i] = idx(d[i * 4], d[i * 4 + 1], d[i * 4 + 2]);
      lzw(ix, out);
    });
    out.push(0x3B);
    return new Uint8Array(out);
  }
  // record(button, paint, w, h, name): paint(ctx, w, h) draws one frame; 5 seconds at 10 frames a second
  function record(btn, paint, w, h, name) {
    if (btn.disabled) return;
    var fps = 10, total = 50, frames = [], c = document.createElement('canvas'), label = btn.textContent;
    c.width = w; c.height = h;
    var x = c.getContext('2d', { willReadFrequently: true });
    btn.disabled = true;
    var iv = setInterval(function () {
      try { paint(x, w, h); frames.push(x.getImageData(0, 0, w, h).data); }
      catch (e) { clearInterval(iv); btn.disabled = false; btn.textContent = label; return; }
      btn.textContent = 'Recording… ' + Math.ceil((total - frames.length) / fps) + 's';
      if (frames.length < total) return;
      clearInterval(iv); btn.textContent = 'Making GIF…';
      setTimeout(function () {
        var blob = new Blob([encode(frames, w, h, Math.round(100 / fps))], { type: 'image/gif' }), a = document.createElement('a');
        a.href = URL.createObjectURL(blob); a.download = name; document.body.appendChild(a); a.click();
        setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 5000);
        btn.disabled = false; btn.textContent = label;
      }, 30);
    }, 1000 / fps);
  }
  function bg() { return getComputedStyle(document.documentElement).getPropertyValue('--surface').trim() || '#111'; }
  function stack(cs, width) {   // the given canvases one under another, scaled to one width
    cs = cs.filter(function (c) { return c && c.width && c.height && c.offsetParent !== null; });
    var hs = cs.map(function (c) { return Math.round(c.height * width / c.width); });
    var h = hs.reduce(function (s, v) { return s + v; }, 0);
    return { w: width, h: h - (h % 2), paint: function (x, w, hh) { x.fillStyle = bg(); x.fillRect(0, 0, w, hh); var y = 0; cs.forEach(function (c, i) { x.drawImage(c, 0, y, w, hs[i]); y += hs[i]; }); } };
  }
  function stamp() { var d = document.getElementById('fb-data'); try { var A = JSON.parse(d.textContent); var i = window.nibiiFlowWeek; return A.d[(i == null ? A.d.length - 1 : i)]; } catch (e) { return 'week'; } }
  var b1 = document.getElementById('fb-gif'), b2 = document.getElementById('fb-sh-gif');
  if (b1) b1.addEventListener('click', function () {
    var s = stack([document.getElementById('fb-trend'), document.getElementById('fb-cv')], Math.min(600, document.getElementById('fb-cv').clientWidth || 600));
    record(b1, s.paint, s.w, s.h, 'money-flow-' + stamp() + '.gif');
  });
  if (b2) b2.addEventListener('click', function () {
    var c = document.getElementById('fb-sh-cv'), s = stack([c], Math.min(640, c.clientWidth || 640));
    record(b2, s.paint, s.w, s.h, 'value-shift-' + stamp() + '.gif');
  });
  window.nibiiGifEncode = encode;
})();
"""

FLOWBOX_JS = r"""(function () {
  var $ = function (id) { return document.getElementById(id); };
  var A = JSON.parse($('fb-data').textContent), N = A.d.length;
  var AS = [{ k: 's', n: 'SPY', c: '--pc-stocks' }, { k: 'b', n: 'TLT', c: '--pc-bonds' }, { k: 'g', n: 'GLD', c: '--pc-gold' }, { k: 'c', n: 'Cash', c: '--pc-cash' }, { k: 'f', n: 'DBMF', c: '--pc-futures' }];
  var Q = AS.length;
  var HELD = { s: ['Stocks', '--pc-stocks'], g: ['Gold', '--pc-gold'], b: ['Bonds', '--pc-bonds'], c: ['Cash', '--pc-cash'], f: ['Managed futures', '--pc-futures'] };
  var MON = ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'];
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var cv = $('fb-cv'), cx = cv.getContext('2d'), CS;
  var t = N - 1, playing = false, speed = 0.5, mode = 'mom', red = false, sizeBy = 'share', look = 'dots', swarm = [], frameNo = 0, swarmKey = '', PER = 0, lastFl = '', parts = [], reds = [], last = 0, lastI = -1, lastKey = '';
  var trail = document.createElement('canvas');
  try { speed = +(localStorage.getItem('nibii-flow-speed2') || 0.5); mode = localStorage.getItem('nibii-flow-mode') || 'mom'; red = localStorage.getItem('nibii-flow-red') === '1'; sizeBy = localStorage.getItem('nibii-flow-size') || 'share'; look = localStorage.getItem('nibii-flow-look') || 'dots'; } catch (e) {}
  function col(v) { return CS.getPropertyValue(v).trim(); }
  function hex3(h) { h = h.replace('#', ''); return [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)]; }
  function rgba(h, a) { var c = hex3(h); return 'rgba(' + c[0] + ',' + c[1] + ',' + c[2] + ',' + a + ')'; }
  function ret(k, i, n) { if (k === 'c' || i - n < 0) return 0; var a = A[k][i - n], b = A[k][i]; return a && b ? b / a - 1 : 0; }
  function avail(k, i) { return k !== 'f' || (A.f[i - 13] != null); }
  // weekly RSI (14 weeks, Wilder) from the weekly closes
  var RW = {};
  AS.forEach(function (a) {
    if (a.k === 'c') return;
    var out = new Array(N).fill(null), ag = 0, al = 0, cnt = 0, prev = null;
    for (var i = 0; i < N; i++) {
      var v = A[a.k][i]; if (v == null) { prev = null; cnt = 0; ag = 0; al = 0; continue; }
      if (prev != null) {
        var ch = v - prev, g = Math.max(ch, 0), l = Math.max(-ch, 0); cnt++;
        if (cnt <= 14) { ag += g / 14; al += l / 14; } else { ag = (ag * 13 + g) / 14; al = (al * 13 + l) / 14; }
        if (cnt >= 14) out[i] = al === 0 ? 100 : 100 - 100 / (1 + ag / al);
      }
      prev = v;
    }
    RW[a.k] = out;
  });
  // where each close sits in its last 52 weeks' range of weekly closes: 0 = at the low, 1 = at the high
  var RG = {};
  AS.forEach(function (a) {
    if (a.k === 'c') return;
    var out = new Array(N).fill(null);
    for (var i = 0; i < N; i++) {
      var v = A[a.k][i]; if (v == null) continue;
      var lo = Infinity, hi = -Infinity, n = 0;
      for (var j = Math.max(0, i - 51); j <= i; j++) { var x = A[a.k][j]; if (x == null) continue; lo = Math.min(lo, x); hi = Math.max(hi, x); n++; }
      if (n >= 26) out[i] = hi > lo ? (v - lo) / (hi - lo) : 0.5;
    }
    RG[a.k] = out;
  });
  function rsiAt(k, i) { if (k === 'c') return 50; var v = mode === 'rsiw' ? RW[k][i] : A['r' + k][i]; return v == null ? null : v; }
  // one week's reading. S = flow strength: above zero pulls money in, below zero pushes it out.
  function at(ii) {
    var on = AS.map(function (a) { return avail(a.k, ii) && (mode === 'mom' || rsiAt(a.k, ii) != null); }), n = on.filter(Boolean).length;
    var r0 = AS.map(function (a) { return ret(a.k, ii, 1); }), r1 = AS.map(function (a) { return ret(a.k, ii, 4); }), r3 = AS.map(function (a) { return ret(a.k, ii, 13); });
    var rs = AS.map(function (a) { return rsiAt(a.k, ii); }), sc, S, share;
    if (mode === 'mom') {
      // an asset's score is the weaker of its 1 + 3 month blend and its last month, so a falling month counts as falling.
      // Money only flows into a positive score; anything negative sends money out, and cash (0%) takes up the difference:
      // it fills when most are falling and empties into the risers when most are rising.
      sc = AS.map(function (a, q) { return a.k === 'c' ? 0 : Math.min(0.5 * r1[q] + 0.5 * r3[q], r1[q]); });
      var mu = sc.reduce(function (a, b, q) { return a + (on[q] ? b : 0); }, 0) / n;
      var ex = sc.map(function (v, q) { return on[q] ? Math.exp(7 * (v - mu)) : 0; }), tot = ex.reduce(function (a, b) { return a + b; }, 0);
      share = ex.map(function (v) { return v / tot; });
      S = AS.map(function (a, q) { return on[q] && a.k !== 'c' ? sc[q] * 2 : 0; });
      S[3] = -S.reduce(function (a, b) { return a + b; }, 0);
    } else {
      // RSI above 50 draws money in, below 50 sends it out; cash is the sidelines and balances the rest
      S = AS.map(function (a, q) { return on[q] && a.k !== 'c' ? (rs[q] - 50) / 50 * 0.3 : 0; });
      var net = S.reduce(function (a, b) { return a + b; }, 0); S[3] = -net;
      var ex2 = AS.map(function (a, q) { return on[q] ? Math.exp(3 * (a.k === 'c' ? 0 : (rs[q] - 50) / 50)) : 0; }), t2 = ex2.reduce(function (a, b) { return a + b; }, 0);
      share = ex2.map(function (v) { return v / t2; });
    }
    // the 1-week layer: each asset's last week against the average of the five
    // the 1-week layer: last week's move against cash at 0%, so only a rising week draws money in
    var S1 = AS.map(function (a, q) { return on[q] && a.k !== 'c' ? r0[q] * 5 : 0; });
    S1[3] = -S1.reduce(function (a, b) { return a + b; }, 0);
    var mtot = 0, mv = AS.map(function (a, q) { var v = on[q] && A['v' + a.k] ? A['v' + a.k][ii] : null; if (v) mtot += v; return v; });
    var sv = AS.map(function (a, q) {
      if (sizeBy === 'mkt') return mv[q] && mtot ? mv[q] / mtot : null;
      if (sizeBy === 'rng') return a.k === 'c' ? 0.5 : RG[a.k][ii];
      if (sizeBy === 'rsi') { if (a.k === 'c') return 0.5; var r = mode === 'rsiw' ? RW[a.k][ii] : A['r' + a.k][ii]; return r == null ? null : r / 100; }
      return null;
    });
    var dv = AS.map(function () { return null; });
    if (sizeBy === 'mkt' && mtot) {
      // flows in dollars: each market's change in value over the last month (1 week for the red layer), against the total
      var vAt = function (a, q, j) { return on[q] && A['v' + a.k] && j >= 0 ? A['v' + a.k][j] : null; };
      dv = AS.map(function (a, q) { var x = vAt(a, q, ii), y = vAt(a, q, ii - 4); return x != null && y != null ? x - y : null; });
      S = dv.map(function (v) { return v == null ? 0 : v / mtot * 12; });
      S1 = AS.map(function (a, q) { var x = vAt(a, q, ii), y = vAt(a, q, ii - 1); return x != null && y != null ? (x - y) / mtot * 24 : 0; });
    }
    return { on: on, n: n, r0: r0, r1: r1, r3: r3, rs: rs, S: S, S1: S1, share: share, sv: sv, mv: mv, dv: dv, mtot: mtot };
  }
  function read(tt) {
    var i = Math.max(13, Math.min(N - 1, Math.floor(tt))), j = Math.min(N - 1, i + 1), f = tt - Math.floor(tt), a = at(i), b = at(j);
    function mix(x, y) { return x.map(function (v, q) { return v == null || y[q] == null ? (f < 0.5 ? v : y[q]) : v + (y[q] - v) * f; }); }
    var o = f < 0.5 ? a : b;
    return { mtot: f < 0.5 ? a.mtot : b.mtot, dv: mix(a.dv, b.dv), mv: mix(a.mv, b.mv), sv: mix(a.sv, b.sv), share: mix(a.share, b.share), S: mix(a.S, b.S), S1: mix(a.S1, b.S1), r0: mix(a.r0, b.r0), r1: mix(a.r1, b.r1), r3: mix(a.r3, b.r3), rs: mix(a.rs, b.rs), on: o.on, n: o.n, i: f < 0.5 ? i : j };
  }
  var W, H, C, CB;
  function layout() {
    var w = Math.min(820, cv.parentNode.clientWidth); var h = Math.round(w < 520 ? Math.max(420, w * 1.2) : Math.max(360, Math.min(560, w * 0.72)));
    var dpr = window.devicePixelRatio || 1; cv.width = w * dpr; cv.height = h * dpr; cv.style.height = h + 'px'; cv.style.width = w + 'px'; cx.setTransform(dpr, 0, 0, dpr, 0, 0);
    swarm = []; swarmKey = '';
    drawTrend();
    W = w; H = h; trail.width = w * dpr; trail.height = h * dpr; trail.getContext('2d').setTransform(dpr, 0, 0, dpr, 0, 0); lastI = -1;
    C = CB = [[W * 0.5, H * 0.27], [W * 0.18, H * 0.52], [W * 0.82, H * 0.52], [W * 0.32, H * 0.83], [W * 0.68, H * 0.83]];
    var st = $('fb-strip'), sx = st.getContext('2d'), sw = st.clientWidth || W; st.width = sw * dpr; st.height = 10 * dpr; sx.setTransform(dpr, 0, 0, dpr, 0, 0);
    for (var i = 0; i < N; i++) { sx.fillStyle = col(HELD[A.h[i]][1]); sx.fillRect(i / N * sw, 0, Math.ceil(sw / N) + 0.5, 10); }
  }

  // the last 6 months, in shape: each line runs from its own 6-month low (bottom) to its high (top), on a log scale
  var tHide = {};
  try { tHide = JSON.parse(localStorage.getItem('nibii-flow-thide') || '{}') || {}; } catch (e) {}
  function tCol(q) { return q === 0 ? col('--ink') : col(AS[q].c); }   // SPY in white (ink) on this chart
  var TR = $('fb-trend'), tHover = null, tEnd = A.dd ? A.dd.length - 1 : 0, tWeek = -1, TS = 0;
  function trendTo(i) {      // the daily index of the animation's week (its last session)
    var d = A.d[i], lo = 0, hi = A.dd.length - 1;
    while (lo < hi) { var m = (lo + hi + 1) >> 1; if (A.dd[m] <= d) lo = m; else hi = m - 1; }
    return lo;
  }
  function drawTrend() {
    if (!TR || !A.dd || !A.dd.length) return;
    var w = Math.min(820, TR.parentNode.clientWidth), h = w < 520 ? 170 : 190, dpr = window.devicePixelRatio || 1;
    TR.width = w * dpr; TR.height = h * dpr; TR.style.width = w + 'px'; TR.style.height = h + 'px';
    var g = TR.getContext('2d'); g.setTransform(dpr, 0, 0, dpr, 0, 0); g.clearRect(0, 0, w, h);
    var L = 44, Rr = w < 520 ? 84 : 104, T = 30, B = 22, pw = w - L - Rr, ph = h - T - B;
    TS = Math.max(0, tEnd - 125); var n = tEnd - TS + 1, DD = A.dd.slice(TS, tEnd + 1);
    var keys = [['s', 0], ['b', 1], ['g', 2], ['f', 4]], ser = [];
    keys.forEach(function (kq) {
      if (tHide[kq[1]]) return;
      var v = A['d' + kq[0]].slice(TS, tEnd + 1), lo = Infinity, hi = -Infinity;
      v.forEach(function (x) { if (x != null && x > 0) { lo = Math.min(lo, Math.log(x)); hi = Math.max(hi, Math.log(x)); } });
      if (!isFinite(lo)) return;
      ser.push({ q: kq[1], y: v.map(function (x) { return x == null || x <= 0 ? null : hi > lo ? (Math.log(x) - lo) / (hi - lo) : 0.5; }) });
    });
    function X(i) { return L + (n > 1 ? i / (n - 1) : 0) * pw; }
    function Y(v) { return T + (1 - v) * ph; }
    g.font = '600 12px "Space Grotesk", system-ui, sans-serif'; g.fillStyle = col('--ink'); g.textAlign = 'left';
    var de = DD[n - 1], ttl = '6 months to ' + MON[+de.slice(5, 7) - 1] + ' ' + (+de.slice(8, 10)) + ', ' + de.slice(0, 4) + ', shape';
    g.fillText(ttl, 12, 18);
    g.font = '500 11px "Space Grotesk", system-ui, sans-serif'; g.fillStyle = col('--muted');
    var sub = w < 520 ? '' : 'each line from its own 6-month low (bottom) to high (top)';
    g.fillText(sub, 12 + g.measureText(ttl).width + 30, 18);
    g.strokeStyle = col('--grid'); g.lineWidth = 1; g.fillStyle = col('--muted'); g.font = '500 10px ui-monospace, "SF Mono", Menlo, monospace'; g.textAlign = 'right';
    [[1, 'High'], [0.5, 'Mid'], [0, 'Low']].forEach(function (r) { g.beginPath(); g.moveTo(L, Y(r[0]) + 0.5); g.lineTo(L + pw, Y(r[0]) + 0.5); g.stroke(); g.fillText(r[1], L - 6, Y(r[0]) + 3); });
    g.textAlign = 'center';
    for (var i = 1; i < n; i++) if (DD[i].slice(5, 7) !== DD[i - 1].slice(5, 7)) { g.fillText(MON[+DD[i].slice(5, 7) - 1] + (DD[i].slice(5, 7) === '01' ? ' ' + DD[i].slice(2, 4) : ''), X(i), h - 6); g.beginPath(); g.moveTo(X(i) + 0.5, T + ph); g.lineTo(X(i) + 0.5, T + ph + 4); g.stroke(); }
    ser.forEach(function (s) {
      g.strokeStyle = tCol(s.q); g.lineWidth = 2; g.lineJoin = 'round'; g.beginPath(); var on = false;
      s.y.forEach(function (v, i) { if (v == null) { on = false; return; } if (!on) { g.moveTo(X(i), Y(v)); on = true; } else g.lineTo(X(i), Y(v)); });
      g.stroke();
    });
    // end labels, nudged apart
    var ends = ser.map(function (s) { var v = s.y[n - 1]; return { q: s.q, v: v, y: v == null ? null : Y(v) }; }).filter(function (e) { return e.y != null; });
    ends.sort(function (a, b) { return a.y - b.y; });
    for (var k = 1; k < ends.length; k++) if (ends[k].y - ends[k - 1].y < 14) ends[k].y = ends[k - 1].y + 14;
    var over = ends.length ? ends[ends.length - 1].y - (T + ph + 4) : 0;
    if (over > 0) ends.forEach(function (e) { e.y -= over; });
    ends.forEach(function (e) {
      g.fillStyle = tCol(e.q); g.beginPath(); g.arc(X(n - 1), Y(e.v), 3.5, 0, Math.PI * 2); g.fill();
      g.textAlign = 'left'; g.font = '600 11px ui-monospace, "SF Mono", Menlo, monospace';
      g.fillText(AS[e.q].n + ' ' + Math.round(e.v * 100) + '%', X(n - 1) + 8, e.y + 4);
    });
    if (tHover != null) {
      var hi2 = Math.max(0, Math.min(n - 1, tHover)), hx = X(hi2);
      g.strokeStyle = col('--muted'); g.setLineDash([3, 3]); g.beginPath(); g.moveTo(hx + 0.5, T); g.lineTo(hx + 0.5, T + ph); g.stroke(); g.setLineDash([]);
      var rows = ser.filter(function (s) { return s.y[hi2] != null; }).map(function (s) { return [AS[s.q].n + ' ' + Math.round(s.y[hi2] * 100) + '%', s.q]; });
      var d0 = DD[hi2], head = MON[+d0.slice(5, 7) - 1] + ' ' + (+d0.slice(8, 10));
      g.font = '500 11px ui-monospace, "SF Mono", Menlo, monospace'; var bw = 12 + Math.max.apply(null, rows.map(function (r) { return g.measureText(r[0]).width; }).concat([g.measureText(head).width])) + 12;
      var bx = hx + 10 + bw > L + pw ? hx - 10 - bw : hx + 10, by = T + 2, bh = 18 + rows.length * 14;
      g.fillStyle = rgba(col('--surface') || col('--surface'), 0.92); g.strokeStyle = col('--hairline'); g.beginPath(); if (g.roundRect) g.roundRect(bx, by, bw, bh, 6); else g.rect(bx, by, bw, bh); g.fill(); g.stroke();
      g.textAlign = 'left'; g.fillStyle = col('--ink'); g.fillText(head, bx + 8, by + 13);
      rows.forEach(function (r, k) { g.fillStyle = tCol(r[1]); g.fillText(r[0], bx + 8, by + 27 + k * 14); });
    }
  }
  function tMarks() { document.querySelectorAll('#fb-tchips button').forEach(function (b) { b.setAttribute('aria-pressed', String(!tHide[b.dataset.q])); }); }
  if ($('fb-tchips')) {
    $('fb-tchips').onclick = function (e) {
      var b = e.target.closest('button'); if (!b) return;
      tHide[b.dataset.q] = !tHide[b.dataset.q];
      try { localStorage.setItem('nibii-flow-thide', JSON.stringify(tHide)); } catch (x) {}
      tMarks(); drawTrend();
    };
    tMarks();
  }
  if (TR) {
    TR.addEventListener('pointermove', function (e) {
      var r = TR.getBoundingClientRect(), L = 44, Rr = r.width < 520 ? 84 : 104, pw = r.width - L - Rr;
      var nn = tEnd - TS; tHover = Math.round((e.clientX - r.left - L) / pw * nn); if (tHover < 0 || tHover > nn) tHover = null; drawTrend();
    });
    TR.addEventListener('pointerleave', function () { tHover = null; drawTrend(); });
  }
  function radius(share, n) { var R = Math.min(W, H) * 0.125; return Math.max(R * 0.5, Math.min(R * 1.9, R * Math.sqrt(share * n))); }
  function weights(S) {
    var src = S.map(function (s) { return s < -0.004 ? -s : 0; }), snk = S.map(function (s) { return s > 0.004 ? s : 0; });
    return { src: src, snk: snk, srcT: src.reduce(function (a, b) { return a + b; }, 0), snkT: snk.reduce(function (a, b) { return a + b; }, 0) };
  }
  function pick(w, tot) { var u = Math.random() * tot, q = 0; while (q < w.length - 1 && (u > w[q] || !w[q])) { u -= w[q]; q++; } return q; }

  var loopOn = false, seen = true;
  function kick() { if (!loopOn) { loopOn = true; last = 0; requestAnimationFrame(frame); } }
  function frame(now) {
    var dt = Math.min(0.05, (now - (last || now)) / 1000); last = now;
    if (playing) { t += dt * speed; if (t >= N - 1) { t = N - 1; setPlay(false); } $('fb-pos').value = Math.floor(t); }
    CS = getComputedStyle(document.documentElement);
    var R = read(t), dots = sizeBy !== 'share';
    window.nibiiFlowWeek = R.i;
    if (A.dd && R.i !== tWeek) { tWeek = R.i; tEnd = trendTo(R.i); drawTrend(); }
    var rad = R.share.map(function (s, q) {
      if (!R.on[q]) return Math.min(W, H) * 0.06;
      if (!dots) return radius(s, R.n);
      if (sizeBy === 'mkt') { var mx = Math.max.apply(null, R.sv.map(function (v) { return v || 0; })) || 1; return Math.max(4, Math.min(W, H) * 0.25 * Math.sqrt((R.sv[q] || 0) / mx)); }
      var v = R.sv[q] == null ? 0.5 : Math.max(0, Math.min(1, R.sv[q])), mx = Math.min(W, H) * 0.17, mn = Math.max(5, Math.min(W, H) * 0.012);
      return mn + (mx - mn) * Math.pow(v, 1.4);
    });
    var PH = W < 520, sc = W / 800, cols = AS.map(function (a) { return col(a.c); }), hot = col('--neg');
    var L0 = weights(R.S), L1 = weights(R.S1);
    var lead = -1, best = -Infinity;
    for (var q = 0; q < Q; q++) if (R.on[q] && R.share[q] > best) { best = R.share[q]; lead = q; }
    cx.clearRect(0, 0, W, H);
    frameNo++;
    // dots: the box holds a fixed number of dots (the money); each asset's cloud holds its share of them
    var DOTS = look !== 'bubbles', BOTH = look === 'both', rcl = null, tgt = null;
    var MKT = sizeBy === 'mkt';
    if (DOTS) {
      var M = W < 520 ? 520 : 950;
      if (MKT && !PER) {      // dollars per dot: the biggest total in the whole history fills the box's usual dot count
        var mxT = 0;
        for (var wi = 0; wi < N; wi++) { var tt = 0; AS.forEach(function (a) { var v = A['v' + a.k] && A['v' + a.k][wi]; if (v && (a.k !== 'f' || A.f[wi] != null)) tt += v; }); mxT = Math.max(mxT, tt); }
        PER = mxT / M;
      }
      var wv = AS.map(function (a, q) { if (!R.on[q]) return 0; if (sizeBy === 'share') return R.share[q]; if (sizeBy === 'mkt') return Math.max(0.0012, R.sv[q] || 0); var v = R.sv[q] == null ? 0.5 : Math.max(0, Math.min(1, R.sv[q])); return 0.01 + v * v; });
      var wt = wv.reduce(function (x, y) { return x + y; }, 0);
      tgt = MKT ? AS.map(function (a, q) { return R.on[q] && R.mv[q] ? Math.max(1, Math.round(R.mv[q] / PER)) : 0; }) : wv.map(function (v) { return Math.round(M * v / wt); });
      if (MKT) M = tgt.reduce(function (x, y) { return x + y; }, 0);
      var spc = Math.min(W, H) * (W < 520 ? 0.0135 : 0.0105);
      rcl = tgt.map(function (n, q) { return R.on[q] ? Math.max(5, spc * Math.sqrt(n)) : Math.min(W, H) * 0.06; });
      // only shrink (all by one factor, keeping proportions) if the biggest cloud is wider than the box itself
      var rmx = Math.max.apply(null, rcl.filter(function (_, q) { return R.on[q]; })), fit = Math.min(1, (H - 80) / 2 / rmx, (W - 20) / 2 / rmx);
      if (fit < 1) rcl = rcl.map(function (r, q) { return R.on[q] ? Math.max(4, r * fit) : r; });
      rad = rcl;
      var skey = MKT ? 'mkt' + W : 'n' + M;
      if (swarmKey !== skey) {
        swarmKey = skey;
        swarm = []; var qi = 0, acc = 0;
        while (qi < Q - 1 && !tgt[qi]) qi++;
        for (var m = 0; m < M; m++) { while (qi < Q - 1 && m >= acc + tgt[qi]) { acc += tgt[qi]; qi++; while (qi < Q - 1 && !tgt[qi]) qi++; } swarm.push(newDot(qi, true)); }
      }
    }
    // nudge each centre inward just enough for its cloud or bubble to sit inside the box
    C = CB.map(function (c, q) {
      var r = rad[q]; if (!R.on[q] || 2 * r > W - 20 || 2 * r > H - 80) return c;
      return [Math.max(10 + r, Math.min(W - 10 - r, c[0])), Math.max(70 + r, Math.min(H - 10 - r, c[1]))];
    });
    // doors: a gate on each cloud or bubble, facing the middle of the box; money leaves and enters only through it
    var cxm = 0, cym = 0, nOnC = 0;
    C.forEach(function (c, q) { if (R.on[q]) { cxm += c[0]; cym += c[1]; nOnC++; } });
    cxm /= nOnC || 1; cym /= nOnC || 1;
    var DR = C.map(function (c, q) { var dx = cxm - c[0], dy = cym - c[1], l = Math.hypot(dx, dy) || 1; return { x: c[0] + dx / l * (rad[q] + 3), y: c[1] + dy / l * (rad[q] + 3), ux: dx / l, uy: dy / l }; });
    var OD = { x: W / 2, y: H - 9, ux: 0, uy: -1 };     // the box's own door, in market-size mode: value gone / new value
    function doorPt(dd, w) { var k = w === 's' ? dd.s : w === 'z' ? dd.z : -1; return k >= 0 ? DR[k] : OD; }
    function edgePt(x, y) {   // a point on the box's border: the nearest one to (x, y), or a random one
      var x0 = 8, x1 = W - 8, y0 = 64, y1 = H - 8;
      if (x == null) { var u = Math.random() * 2 * ((x1 - x0) + (y1 - y0)); if (u < x1 - x0) return [x0 + u, y0]; u -= x1 - x0; if (u < y1 - y0) return [x1, y0 + u]; u -= y1 - y0; if (u < x1 - x0) return [x1 - u, y1]; u -= x1 - x0; return [x0, y1 - u]; }
      var dl = x - x0, dr = x1 - x, dt2 = y - y0, db = y1 - y, m = Math.min(dl, dr, dt2, db);
      return m === dl ? [x0, y] : m === dr ? [x1, y] : m === dt2 ? [x, y0] : [x, y1];
    }
    function newDot(q, place) {
      var d = { q: q, mig: false, r: Math.sqrt(Math.random()), a: Math.random() * Math.PI * 2 };
      if (place) { d.x = C[q][0] + Math.cos(d.a) * d.r * rcl[q]; d.y = C[q][1] + Math.sin(d.a) * d.r * rcl[q]; }
      return d;
    }

    // airflow: every streak is aimed at one destination from birth, bows out to the side and curls in, steers round the
    // other bubbles and ends inside it
    function spawn(pt, L) {
      pt.dead = true;
      if (L.srcT < 0.01 || L.snkT < 0.01) return;
      var s = pick(L.src, L.srcT), z = pick(L.snk, L.snkT), an = Math.atan2(C[z][1] - C[s][1], C[z][0] - C[s][0]) + (Math.random() - 0.5) * 1.6;
      var jt = (Math.random() - 0.5) * 14; pt.x = DR[s].x - DR[s].uy * jt + DR[s].ux * 2; pt.y = DR[s].y + DR[s].ux * jt + DR[s].uy * 2;
      pt.s = s; pt.z = z; pt.d0 = Math.hypot(DR[z].x - pt.x, DR[z].y - pt.y) || 1; pt.bow = (Math.random() - 0.5) * 1.5; pt.age = 0; pt.dead = false;
      pt.sp = (90 + 520 * Math.min(1, (L.src[s] + L.snk[z]) * 2.2)) * sc * (0.8 + Math.random() * 0.4);
    }
    function step(pt, dt2, L) {
      var dx = DR[pt.z].x - pt.x, dy = DR[pt.z].y - pt.y, d = Math.hypot(dx, dy) || 1, ux = dx / d, uy = dy / d;
      var k = Math.min(1, d / pt.d0), bend = pt.bow * k * k;
      var vx = (ux - uy * bend) * pt.sp, vy = (uy + ux * bend) * pt.sp;
      for (var q = 0; q < Q; q++) {
        if (q === pt.z || !R.on[q]) continue;
        var ox = pt.x - C[q][0], oy = pt.y - C[q][1], od = Math.hypot(ox, oy) || 1, edge = rad[q] + 14 * sc;
        if (od < edge + 30 * sc) { var push = Math.min(1, (edge + 30 * sc - od) / (30 * sc)) * pt.sp * 1.4; vx += ox / od * push; vy += oy / od * push; }
      }
      var x0 = pt.x, y0 = pt.y, prog = 1 - Math.min(1, d / pt.d0);
      pt.x += vx * dt2; pt.y += vy * dt2; pt.age += dt2;
      if (Math.hypot(DR[pt.z].x - pt.x, DR[pt.z].y - pt.y) < 6 || Math.hypot(C[pt.z][0] - pt.x, C[pt.z][1] - pt.y) < rad[pt.z] * 0.7 || pt.age > 6 || !L.snk[pt.z] || !L.src[pt.s]) pt.dead = true;
      return [x0, y0, prog];
    }
    // flow ribbons: each falling asset's outflow split across the rising ones by how hard each pulls (dollars in
    // market-size mode, where losses nobody gained go out of the box and gains beyond the losses come in from it)
    function makePairs(L, per, side0) {
      var out = [], src = L.src, snk = L.snk, sT = L.srcT, kT = L.snkT, s, z;
      if (sT < 0.01 && kT < 0.01) return out;
      var m = Math.min(sT, kT);
      if (m > 0) for (s = 0; s < Q; s++) if (src[s] > 0) for (z = 0; z < Q; z++) if (snk[z] > 0) out.push({ s: s, z: z, w: m * src[s] / sT * snk[z] / kT });
      if (MKT) {
        if (sT > kT) for (s = 0; s < Q; s++) if (src[s] > 0) out.push({ s: s, z: -1, w: (sT - kT) * src[s] / sT });
        if (kT > sT) for (z = 0; z < Q; z++) if (snk[z] > 0) out.push({ s: -1, z: z, w: (kT - sT) * snk[z] / kT });
      }
      var tot = out.reduce(function (a, p) { return a + p.w; }, 0);
      out = out.filter(function (p) { return p.w >= tot * 0.04; }).sort(function (a, b) { return b.w - a.w; }).slice(0, 8);
      tot = out.reduce(function (a, p) { return a + p.w; }, 0);
      out.forEach(function (p) {
        var A0 = p.s >= 0 ? DR[p.s] : OD, A2 = p.z >= 0 ? DR[p.z] : OD;
        p.f = p.w / tot; p.key = p.s + '>' + p.z;
        p.P0 = [A0.x + A0.ux * 3, A0.y + A0.uy * 3]; p.P2 = [A2.x + A2.ux * 3, A2.y + A2.uy * 3];
        var mx = (p.P0[0] + p.P2[0]) / 2, my = (p.P0[1] + p.P2[1]) / 2, dx = p.P2[0] - p.P0[0], dy = p.P2[1] - p.P0[1], Ln = Math.hypot(dx, dy) || 1;
        var side = (p.s < p.z ? 1 : -1) * side0;
        p.P1 = [mx * 0.75 + cxm * 0.25 - dy / Ln * Ln * 0.12 * side, my * 0.75 + cym * 0.25 + dx / Ln * Ln * 0.12 * side];
        p.wd = (3 + 22 * p.f) * Math.max(0.75, sc);
        p.c0 = p.s >= 0 ? cols[p.s] : col('--muted'); p.c1 = p.z >= 0 ? cols[p.z] : col('--muted');
        p.amt = MKT && R.mtot ? money(p.w / per * R.mtot) : Math.round(p.f * 100) + '%';
      });
      return out;
    }
    var PAIRS = makePairs(L0, 12, 1), RPAIRS = red ? makePairs(L1, 24, -1) : [];
    RPAIRS.forEach(function (p) { p.wd = (2 + 10 * p.f) * Math.max(0.75, sc); });
    function bz(p, u) { var a = (1 - u) * (1 - u), b = 2 * (1 - u) * u, c = u * u; return [a * p.P0[0] + b * p.P1[0] + c * p.P2[0], a * p.P0[1] + b * p.P1[1] + c * p.P2[1]]; }
    function bzN(p, u) { var tx = 2 * (1 - u) * (p.P1[0] - p.P0[0]) + 2 * u * (p.P2[0] - p.P1[0]), ty = 2 * (1 - u) * (p.P1[1] - p.P0[1]) + 2 * u * (p.P2[1] - p.P1[1]), l = Math.hypot(tx, ty) || 1; return [tx / l, ty / l]; }
    var tc = trail.getContext('2d'), key = mode + (red ? 'r' : '');
    if (key !== lastKey) { tc.clearRect(0, 0, W, H); parts = []; reds = []; lastKey = key; }
    tc.globalCompositeOperation = 'destination-out'; tc.fillStyle = 'rgba(0,0,0,' + (reduce ? 1 : 0.085) + ')'; tc.fillRect(0, 0, W, H);
    tc.globalCompositeOperation = 'source-over'; tc.lineCap = 'round';
    function run(list, NP, L, draw) {
      while (list.length < NP) { var np = {}; spawn(np, L); if (!np.dead) { var adv = Math.random() * 2.5; while (adv > 0 && !np.dead) { step(np, 0.05, L); adv -= 0.05; } } list.push(np); }
      if (list.length > NP) list.length = NP;
      list.forEach(function (pt) { if (pt.dead) { spawn(pt, L); if (pt.dead) return; } draw(pt, step(pt, dt, L)); });
    }
    if (!reduce) {
      function ride(pool, prs, n, colorFn, alpha) {
        var fT = prs.reduce(function (a, p) { return a + p.f; }, 0);
        while (pool.length < n) pool.push({ dead: true, u: Math.random() });
        if (pool.length > n) pool.length = n;
        pool.forEach(function (pt) {
          var p = prs[pt.k];
          if (pt.dead || !p || p.key !== pt.key) {
            if (!prs.length) { pt.dead = true; return; }
            var u = Math.random() * fT, k = 0; while (k < prs.length - 1 && u > prs[k].f) { u -= prs[k].f; k++; }
            p = prs[k]; pt.k = k; pt.key = p.key; pt.u = pt.fresh == null ? Math.random() : 0; pt.fresh = 1;
            pt.j = (Math.random() - 0.5) * 0.9; pt.v = 0.3 + Math.random() * 0.2; pt.dead = false;
          }
          var u0 = pt.u; pt.u += dt * pt.v * (0.7 + 1.1 * Math.min(1, p.f * 2.5));
          if (pt.u >= 1) { pt.dead = true; return; }
          var a0 = bz(p, u0), a1 = bz(p, pt.u), nn = bzN(p, pt.u), off = pt.j * p.wd;
          tc.strokeStyle = colorFn(p, pt.u, alpha); tc.lineWidth = 1.8 * Math.max(0.8, sc);
          tc.beginPath(); tc.moveTo(a0[0] - nn[1] * off, a0[1] + nn[0] * off); tc.lineTo(a1[0] - nn[1] * off, a1[1] + nn[0] * off); tc.stroke();
        });
      }
      ride(parts, PAIRS, Math.round((W < 520 ? 240 : 480) * (red ? 0.7 : 1) * (DOTS ? 0.75 : 1)), function (p, f, al) {
        var ca = hex3(p.c0), cb = hex3(p.c1);
        return 'rgba(' + Math.round(ca[0] + (cb[0] - ca[0]) * f) + ',' + Math.round(ca[1] + (cb[1] - ca[1]) * f) + ',' + Math.round(ca[2] + (cb[2] - ca[2]) * f) + ',' + al + ')';
      }, red ? 0.5 : 0.85);
      if (red) ride(reds, RPAIRS, W < 520 ? 160 : 300, function (p, f, al) { return rgba(hot, al); }, 0.9);
      if (false) run(parts, 0, L0, function (pt, r0) {
        var a = hex3(cols[pt.s]), b = hex3(cols[pt.z]), f = Math.pow(r0[2], 1.5), fade = Math.min(1, pt.age * 4);
        tc.strokeStyle = 'rgba(' + Math.round(a[0] + (b[0] - a[0]) * f) + ',' + Math.round(a[1] + (b[1] - a[1]) * f) + ',' + Math.round(a[2] + (b[2] - a[2]) * f) + ',' + ((red ? 0.45 : DOTS ? 0.55 : 0.8) * fade) + ')';
        tc.lineWidth = (1.3 + 1.4 * Math.min(1, (L0.src[pt.s] + L0.snk[pt.z]) * 2.5)) * Math.max(0.7, sc);
        tc.beginPath(); tc.moveTo(r0[0], r0[1]); tc.lineTo(pt.x, pt.y); tc.stroke();
      });
    } else if (R.i !== lastI) {
      tc.clearRect(0, 0, W, H);
      [[L0, null, 0], [L1, hot, red ? 40 : 0]].forEach(function (cfg) {
        for (var g1 = 0; g1 < cfg[2]; g1++) {
          var p2 = {}; spawn(p2, cfg[0]); if (p2.dead) continue;
          tc.strokeStyle = rgba(cfg[1] || cols[p2.z], 0.45); tc.lineWidth = 1.4; tc.beginPath(); tc.moveTo(p2.x, p2.y);
          for (var st2 = 0; st2 < 200 && !p2.dead; st2++) { step(p2, 0.01, cfg[0]); tc.lineTo(p2.x, p2.y); }
          tc.stroke();
        }
      });
    }
    if (DOTS) {
      var cnt = new Array(Q).fill(0);
      swarm.forEach(function (d) { if (d.mig ? d.z >= 0 : true) cnt[d.mig ? d.z : d.q]++; });
      var def = cnt.map(function (c, q) { return R.on[q] && (MKT || R.S[q] > 0) ? Math.max(0, tgt[q] - c) : 0; }), defT = def.reduce(function (x, y) { return x + y; }, 0);
      if (MKT) {
        // dollars: a market that lost value sends its dots to the ones that gained; losses nobody gained leave the box
        // (that value is gone), and gains beyond everyone's losses come in from the edge (new value)
        var relM = cnt.map(function (c, q) { return Math.max(0, c - (R.on[q] ? tgt[q] : 0)); }), relT = relM.reduce(function (x, y) { return x + y; }, 0);
        var newNeed = Math.max(0, defT - relT), L3 = swarm.length;
        for (var q5 = 0; q5 < Q; q5++) {
          var k5 = relM[q5] > 0 ? Math.min(relM[q5], Math.ceil(relM[q5] * (reduce ? 1 : 0.035))) : 0;
          for (var m5 = 0; m5 < L3 && k5 > 0; m5++) {
            var d5 = swarm[(m5 * 7919 + frameNo * 31) % L3];
            if (d5.mig || d5.q !== q5) continue;
            k5--; d5.mig = true; d5.s = q5; d5.bow = (Math.random() - 0.5) * 1.4; d5.sp = (170 + Math.random() * 160) * sc; d5.age = 0;
            if (defT > 0) { var z5 = pick(def, defT); def[z5]--; defT--; d5.z = z5; d5.wp = ['s', 'z']; d5.d0 = null; }
            else { d5.z = -1; d5.tx = OD.x; d5.ty = OD.y; d5.wp = ['s', 'o']; d5.d0 = null; }
          }
        }
        var kN = newNeed > 0 ? Math.min(newNeed, Math.ceil(newNeed * (reduce ? 1 : 0.035))) : 0;
        for (var n5 = 0; n5 < kN && defT > 0; n5++) {
          var z6 = pick(def, defT); def[z6]--; defT--;
          var d6 = { mig: true, s: -1, z: z6, wp: ['z'], d0: null, x: OD.x + (Math.random() - 0.5) * 24, y: OD.y, bow: (Math.random() - 0.5) * 1.4, sp: (170 + Math.random() * 160) * sc, age: 0, r: 0.5, a: 0 };
          swarm.push(d6);
        }
      } else if (defT > 0) {
        var rel = cnt.map(function (c, q) { return R.S[q] > 0 && R.on[q] ? 0 : Math.max(0, c - (R.on[q] ? tgt[q] : 0)); }), L = swarm.length;
        for (var q2 = 0; q2 < Q && defT > 0; q2++) {
          var k2 = rel[q2] > 0 ? Math.min(rel[q2], Math.ceil(rel[q2] * (reduce ? 1 : 0.035))) : 0;
          for (var m2 = 0; m2 < L && k2 > 0 && defT > 0; m2++) {
            var dd2 = swarm[(m2 * 7919 + frameNo * 31) % L];
            if (dd2.mig || dd2.q !== q2) continue;
            var z2 = pick(def, defT); def[z2]--; defT--; k2--;
            dd2.mig = true; dd2.s = q2; dd2.z = z2; dd2.wp = ['s', 'z']; dd2.d0 = null;
            dd2.bow = (Math.random() - 0.5) * 1.4; dd2.sp = (170 + Math.random() * 160) * sc; dd2.age = 0;
          }
        }
      }
      var top = 66, mg = 8, dirs = [1, -1, 1, -1, 1];
      swarm.forEach(function (d) {
        if (d.mig) {
          if (reduce || d.age > 10) { if (d.z < 0) { d.gone = true; return; } d.q = d.z; d.mig = false; d.r = Math.sqrt(Math.random()); d.a = Math.random() * Math.PI * 2; return; }
          var leg = d.wp && d.wp.length ? d.wp[0] : null, dp = leg ? doorPt(d, leg) : null;
          var gx = dp ? dp.x : d.z >= 0 ? C[d.z][0] : d.tx, gy = dp ? dp.y : d.z >= 0 ? C[d.z][1] : d.ty;
          var dx = gx - d.x, dy = gy - d.y, dist = Math.hypot(dx, dy) || 1, ux = dx / dist, uy = dy / dist;
          if (leg && dist < 7) { d.wp.shift(); d.d0 = null; }
          if (!d.d0) d.d0 = dist;
          if (leg === 's') d.bowNow = 0; else d.bowNow = d.bow;
          var kk = Math.min(1, dist / d.d0), bend = d.bowNow * kk * kk, vx = (ux - uy * bend) * d.sp, vy = (uy + ux * bend) * d.sp;
          for (var q4 = 0; q4 < Q; q4++) {
            if (q4 === d.z || q4 === d.s || !R.on[q4] || (d.z < 0 && dist < 40)) continue;
            var ox = d.x - C[q4][0], oy = d.y - C[q4][1], od = Math.hypot(ox, oy) || 1, edge = rcl[q4] + 12 * sc;
            if (od < edge + 26 * sc) { var push = Math.min(1, (edge + 26 * sc - od) / (26 * sc)) * d.sp * 1.3; vx += ox / od * push; vy += oy / od * push; }
          }
          var x0 = d.x, y0 = d.y; d.x += vx * dt; d.y += vy * dt; d.age += dt;
          var a1 = hex3(d.s >= 0 ? cols[d.s] : col('--muted')), b1 = hex3(d.z >= 0 ? cols[d.z] : col('--muted')), f1 = leg === 's' ? 0 : leg ? Math.pow(1 - Math.min(1, dist / d.d0), 1.4) : 1;
          d.c = 'rgb(' + Math.round(a1[0] + (b1[0] - a1[0]) * f1) + ',' + Math.round(a1[1] + (b1[1] - a1[1]) * f1) + ',' + Math.round(a1[2] + (b1[2] - a1[2]) * f1) + ')';
          tc.strokeStyle = d.c.replace('rgb', 'rgba').replace(')', ',0.7)'); tc.lineWidth = 1.5 * Math.max(0.8, sc);
          tc.beginPath(); tc.moveTo(x0, y0); tc.lineTo(d.x, d.y); tc.stroke();
          if (d.z < 0) { if (!leg && Math.hypot(gx - d.x, gy - d.y) < 8) d.gone = true; }
          else if (!leg && Math.hypot(C[d.z][0] - d.x, C[d.z][1] - d.y) < rcl[d.z] * 0.85) { d.q = d.z; d.mig = false; d.r = Math.sqrt(Math.random()) * 0.95 + 0.05; d.a = Math.atan2(d.y - C[d.q][1], d.x - C[d.q][0]); }
        } else {
          d.a += dt * (0.18 + 0.4 * (1 - d.r)) * dirs[d.q];
          var tx = C[d.q][0] + Math.cos(d.a) * d.r * rcl[d.q], ty = C[d.q][1] + Math.sin(d.a) * d.r * rcl[d.q], f2 = Math.min(1, dt * 3);
          d.x += (tx - d.x) * f2 + (Math.random() - 0.5) * 0.9; d.y += (ty - d.y) * f2 + (Math.random() - 0.5) * 0.9;
        }
        d.x = Math.max(mg, Math.min(W - mg, d.x)); d.y = Math.max(top, Math.min(H - mg, d.y));
      });
      if (MKT) swarm = swarm.filter(function (d) { return !d.gone; });
    }
    lastI = R.i;
    cx.drawImage(trail, 0, 0, W, H);
    // a soft halo on the assets pulling money in
    AS.forEach(function (a, q) {
      if (R.S[q] <= 0.02 || !R.on[q]) return;
      var r = rad[q], ro = r * (1.25 + Math.min(0.6, R.S[q] * 2));
      var g2 = cx.createRadialGradient(C[q][0], C[q][1], DOTS ? r * 0.3 : r, C[q][0], C[q][1], ro);
      g2.addColorStop(0, rgba(cols[q], DOTS ? 0.14 : 0.28)); g2.addColorStop(1, rgba(cols[q], 0));
      cx.beginPath(); cx.arc(C[q][0], C[q][1], ro, 0, Math.PI * 2); cx.fillStyle = g2; cx.fill();
    });
    if (DOTS) {
      cx.strokeStyle = col('--hairline'); cx.lineWidth = 1; cx.beginPath();
      if (cx.roundRect) cx.roundRect(4.5, 60.5, W - 9, H - 65, 10); else cx.rect(4.5, 60.5, W - 9, H - 65);
      cx.stroke();
      if (BOTH) AS.forEach(function (a, q) {      // the bubble behind each cloud
        if (!R.on[q]) return;
        var rb = rcl[q] * 1.12, g3 = cx.createRadialGradient(C[q][0] - rb * 0.3, C[q][1] - rb * 0.3, rb * 0.1, C[q][0], C[q][1], rb);
        g3.addColorStop(0, rgba(cols[q], 0.30)); g3.addColorStop(1, rgba(cols[q], 0.14));
        cx.beginPath(); cx.arc(C[q][0], C[q][1], rb, 0, Math.PI * 2); cx.fillStyle = g3; cx.fill();
        cx.strokeStyle = rgba(cols[q], 0.75); cx.lineWidth = 1.5; cx.stroke();
      });
      var dr = Math.max(1.5, 2.2 * Math.min(1, sc + 0.2));
      for (var q3 = 0; q3 < Q; q3++) {
        cx.fillStyle = cols[q3]; cx.beginPath();
        swarm.forEach(function (d) { if (!d.mig && d.q === q3) { cx.moveTo(d.x + dr, d.y); cx.arc(d.x, d.y, dr, 0, Math.PI * 2); } });
        cx.fill();
      }
      swarm.forEach(function (d) { if (d.mig && d.c) { cx.fillStyle = d.c; cx.beginPath(); cx.arc(d.x, d.y, dr * 1.25, 0, Math.PI * 2); cx.fill(); } });
      AS.forEach(function (a, q) {
        if (!R.on[q]) {
          cx.beginPath(); cx.arc(C[q][0], C[q][1], rcl[q], 0, Math.PI * 2); cx.setLineDash([4, 4]); cx.strokeStyle = col('--hairline'); cx.lineWidth = 1.5; cx.stroke(); cx.setLineDash([]);
          cx.fillStyle = col('--muted'); cx.textAlign = 'center'; cx.font = '500 11px "Space Grotesk", system-ui, sans-serif'; cx.fillText(a.n + ' (from May 2019)', C[q][0], C[q][1] + rcl[q] + 14); return;
        }
        var bits = [];
        if (a.k === 'c') bits.push(sizeBy === 'mkt' && R.mv[q] != null ? money(R.mv[q]) + ' money funds' : mode === 'mom' && sizeBy === 'share' ? '0%' : 'sidelines');
        else {
          if (sizeBy === 'mkt' && R.mv[q] != null) bits.push(money(R.mv[q]));
          if (sizeBy === 'rng' && R.sv[q] != null) bits.push(Math.round(R.sv[q] * 100) + '% of 52 wk');
          if (sizeBy === 'rsi' && R.sv[q] != null) bits.push('RSI ' + Math.round(R.sv[q] * 100));
          if (MKT) { if (R.dv[q] != null) bits.push((R.dv[q] >= 0 ? '+' : '\u2212') + money(Math.abs(R.dv[q])) + ' 1 mo'); }
          else if (mode === 'mom') bits.push(fmt(R.r1[q]) + ' 1 mo'); else if (sizeBy !== 'rsi') bits.push('RSI ' + Math.round(R.rs[q]));
          if (red) bits.push(fmt(R.r0[q]) + ' 1 wk');
        }
        var share = Math.round(tgt[q] / Math.max(1, tgt.reduce(function (x, y) { return x + y; }, 0)) * 100), t1 = a.n + '  ' + share + '%', t2 = (PH ? bits.slice(0, 1) : bits).join(' \u00b7 ');
        cx.font = '600 13px "Space Grotesk", system-ui, sans-serif'; var w1 = cx.measureText(t1).width;
        cx.font = '500 11px ui-monospace, "SF Mono", Menlo, monospace'; var w2 = cx.measureText(t2).width;
        var bw = Math.max(w1, w2) + 16, bh = 36, bx = Math.max(6, Math.min(W - bw - 6, C[q][0] - bw / 2)), by = Math.max(64, Math.min(H - bh - 6, C[q][1] - bh / 2));
        cx.beginPath(); if (cx.roundRect) cx.roundRect(bx, by, bw, bh, 7); else cx.rect(bx, by, bw, bh);
        cx.fillStyle = rgba(col('--surface'), 0.82); cx.fill(); cx.strokeStyle = rgba(cols[q], 0.9); cx.lineWidth = 1.5; cx.stroke();
        cx.textAlign = 'center'; cx.fillStyle = col('--ink'); cx.font = '600 13px "Space Grotesk", system-ui, sans-serif';
        cx.fillText(t1, bx + bw / 2, by + 15);
        cx.font = '500 11px ui-monospace, "SF Mono", Menlo, monospace'; cx.fillStyle = col('--ink-2');
        cx.fillText(t2, bx + bw / 2, by + 29);
      });
    }
    // bubbles
    if (!DOTS) AS.forEach(function (a, q) {
      var c = cols[q], r = rad[q];
      if (!R.on[q]) {
        cx.beginPath(); cx.arc(C[q][0], C[q][1], r, 0, Math.PI * 2); cx.setLineDash([4, 4]); cx.strokeStyle = col('--hairline'); cx.lineWidth = 1.5; cx.stroke(); cx.setLineDash([]);
        cx.fillStyle = col('--muted'); cx.textAlign = 'center'; cx.font = '500 11px "Space Grotesk", system-ui, sans-serif';
        cx.fillText(a.n + ' (from May 2019)', C[q][0], C[q][1] + r + 14); return;
      }
      var g = cx.createRadialGradient(C[q][0] - r * 0.3, C[q][1] - r * 0.3, r * 0.1, C[q][0], C[q][1], r);
      g.addColorStop(0, rgba(c, 0.95)); g.addColorStop(1, rgba(c, 0.72));
      cx.beginPath(); cx.arc(C[q][0], C[q][1], r, 0, Math.PI * 2); cx.fillStyle = g; cx.fill();
      cx.lineWidth = 2; cx.strokeStyle = col('--surface'); cx.stroke();
      if (red && Math.abs(R.S1[q]) > 0.06) {   // a red ring on the week's biggest movers
        cx.beginPath(); cx.arc(C[q][0], C[q][1], r + 4, 0, Math.PI * 2); cx.strokeStyle = rgba(hot, Math.min(0.9, Math.abs(R.S1[q]) * 4)); cx.lineWidth = 2.5;
        if (R.S1[q] < 0) cx.setLineDash([5, 4]); cx.stroke(); cx.setLineDash([]);
      }
      var lines = [];
      if (dots && sizeBy === 'mkt') lines.push(R.mv[q] != null ? money(R.mv[q]) : '');
      else if (dots && a.k !== 'c') lines.push(sizeBy === 'rng' ? (R.sv[q] == null ? '' : Math.round(R.sv[q] * 100) + '% of 52 wk') : 'RSI ' + Math.round(R.sv[q] * 100));
      if (dots && r < 38) {     // too small to write in: label it underneath
        cx.textAlign = 'center'; cx.fillStyle = col('--ink'); cx.font = '600 13px "Space Grotesk", system-ui, sans-serif';
        cx.fillText(a.n, C[q][0], C[q][1] + r + 16);
        cx.font = '500 11px ui-monospace, "SF Mono", Menlo, monospace'; cx.fillStyle = col('--ink-2');
        cx.fillText(a.k === 'c' ? (mode === 'mom' ? '0%' : 'sidelines') : lines[0] + (mode === 'mom' ? ' · ' + fmt(R.r1[q]) + ' 1 mo' : ''), C[q][0], C[q][1] + r + 31);
        return;
      }
      if (dots && a.k !== 'c' && MKT) { if (R.dv[q] != null) lines.push((R.dv[q] >= 0 ? '+' : '\u2212') + money(Math.abs(R.dv[q])) + ' 1 mo'); }
      else if (dots && a.k !== 'c' && mode === 'mom') lines.push(fmt(R.r1[q]) + ' 1 mo');
      else if (dots) { }
      else if (a.k === 'c') lines.push(mode === 'mom' ? '0%' : 'sidelines');
      else if (mode === 'mom') { lines.push(fmt(R.r1[q]) + ' 1 mo'); if (r > 44) lines.push(fmt(R.r3[q]) + ' 3 mo'); }
      else lines.push('RSI ' + Math.round(R.rs[q]));
      if (dots && a.k === 'c') lines.push(MKT && R.dv[q] != null ? (R.dv[q] >= 0 ? '+' : '\u2212') + money(Math.abs(R.dv[q])) + ' 1 mo' : mode === 'mom' ? '0%' : 'sidelines');
      if (red && a.k !== 'c' && (r > 40 || lines.length < 2)) lines.push(fmt(R.r0[q]) + ' 1 wk');
      if (PH) lines = lines.slice(0, 1);
      var y0 = C[q][1] - 4 - (lines.length - 1) * 7;
      cx.fillStyle = '#ffffff'; cx.textAlign = 'center';
      cx.font = '600 ' + Math.max(13, Math.min(20, r * 0.32)) + 'px "Space Grotesk", system-ui, sans-serif';
      cx.fillText(a.n, C[q][0], y0);
      cx.font = '500 ' + Math.max(10, Math.min(13, r * 0.2)) + 'px ui-monospace, "SF Mono", Menlo, monospace';
      lines.forEach(function (l, k) { cx.fillText(l, C[q][0], y0 + 17 + k * 15); });
    });
    // the ribbons: one per flow, its width the size of the flow, coloured from giver to taker, with an arrowhead
    PAIRS.forEach(function (p) {
      var g = cx.createLinearGradient(p.P0[0], p.P0[1], p.P2[0], p.P2[1]);
      g.addColorStop(0, rgba(p.c0, 0.22)); g.addColorStop(1, rgba(p.c1, 0.3));
      cx.strokeStyle = g; cx.lineWidth = p.wd; cx.lineCap = 'butt';
      var e = bz(p, 0.93);
      cx.beginPath(); cx.moveTo(p.P0[0], p.P0[1]); cx.quadraticCurveTo(p.P1[0], p.P1[1], e[0], e[1]); cx.stroke();
      var n = bzN(p, 0.93), hw = p.wd / 2 + 5, tip = p.P2;
      cx.fillStyle = rgba(p.c1, 0.75); cx.beginPath(); cx.moveTo(tip[0], tip[1]);
      cx.lineTo(e[0] - n[1] * hw, e[1] + n[0] * hw); cx.lineTo(e[0] + n[1] * hw, e[1] - n[0] * hw); cx.closePath(); cx.fill();
    });
    RPAIRS.forEach(function (p) {
      cx.strokeStyle = rgba(hot, 0.35); cx.lineWidth = p.wd; cx.lineCap = 'butt';
      var e = bz(p, 0.93);
      cx.beginPath(); cx.moveTo(p.P0[0], p.P0[1]); cx.quadraticCurveTo(p.P1[0], p.P1[1], e[0], e[1]); cx.stroke();
      var n = bzN(p, 0.93), hw = p.wd / 2 + 4;
      cx.fillStyle = rgba(hot, 0.8); cx.beginPath(); cx.moveTo(p.P2[0], p.P2[1]);
      cx.lineTo(e[0] - n[1] * hw, e[1] + n[0] * hw); cx.lineTo(e[0] + n[1] * hw, e[1] - n[0] * hw); cx.closePath(); cx.fill();
    });
    // the doors: OUT (arrow pointing away) where money leaves, IN where it arrives, grey when shut
    AS.forEach(function (a, q) {
      if (!R.on[q]) return;
      var D = DR[q], s = R.S[q], out = s < -0.004, inn = s > 0.004, c = out || inn ? cols[q] : col('--muted');
      var px = -D.uy, py = D.ux, hl = 11;
      cx.lineCap = 'round'; cx.strokeStyle = rgba(c, out || inn ? 1 : 0.55); cx.lineWidth = 4;
      cx.beginPath(); cx.moveTo(D.x - px * hl, D.y - py * hl); cx.lineTo(D.x + px * hl, D.y + py * hl); cx.stroke();
      if (!out && !inn) return;
      var tipD = out ? 17 : 4, baseD = out ? 7 : 14, tx = D.x + D.ux * tipD, ty = D.y + D.uy * tipD, bx = D.x + D.ux * baseD, by = D.y + D.uy * baseD;
      cx.fillStyle = c; cx.beginPath(); cx.moveTo(tx, ty); cx.lineTo(bx + px * 6, by + py * 6); cx.lineTo(bx - px * 6, by - py * 6); cx.closePath(); cx.fill();
      if (PH) return;
      var amt = MKT && R.dv[q] != null ? ' ' + money(Math.abs(R.dv[q])) : '';
      cx.font = '700 10px "Space Grotesk", system-ui, sans-serif'; cx.textAlign = 'center';
      var lx = D.x + D.ux * 29, ly = D.y + D.uy * 29 + 3, lt = (out ? 'OUT' : 'IN') + amt, lw = cx.measureText(lt).width + 8;
      cx.fillStyle = rgba(col('--surface'), 0.85); cx.fillRect(lx - lw / 2, ly - 10, lw, 13);
      cx.fillStyle = c; cx.fillText(lt, lx, ly);
    });
    // the flows, listed under the box (always; on phones this is the only place they are named)
    var fl = PAIRS.map(function (p) {
      var nm = function (k, end) { return k >= 0 ? AS[k].n : end ? 'gone' : 'new value'; };
      return '<span><i style="--a:' + p.c0 + ';--b:' + p.c1 + '"></i>' + nm(p.s, false) + ' \u2192 ' + nm(p.z, true) + ' ' + p.amt + '</span>';
    }).join('');
    var flTxt = '<b>Flows:</b>' + (fl || '<span>none this week (nothing falling into anything rising)</span>');
    if (red) flTxt += '<span style="flex-basis:100%;height:0"></span><b style="color:' + hot + '">Last week:</b>' + (RPAIRS.map(function (p) {
      var nm = function (k, end) { return k >= 0 ? AS[k].n : end ? 'gone' : 'new value'; };
      return '<span style="color:' + hot + '">' + nm(p.s, false) + ' \u2192 ' + nm(p.z, true) + ' ' + p.amt + '</span>';
    }).join('') || '<span>no moves</span>');
    if (flTxt !== lastFl) { $('fb-flist').innerHTML = flTxt; lastFl = flTxt; }
    var placed = [];
    PAIRS.forEach(function (p, i) {
      if (PH || i > 5 || p.f < 0.07) return;
      var m = bz(p, 0.5), t = (p.s >= 0 ? AS[p.s].n : 'new value') + ' \u2192 ' + (p.z >= 0 ? AS[p.z].n : 'gone') + '  ' + p.amt;
      cx.font = '600 10.5px "Space Grotesk", system-ui, sans-serif'; var tw = cx.measureText(t).width + 10, ty = m[1];
      placed.forEach(function (r) { if (Math.abs(r[0] - m[0]) < (r[2] + tw) / 2 && Math.abs(r[1] - ty) < 15) ty = r[1] + 16; });
      placed.push([m[0], ty, tw]);
      cx.fillStyle = rgba(col('--surface'), 0.88); cx.strokeStyle = rgba(p.c1, 0.8); cx.lineWidth = 1;
      cx.beginPath(); if (cx.roundRect) cx.roundRect(m[0] - tw / 2, ty - 9, tw, 15, 4); else cx.rect(m[0] - tw / 2, ty - 9, tw, 15); cx.fill(); cx.stroke();
      cx.fillStyle = col('--ink'); cx.textAlign = 'center'; cx.fillText(t, m[0], ty + 2.5);
    });
    if (MKT && R.mtot) {
      var dT2 = R.dv.reduce(function (x, y) { return x + (y || 0); }, 0), gl = R.dv.reduce(function (x, y) { return x + Math.max(0, y || 0); }, 0), ls = R.dv.reduce(function (x, y) { return x + Math.max(0, -(y || 0)); }, 0);
      var gone = ls - gl > 0, odAmt = Math.abs(dT2), oc = col('--ink-2');
      cx.strokeStyle = rgba(oc, odAmt > 1 ? 0.9 : 0.4); cx.lineWidth = 4; cx.lineCap = 'round';
      cx.beginPath(); cx.moveTo(OD.x - 22, OD.y); cx.lineTo(OD.x + 22, OD.y); cx.stroke();
      cx.font = '700 10px "Space Grotesk", system-ui, sans-serif'; cx.textAlign = 'center'; cx.fillStyle = oc;
      if (!PH) cx.fillText((gone ? 'OUT: value gone ' : 'IN: new value ') + money(odAmt), OD.x, OD.y - 8);
    }
    // header text
    var d = A.d[R.i];
    cx.textAlign = 'left'; cx.fillStyle = col('--ink'); cx.font = '600 ' + (W < 480 ? 20 : 26) + 'px "Space Grotesk", system-ui, sans-serif';
    cx.fillText(MON[+d.slice(5, 7) - 1] + ' ' + (+d.slice(8, 10)) + ', ' + d.slice(0, 4), 16, 34);
    cx.font = '500 12px "Space Grotesk", system-ui, sans-serif'; cx.fillStyle = col('--ink-2');
    var hh = HELD[A.h[R.i]]; cx.fillText('The plan held: ', 16, 54);
    var w0 = cx.measureText('The plan held: ').width; cx.fillStyle = col(hh[1]); cx.beginPath(); cx.arc(16 + w0 + 6, 50, 5, 0, Math.PI * 2); cx.fill();
    cx.fillStyle = col('--ink'); cx.fillText(hh[0], 16 + w0 + 15, 54);
    cx.textAlign = 'right'; cx.fillStyle = col('--ink-2');
    var dTh = MKT && R.mtot ? R.dv.reduce(function (x, y) { return x + (y || 0); }, 0) : 0;
    cx.fillText(MKT && R.mtot ? (PH ? money(R.mtot) + ' \u00b7 ' + (dTh >= 0 ? '+' : '\u2212') + money(Math.abs(dTh)) + ' 1 mo' : 'All five: ' + money(R.mtot)) : (mode === 'mom' ? 'Money leaning to ' : 'Strongest RSI: ') + AS[lead].n + (mode === 'mom' ? ' (' + Math.round(R.share[lead] * 100) + '%)' : ''), W - 16, 34);
    var note = '';
    if (mode !== 'mom') {
      var up = AS.filter(function (a, q) { return a.k !== 'c' && R.on[q] && R.rs[q] > 50; }).length, tot = AS.filter(function (a, q) { return a.k !== 'c' && R.on[q]; }).length;
      note = up === 0 ? 'All below 50: money to the sidelines' : up === tot ? 'All above 50: money off the sidelines' : '';
    } else if ([0, 1, 2].every(function (q) { return R.r1[q] < 0; })) note = 'Stocks, bonds and gold all down this month';
    if (MKT && R.mtot) {
      var dT = R.dv.reduce(function (x, y) { return x + (y || 0); }, 0);
      note = (dT >= 0 ? '+' : '\u2212') + money(Math.abs(dT)) + ' in a month';
    }
    if (PH) note = '';
    if (note) { cx.fillStyle = col('--ink'); cx.font = '600 12px "Space Grotesk", system-ui, sans-serif'; cx.fillText(note, W - 16, 54); }
    if (red && !PH) { cx.fillStyle = hot; cx.font = '600 12px "Space Grotesk", system-ui, sans-serif'; cx.fillText('Red: last week only', W - 16, note ? 72 : 54); }
    if (seen) requestAnimationFrame(frame); else loopOn = false;
  }
  function money(b) { return b >= 1000 ? '$' + (b / 1000).toFixed(b >= 10000 ? 0 : 1) + 'T' : '$' + Math.round(b) + 'B'; }
  function fmt(v) { return (v > 0 ? '+' : v < 0 ? '\u2212' : '') + Math.abs(v * 100).toFixed(1) + '%'; }
  function setPlay(p) { playing = p; $('fb-play').textContent = p ? 'Pause' : 'Play'; if (p && t >= N - 1) t = Math.max(13, N - 260); }
  function save(k, v) { try { localStorage.setItem(k, v); } catch (x) {} }
  $('fb-play').onclick = function () { setPlay(!playing); };
  $('fb-spd').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; speed = +b.dataset.v; save('nibii-flow-speed2', speed); marks(); };
  $('fb-mode').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; mode = b.dataset.v; save('nibii-flow-mode', mode); marks(); };
  $('fb-look').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; look = b.dataset.v; save('nibii-flow-look', look); swarm = []; swarmKey = ''; marks(); };
  $('fb-size').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; sizeBy = b.dataset.v; save('nibii-flow-size', sizeBy); marks(); };
  $('fb-red').onclick = function () { red = !red; save('nibii-flow-red', red ? '1' : '0'); marks(); };
  $('fb-jump').onclick = function (e) { var b = e.target.closest('button'); if (!b) return; var d = b.dataset.d; if (d === 'end') t = N - 1; else { var i = 13; while (i < N - 1 && A.d[i] < d) i++; t = i; } $('fb-pos').value = Math.floor(t); parts = []; reds = []; };
  $('fb-pos').max = N - 1; $('fb-pos').value = Math.floor(t);
  $('fb-pos').oninput = function () { t = +this.value; parts = []; reds = []; };
  function marks() {
    document.querySelectorAll('#fb-spd button').forEach(function (b) { b.setAttribute('aria-pressed', String(+b.dataset.v === speed)); });
    document.querySelectorAll('#fb-mode button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.v === mode)); });
    $('fb-red').setAttribute('aria-pressed', String(red));
    document.querySelectorAll('#fb-look button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.v === look)); });
    document.querySelectorAll('#fb-size button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.v === sizeBy)); });
  }
  $('fb-t0').textContent = A.d[0].slice(0, 4); $('fb-t1').textContent = A.d[N - 1].slice(0, 4);
  CS = getComputedStyle(document.documentElement); layout(); marks();
  var rt; window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(function () { CS = getComputedStyle(document.documentElement); layout(); }, 150); });
  if (window.matchMedia) window.matchMedia('(prefers-color-scheme: dark)').addEventListener('change', function () { CS = getComputedStyle(document.documentElement); layout(); });
  new MutationObserver(function () { CS = getComputedStyle(document.documentElement); layout(); }).observe(document.documentElement, { attributes: true, attributeFilter: ['data-mtl-theme', 'data-theme'] });
  if (window.IntersectionObserver) new IntersectionObserver(function (es) { seen = es[0].isIntersecting; if (seen) kick(); }).observe(cv);
  kick();
})();"""


def last3_closes(path=None):
    """{'d': the last 3 session dates, 'c': {ticker: [close, close, close]}} from docs/ohlc.json (written by the scan
    just before the render), for the "Your holdings now" card's last-close and day-before changes; None if missing."""
    path = path or os.path.join(ROOT, 'docs', 'ohlc.json')
    try:
        with open(path) as f:
            j = json.load(f)
        ok = lambda b: isinstance(b, list) and len(b) > 3 and isinstance(b[3], (int, float)) and b[3] > 0   # noqa: E731
        n = len(j['dates'])
        # a day only a few tickers have (a run while the market is open, a day a source skips) is not a session to compare with
        days = [i for i in range(max(0, n - 10), n) if 2 * sum(1 for bs in j['t'].values() if i < len(bs) and ok(bs[i])) >= len(j['t'])][-3:]
        ds = [j['dates'][i] for i in days]
        out = {}
        for t, bars in j['t'].items():
            cs = [(bars[i][3] if i < len(bars) and ok(bars[i]) else None) for i in days]
            if len(cs) == 3 and all(isinstance(c, (int, float)) and c > 0 for c in cs):
                out[t] = cs
        return {'d': ds, 'c': out} if len(ds) == 3 and out else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def render(scan, growth=None):
    scan = with_track_record(scan)
    if 'last3' not in scan:
        scan = dict(scan, last3=last3_closes())
    if 'mktCal' not in scan and scan.get('asOf'):
        sys.path.insert(0, ROOT)
        from mtl.early_close import page_calendar   # holidays and 1 pm closes, for the holdings card's clock
        scan = dict(scan, mktCal=page_calendar(scan['asOf']))
    # Escape "</" so a company name can never close the <script> block early.
    page = PAGE.replace('__GROWTH__', growth_html() if growth is None else growth).replace('__OVLIB__', overlay_lib(), 1)
    page = page.replace('__PLANCHART__', plan_chart_html(scan), 1)
    page = page.replace('__WALLST__', wallst_html(), 1)
    page = page.replace('__FITNESS__', fitness_html(), 1)
    page = page.replace('__WORLD__', world_html(), 1)
    page = page.replace('__FLOWBOX__', flowbox_html(), 1)
    page = page.replace('__RESEARCH__', heatline_html(scan) + countries_html() + situations_html() + widenet_html(scan) + ignition_html() + lab_html() + research_html(), 1)
    page = page.replace('__ISSUES__', issues_html(scan), 1)
    page = page.replace('__WATCHRULE__', watchrule_html(), 1)
    page = page.replace('__CROSSWATCH__', crosswatch_html(), 1)   # the weekly-cross watch and its paper record (mtl/crossline.py); '' without its file
    page = page.replace('__SECRSI__', '', 1)   # the Sector & theme RSI card is retired: the clock's trend tile shows the sectors
    page = page.replace('__RECENT__', recent_events_html(scan.get('asOf')), 1)
    page = page.replace('__NEWSFWD__', news_forward_html(), 1)
    page = page.replace('__DOMCSS__', DOM_CSS + '\n' + CWH_CSS + '\n' + NFW_CSS + '\n' + SRSI_CSS + '\n' + CLOCK_CSS, 1).replace('__DOMINOES__', dominoes_html(scan.get('asOf')), 1)   # also on docs/stress.html
    page = page.replace('__CROWDING__', crowding_html(scan).replace(   # also on docs/stress.html, where it has its charts
        '(published the Friday after)</span>', '(published the Friday after) · <a href="stress.html#crowding">charts →</a></span>', 1), 1)
    page = page.replace('__CLOCK__', clock_html(scan), 1)
    page = page.replace('__EVENTS__', events_html(), 1)
    page = page.replace('__STORY__', story_html(scan), 1)
    page = page.replace('__MKTCAL__', market_calendar_html(), 1)
    page = page.replace('__CHANNELS__', channels_html(scan), 1)
    page = page.replace('__DROPODDS__', dropodds_html(scan), 1)
    sys.path.insert(0, ROOT)
    from mtl.events import ADD_URL   # the events page's "Add news" form
    page = page.replace('__ADD_URL__', ADD_URL, 1)
    return page.replace('__DATA__', json.dumps(scan, separators=(',', ':')).replace('</', '<\\/'))


CHANNELS_CSS = '''
.mch { padding: 16px 20px; }
.mch-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
.mch-head { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin: 0 0 6px; }
.mch-head b { font-size: 1.02rem; }
.mch-head span { font-size: .78rem; color: var(--muted); text-align: right; }
.mch-up { color: var(--pos); } .mch-down { color: var(--neg); } .mch-sideways { color: var(--gold); }
.mch-tile { min-width: 0; }
.mch-tile svg { display: block; width: 100%; height: auto; background: var(--surface-2); border-radius: 10px; }
.mch-note { margin: 14px 0 0; font-size: .8rem; color: var(--muted); line-height: 1.5; }
@media (max-width: 640px) { .mch-grid { grid-template-columns: minmax(0, 1fr); } .mch { padding: 14px; } }
'''


def _channel_svg(r, n):
    """One market's channel: the band over its last n closes, the price line, its last close and the direction arrow."""
    W, H, PAD, ROOM = 600, 230, 18, 74   # ROOM: the space on the right for the arrow
    ys, lead = r['closes'], len(r['closes']) - n
    vals = ys + [*r['top'], *r['bottom']]
    lo, hi = min(vals), max(vals)
    step = (W - PAD - ROOM) / (len(ys) - 1)
    x = lambda i: PAD + i * step   # noqa: E731
    y = lambda v: H - PAD - (v - lo) / ((hi - lo) or 1) * (H - 2 * PAD)   # noqa: E731
    x0, x1 = x(lead), x(len(ys) - 1)
    (t0, t1), (b0, b1), (m0, m1) = r['top'], r['bottom'], r['mid']
    slope = (y(m1) - y(m0)) / (x1 - x0)
    ax, ay, dx = x1 + 16, y(m1) + slope * 16, 34
    ay = max(PAD + 8, min(H - PAD - 8, ay))
    by = max(PAD, min(H - PAD, ay + slope * dx))
    ln = ((dx * dx) + (by - ay) ** 2) ** .5
    ux, uy = dx / ln, (by - ay) / ln
    tip = f'{ax + dx + ux * 14:.1f},{by + uy * 14:.1f} {ax + dx - uy * 9:.1f},{by + ux * 9:.1f} {ax + dx + uy * 9:.1f},{by - ux * 9:.1f}'
    pts = ' '.join(f'{x(i):.1f},{y(v):.1f}' for i, v in enumerate(ys))
    return (f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="{_e(r["name"])}: 30-day channel {r["dir"]}" class="mch-{r["dir"]}">'
            f'<polygon points="{x0:.1f},{y(t0):.1f} {x1:.1f},{y(t1):.1f} {x1:.1f},{y(b1):.1f} {x0:.1f},{y(b0):.1f}" fill="currentColor" opacity=".14"/>'
            f'<path d="M{x0:.1f} {y(t0):.1f}L{x1:.1f} {y(t1):.1f}M{x0:.1f} {y(b0):.1f}L{x1:.1f} {y(b1):.1f}" stroke="currentColor" stroke-width="2.5" fill="none"/>'
            f'<polyline points="{pts}" fill="none" stroke="var(--ink)" stroke-width="2.5" stroke-linejoin="round"/>'
            f'<circle cx="{x1:.1f}" cy="{y(ys[-1]):.1f}" r="6.5" fill="var(--ink)"/>'
            f'<line x1="{ax:.1f}" y1="{ay:.1f}" x2="{ax + dx:.1f}" y2="{by:.1f}" stroke="currentColor" stroke-width="6" stroke-linecap="round"/>'
            f'<polygon points="{tip}" fill="currentColor"/></svg>')


def channels_html(scan=None, path=None, history=None):
    """The Market tab's "Which way is each one heading?" (mtl/channels.py; information only), from the daily closes the scan
    saves in docs/ohlc.json and the dollar index's. '' without them: the page builds without the section."""
    try:
        sys.path.insert(0, ROOT)
        from mtl import channels as ch
        with open(path or os.path.join(ROOT, 'docs', 'ohlc.json')) as f:
            ohlc = json.load(f)
        hist = None
        if len((scan or {}).get('dollarIndex') or []) < ch.N:
            try:
                with open(history or os.path.join(ROOT, 'docs', 'growth_history.json')) as f:
                    hist = json.load(f)
            except (OSError, ValueError):
                pass   # no dollar tile; the other three still draw
        rows = ch.build(ohlc, ch.dollar_closes(scan, hist))
        if not rows:
            return ''
        last = max(r['date'] for r in rows)

        def day(d):
            return datetime.strptime(d, '%Y-%m-%d').strftime('%b %-d')
        tiles = ''.join(
            f'<div class="mch-tile"><p class="mch-head"><b class="mch-{r["dir"]}">{"Dollar" if r["t"] == "DXY" else _e(r["t"])}: {r["dir"].upper()}</b>'
            f'<span>{ch.place_words(r["place"])}{"" if r["date"] == last else " · " + day(r["date"])}</span></p>{_channel_svg(r, ch.N)}</div>'
            for r in rows)
        return (f'<style>{CHANNELS_CSS}</style><section id="channels"><p class="section-label">Which way is each one heading? <span class="hint">'
                f'the last {ch.N} trading days · close of {day(last)} · information only</span></p>\n'
                f'  <div class="card mch"><div class="mch-grid">{tiles}</div>'
                '<p class="mch-note">The arrow shows the channel’s direction and the dot is the last close. GLD = gold, TLT = long bonds, dollar = the DXY index. Up or down = the channel moved more than half '
                'its own width; otherwise sideways. This shows where price has been, not where it goes next: in tests since 2000 (the dollar since 2006), '
                'the direction did not predict the next month, and channels broke about as often as they do in random prices.</p></div></section>\n')
    except Exception as e:   # noqa: BLE001 - information only: a bad file must not stop the page
        print(f'  market channels skipped: {e}', file=sys.stderr)
        return ''


MKTCAL_CSS = """
.mcal { padding: 10px 20px 14px; }
.mcal-r { display: grid; grid-template-columns: 112px 74px minmax(0, 1fr) auto; gap: 2px 12px; padding: 9px 0; border-bottom: 1px solid var(--hairline); align-items: baseline; }
.mcal-d { font-weight: 600; font-size: .84rem; } .mcal-d small { display: block; color: var(--muted); font-weight: 400; font-size: .7rem; }
.mcal-t { color: var(--muted); font-size: .8rem; white-space: nowrap; }
.mcal-e { font-size: .9rem; min-width: 0; } .mcal-e small { display: block; color: var(--muted); font-size: .74rem; line-height: 1.4; }
.mcal-big .mcal-e b { font-weight: 700; } .mcal-e b { font-weight: 500; }
.mcal-big .mcal-e b::before { content: ''; display: inline-block; width: 8px; height: 8px; border-radius: 50%; background: var(--gold, #ffd166); margin-right: 7px; vertical-align: 1px; }
.mcal-n { font-size: .8rem; text-align: right; font-variant-numeric: tabular-nums; color: var(--ink-2); } .mcal-n span { display: block; white-space: nowrap; }
.mcal-past { opacity: .5; }
.mcal-h { font-size: .74rem; color: var(--muted); margin: 14px 0 0; }
.mcal-later { margin: 6px 0 0; font-size: .82rem; line-height: 1.7; } .mcal-later span { display: inline-block; margin-right: 14px; white-space: nowrap; }
.mcal details { margin-top: 10px; font-size: .8rem; line-height: 1.5; } .mcal summary { cursor: pointer; font-weight: 600; color: var(--accent); }
.mcal details ul { margin: 4px 0 0 18px; padding: 0; }
@media (max-width: 640px) { .mcal { padding: 6px 14px 14px; } .mcal-r { grid-template-columns: 90px minmax(0, 1fr); } .mcal-d { grid-row: 1 / span 3; } .mcal-t { grid-column: 2; font-size: .74rem; } .mcal-e { grid-column: 2; } .mcal-n { grid-column: 2; text-align: left; } }
"""

MKTCAL_JS = r"""(function () {
  var box = document.getElementById('mcal-list'), el = document.getElementById('mcal-data'); if (!box || !el) return;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function noon(d) { var p = d.split('-'); return new Date(Date.UTC(+p[0], +p[1] - 1, +p[2], 12)); }
  function day(d) { return noon(d).toLocaleDateString('en-US', { timeZone: 'UTC', weekday: 'short', month: 'short', day: 'numeric' }); }
  function clock(t) { if (!t) return ''; var h = +t.slice(0, 2); return (h % 12 || 12) + ':' + t.slice(3, 5) + (h < 12 ? ' am' : ' pm'); }
  function now() {
    var p = {}; new Intl.DateTimeFormat('en-US', { timeZone: 'America/New_York', hour12: false, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
      .formatToParts(new Date()).forEach(function (x) { p[x.type] = x.value; });
    return { d: p.year + '-' + p.month + '-' + p.day, t: (p.hour === '24' ? '00' : p.hour) + ':' + p.minute };
  }
  function draw(C) {
    var n = now(), t0 = noon(n.d), away = function (d) { return Math.round((noon(d) - t0) / 864e5); }, last = '', h = '';
    var up = (C.events || []).filter(function (e) { return e.date >= n.d; });
    up.filter(function (e) { return away(e.date) <= 14; }).forEach(function (e) {
      var k = away(e.date), past = !k && e.time && e.time <= n.t, first = e.date !== last; last = e.date;
      var nums = (e.nums || []).map(function (x) { return '<span>' + (x[0] ? esc(x[0]) + ' ' : '') + (x[2] ? (x[1] ? esc(x[1]) + ' → ' : 'forecast ') + '<b>' + esc(x[2]) + '</b>' : 'last ' + esc(x[1])) + '</span>'; }).join('');
      h += '<div class="mcal-r' + (e.big ? ' mcal-big' : '') + (past ? ' mcal-past' : '') + '"><div class="mcal-d">' + (first ? day(e.date) + '<small>' + (k === 0 ? 'today' : k === 1 ? 'tomorrow' : 'in ' + k + ' days') + '</small>' : '') + '</div>' +
        '<div class="mcal-t">' + clock(e.time) + (past ? ' · passed' : '') + '</div><div class="mcal-e"><b>' + esc(e.title) + '</b>' + (e.why || e.est ? '<small>' + esc(e.why) + (e.est ? ' Usual day, not confirmed yet.' : '') + '</small>' : '') + '</div><div class="mcal-n">' + nums + '</div></div>';
    });
    var later = up.filter(function (e) { return e.big && away(e.date) > 14 && away(e.date) <= 45; });
    if (later.length) h += '<p class="mcal-h">The big ones after that</p><div class="mcal-later">' + later.map(function (e) { return '<span><b>' + day(e.date) + '</b> ' + esc(e.title) + '</span>'; }).join('') + '</div>';
    var old = C.asOf ? -away(C.asOf) : 0;
    box.innerHTML = (h || '<p class="mcal-h">No dates saved for the next two weeks.</p>') + '<p class="mcal-h">Times are New York. Last checked ' + (C.asOf ? day(C.asOf) : 'never') + (old > 5 ? ' (' + old + ' days ago: dates may have changed)' : '') + '.</p>';
  }
  var C; try { C = JSON.parse(el.textContent); draw(C); } catch (e) { return; }
  // the daily price job refreshes the file between scans: take it when it is newer
  if (location.protocol.indexOf('http') === 0) fetch('market_calendar.json?t=' + Date.now(), { cache: 'no-store' }).then(function (r) { return r.ok ? r.json() : null; })
    .then(function (j) { if (j && j.events && (j.at || '') > (C.at || '')) { C = j; draw(C); } }).catch(function () {});
  setInterval(function () { draw(C); }, 6e5);
})();"""


def market_calendar_html(path=None):
    """The Today tab's "Coming up": the next two weeks' market-moving events (mtl/market_calendar.py; information only).
    '' without its file."""
    try:
        with open(path or os.path.join(ROOT, 'docs', 'market_calendar.json')) as f:
            C = json.load(f)
        data = json.dumps(dict(asOf=C['asOf'], at=C.get('at'), events=C['events']), separators=(',', ':'), ensure_ascii=False).replace('</', '<\\/')
    except (OSError, ValueError, KeyError, TypeError):
        return ''
    return (f'<section id="market-calendar"><style>{MKTCAL_CSS}</style><p class="section-label">Coming up: next 2 weeks <span class="hint">what can move the market. Information only, not a rule.</span></p>\n'
            '<div class="card mcal"><div id="mcal-list"></div><details><summary>Where this comes from</summary><ul>'
            '<li>GitHub refreshes it by itself, at every scan and with the daily price job.</li>'
            '<li><b>Gold dot</b> = one of the biggest. <b>Last → forecast</b> shows for this week’s reports only; the free calendar it comes from (Forex Factory’s weekly export) covers one week at a time.</li>'
            '<li>Fed: its published 2027 dates; minutes three weeks after each meeting. Auctions: the Treasury. Retail sales: the Census Bureau. GDP and PCE: the Commerce Department. Earnings: Yahoo.</li>'
            '<li>Jobs, CPI and PPI: the government’s 2027 schedule, saved by hand. They need next year’s dates once a year; the Issues list says when.</li>'
            '<li>“Usually” notes are the common reaction, not a forecast; the market can do the opposite.</li></ul></details></div>\n'
            f'<script type="application/json" id="mcal-data">{data}</script><script>{MKTCAL_JS}</script></section>\n')


SITUATIONS_CSS = '''
.sit { padding: 16px 20px; }
.sit-bar { display: flex; flex-wrap: wrap; gap: 6px 14px; align-items: center; font-size: .8rem; color: var(--muted); margin-bottom: 10px; }
.sit-bar .bt { font: inherit; font-weight: 600; color: var(--ink-2); background: var(--surface-2); border: 1px solid var(--hairline); border-radius: 8px; padding: 5px 11px; cursor: pointer; }
.sit-bar .bt.on { color: #fff; background: var(--accent); border-color: var(--accent); }
.sit-k { padding: 1px 7px; border-radius: 5px; color: var(--ink); }
.sit-sc { overflow-x: auto; -webkit-overflow-scrolling: touch; }
.sit table { border-collapse: separate; border-spacing: 3px; font-variant-numeric: tabular-nums; width: 100%; }
.sit th, .sit td { padding: 0; border: 0; font-size: .78rem; text-align: center; white-space: nowrap; text-transform: none; letter-spacing: 0; }
.sit th { color: var(--muted); font-weight: 500; font-size: .7rem; }
.sit .sit-l { position: sticky; left: 0; z-index: 2; background: var(--surface); text-align: left; min-width: 148px; padding: 3px 8px 3px 0; color: var(--ink); font-size: .8rem; font-weight: 600; line-height: 1.25; }
.sit .sit-l small { display: block; color: var(--muted); font-weight: 400; font-size: .66rem; white-space: normal; }
.sit .sit-m { font-size: 1.05rem; font-weight: 700; padding-top: 14px; }
.sit .sit-c { min-width: 41px; height: 32px; border-radius: 6px; background: var(--surface-2); color: var(--ink); font-weight: 600; position: relative; }
.sit .sit-c i { position: absolute; right: 3px; top: 0; font-style: normal; font-size: .42rem; line-height: 1.4; }
.sit svg { display: block; width: 92px; height: 28px; }
.sit .sit-now { display: inline-block; margin-left: 5px; padding: 0 6px; border-radius: 999px; background: var(--accent); color: #fff; font-size: .62rem; font-weight: 600; vertical-align: 1px; }
.sit .sit-n { color: var(--muted); padding: 0 4px; }
.sit[data-v="avg"] .sit-lost, .sit[data-v="lost"] .sit-avg { display: none; }
.sit details { margin-top: 12px; font-size: .82rem; line-height: 1.5; }
.sit summary { cursor: pointer; font-weight: 600; color: var(--accent); padding: 4px 0; }
.sit details ul { margin: 4px 0 0 18px; padding: 0; } .sit details li { margin: 3px 0; }
@media (max-width: 640px) { .sit { padding: 14px; } .sit .sit-l { min-width: 104px; max-width: 112px; white-space: normal; font-size: .74rem; } }
'''


def _sit_line(path, base):
    """The small line: the average year before (grey), the day (dot) and the next 14 months, on its own scale; dashed = any day."""
    from mtl.situations import AFTER, BEFORE
    nb = len(BEFORE)
    vals = path + [0] + (base[nb:] if base else [])
    lo, hi = min(vals), max(vals)
    x = lambda d: 4 + (d + 252) / 546 * 152   # noqa: E731
    y = lambda v: 38 - (v - lo) / ((hi - lo) or 1) * 34   # noqa: E731
    pts = lambda ds, vs: ' '.join(f'{x(d):.0f},{y(v):.1f}' for d, v in zip(ds, vs))   # noqa: E731
    up = base is None or sum(path[nb:]) >= sum(base[nb:])
    col = 'var(--muted)' if base is None else 'var(--pos)' if up else 'var(--neg)'
    dash = '' if base is None else f'<polyline points="{pts(AFTER, base[nb:])}" fill="none" stroke="var(--ink-2)" stroke-width="1.4" stroke-dasharray="3 4"/>'
    return (f'<svg viewBox="0 0 160 42" aria-hidden="true"><polyline points="{pts(BEFORE + [0], path[:nb] + [0])}" fill="none" stroke="var(--muted)" stroke-width="1.6"/>'
            f'{dash}<polyline points="{pts(AFTER, path[nb:])}" fill="none" stroke="{col}" stroke-width="2.2"/><circle cx="{x(0):.0f}" cy="{y(0):.1f}" r="3" fill="var(--ink)"/></svg>')


COUNTRIES_PATH = os.path.join(ROOT, 'data', 'country_moves.json')
COUNTRIES_CSS = """
#cn { background: #0a0e18; color: #eef3fb; border: 1px solid #1c2740; border-radius: 14px; padding: 16px; }
#cn .cn-bar { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; margin-bottom: 8px; }
#cn button { font: inherit; font-size: .86rem; font-weight: 600; min-height: 38px; padding: 0 14px; border-radius: 9px; border: 1px solid #2a3858; background: #17203a; color: #eef3fb; cursor: pointer; }
#cn button.on { background: #2a62c9; border-color: #2a62c9; }
#cn .cn-key { display: flex; flex-wrap: wrap; gap: 4px 14px; font-size: .82rem; color: #b8c5dc; }
#cn .cn-key i { display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: var(--c); margin-right: 6px; }
#cn .cn-say { margin: 4px 0 6px; font-size: .92rem; min-height: 1.4em; }
#cn svg { display: block; width: 100%; } #cn svg text { font-size: 11.5px; fill: #9fb0cc; font-family: inherit; } #cn svg .nm { fill: #dbe5f7; pointer-events: none; } #cn svg .us { fill: #fff; font-weight: 700; }
#cn circle.d { cursor: pointer; } #cn circle.sel { stroke: #fff; stroke-width: 2.5; }
#cn .cn-rank { columns: 3; column-gap: 26px; list-style: none; margin: 12px 0 0; padding: 0; font-size: .86rem; }
#cn .cn-rank li { break-inside: avoid; display: grid; grid-template-columns: 1.9em minmax(0, 1fr) auto; gap: 6px; padding: 5px 4px; border-bottom: 1px solid #172138; cursor: pointer; border-radius: 6px; }
#cn .cn-rank li.sel { background: #17203a; } #cn .cn-rank span { color: #7f90ad; } #cn .cn-rank .up { color: #3ddc97; } #cn .cn-rank .dn { color: #ff7a7a; } #cn .cn-rank b { font-variant-numeric: tabular-nums; }
#cn .cn-note { font-size: .8rem; color: #9fb0cc; margin: 12px 0 0; line-height: 1.5; } #cn .cn-note a { color: #8ab4ff; }
@media (max-width: 900px) { #cn .cn-rank { columns: 2; } } @media (max-width: 560px) { #cn { padding: 12px; } #cn .cn-rank { columns: 1; } }
"""
COUNTRIES_JS = r"""(function () {
  var $ = function (id) { return document.getElementById(id); }, src = $('cn-data'), sec = $('countries');
  if (!src || !sec) return;
  try {
    var D = JSON.parse(src.textContent), NS = 'http://www.w3.org/2000/svg', key = 'm12', sel = null;
    var COL = { 'Americas': '#4da3ff', 'Europe': '#ffb340', 'Asia Pacific': '#ff6b81', 'Middle East and Africa': '#3ddc97' };
    function pc(v) { return (v > 0 ? '+' : v < 0 ? '\u2212' : '') + Math.abs(v * 100).toFixed(1) + '%'; }
    function size(b) { return b >= 1000 ? '$' + (b / 1000).toFixed(1) + ' trillion' : '$' + b + ' billion'; }
    function el(n, a, t) { var e = document.createElementNS(NS, n); for (var k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; return e; }
    function list() { return D.rows.filter(function (r) { return r[key] != null; }).sort(function (a, b) { return b[key] - a[key]; }); }
    function say(L) {
      var us = L.filter(function (r) { return r.t === 'SPY'; })[0], span = key === 'm12' ? '1 year' : '6 months';
      if (sel) { var i = L.findIndex(function (r) { return r.t === sel; }), r = L[i]; if (r) { $('cn-say').textContent = r.name + ': ' + pc(r[key]) + ' in ' + span + ', number ' + (i + 1) + ' of ' + L.length + ' \u00b7 market size about ' + size(r.cap) + ' \u00b7 fund ' + r.t; return; } }
      var n = us ? L.filter(function (r) { return r[key] > us[key]; }).length : 0;
      $('cn-say').textContent = 'Best: ' + L[0].name + ' ' + pc(L[0][key]) + ' \u00b7 worst: ' + L[L.length - 1].name + ' ' + pc(L[L.length - 1][key]) + (us ? ' \u00b7 ' + n + ' of ' + (L.length - 1) + ' beat the US (' + pc(us[key]) + ')' : '');
    }
    function draw() {
      var L = list(), box = $('cn-chart'); if (!L.length) { sec.hidden = true; return; }
      var W = Math.max(280, box.clientWidth), small = W < 560, H = small ? 460 : 540, m = { l: 48, r: 14, t: 14, b: 40 };
      var lo = Math.min(0, L[L.length - 1][key]), hi = Math.max(0, L[0][key]), pad = (hi - lo || .1) * .07; lo -= pad; hi += pad;
      var c0 = Math.log10(Math.min.apply(0, L.map(function (r) { return r.cap; })) * .8), c1 = Math.log10(Math.max.apply(0, L.map(function (r) { return r.cap; })) * 1.35);
      var X = function (v) { return m.l + (Math.log10(v) - c0) / (c1 - c0) * (W - m.l - m.r); }, Y = function (v) { return m.t + (hi - v) / (hi - lo) * (H - m.t - m.b); };
      var g = el('svg', { viewBox: '0 0 ' + W + ' ' + H, height: H, role: 'img', 'aria-label': 'Each country: market size across, return up' });
      var st = [.05, .1, .2, .25, .5, 1, 2, 5].filter(function (s) { return (hi - lo) / s <= 8; })[0] || 10;
      for (var v = Math.ceil(lo / st) * st; v <= hi + 1e-9; v += st) { var z = Math.abs(v) < 1e-9; g.appendChild(el('line', { x1: m.l, x2: W - m.r, y1: Y(v), y2: Y(v), stroke: z ? '#4a5d86' : '#18223a', 'stroke-width': z ? 1.5 : 1 })); g.appendChild(el('text', { x: m.l - 7, y: Y(v) + 4, 'text-anchor': 'end' }, z ? '0%' : (v > 0 ? '+' : '\u2212') + Math.round(Math.abs(v) * 100) + '%')); }
      [100, 1000, 10000, 100000].concat(small ? [] : [300, 3000, 30000]).forEach(function (b) { var l = Math.log10(b); if (l < c0 || l > c1) return; g.appendChild(el('line', { x1: X(b), x2: X(b), y1: m.t, y2: H - m.b, stroke: '#121a2d' })); g.appendChild(el('text', { x: X(b), y: H - m.b + 17, 'text-anchor': 'middle' }, b >= 1000 ? '$' + b / 1000 + 'T' : '$' + b + 'B')); });
      g.appendChild(el('text', { x: (m.l + W - m.r) / 2, y: H - 5, 'text-anchor': 'middle' }, 'Size of the stock market'));
      var us = L.filter(function (r) { return r.t === 'SPY'; })[0], used = [];
      if (us) g.appendChild(el('line', { x1: m.l, x2: W - m.r, y1: Y(us[key]), y2: Y(us[key]), stroke: '#8fa3c7', 'stroke-dasharray': '5 5', opacity: .7 }));
      var P = L.map(function (r) { return { r: r, x: X(r.cap), y: Y(r[key]) }; });
      P.forEach(function (p) { used.push([p.x - 7, p.y - 7, p.x + 7, p.y + 7]); });
      P.forEach(function (p) {
        g.appendChild(el('circle', { cx: p.x, cy: p.y, r: 12, fill: COL[p.r.region] || '#8fa3c7', opacity: .2, 'pointer-events': 'none' }));
        var d = el('circle', { 'class': 'd' + (p.r.t === sel ? ' sel' : ''), cx: p.x, cy: p.y, r: 6.5, fill: COL[p.r.region] || '#8fa3c7', 'data-t': p.r.t }); d.appendChild(el('title', {}, p.r.name + ' ' + pc(p.r[key]))); g.appendChild(d);
      });
      // names: the selected one, the US, the best and worst first; a name with no clear space is left to the list below
      P.slice().sort(function (a, b) { function w(p) { var i = P.indexOf(p); return p.r.t === sel ? -2 : p.r.t === 'SPY' ? -1 : Math.min(i, P.length - 1 - i); } return w(a) - w(b); }).forEach(function (p) {
        var w = p.r.name.length * 6.5 + 4, q = [[p.x + 10, p.y + 4, 'start', p.x + 9], [p.x - 10, p.y + 4, 'end', p.x - 9 - w], [p.x, p.y - 11, 'middle', p.x - w / 2], [p.x, p.y + 20, 'middle', p.x - w / 2]];
        for (var i = 0; i < 4; i++) {
          var b = [q[i][3], q[i][1] - 10, q[i][3] + w, q[i][1] + 3];
          if (b[0] < m.l || b[2] > W - 2 || b[1] < 0 || b[3] > H - m.b) continue;
          if (used.some(function (u) { return b[0] < u[2] && b[2] > u[0] && b[1] < u[3] && b[3] > u[1]; })) continue;
          used.push(b); g.appendChild(el('text', { x: q[i][0], y: q[i][1], 'text-anchor': q[i][2], 'class': 'nm' + (p.r.t === 'SPY' ? ' us' : '') }, p.r.name)); break;
        }
      });
      box.textContent = ''; box.appendChild(g);
      var ol = $('cn-rank'); ol.textContent = '';
      L.forEach(function (r, i) { var li = document.createElement('li'); li.setAttribute('data-t', r.t); if (r.t === sel) li.className = 'sel'; [['span', i + 1], ['div', r.name], ['b', pc(r[key])]].forEach(function (c) { var e = document.createElement(c[0]); e.textContent = c[1]; if (c[0] === 'b') e.className = r[key] >= 0 ? 'up' : 'dn'; li.appendChild(e); }); ol.appendChild(li); });
      [].forEach.call(document.querySelectorAll('#cn [data-k]'), function (b) { var on = b.getAttribute('data-k') === key; b.classList.toggle('on', on); b.setAttribute('aria-pressed', String(on)); });
      say(L);
    }
    $('cn').addEventListener('click', function (e) {
      var b = e.target.closest('[data-k]'), t = e.target.closest('[data-t]');
      if (b) key = b.getAttribute('data-k'); else if (t) { t = t.getAttribute('data-t'); sel = sel === t ? null : t; } else return;
      draw();
    });
    var rt, was = 0; window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(function () { var w = $('cn-chart').clientWidth; if (w && w !== was) { was = w; draw(); } }, 120); });
    draw(); was = $('cn-chart').clientWidth;
  } catch (e) { sec.hidden = true; if (window.console) console.warn('country chart skipped: ' + e); }   // bad data hides this card and nothing else
})();"""


def countries_html(path=None):
    """The Research tab's "Countries ranked" chart (data/country_moves.json, mtl/countries.py; information only): market size
    across, 6-month or 1-year return up. '' without the data."""
    try:
        with open(path or COUNTRIES_PATH) as f:
            D = json.load(f)
        rows = [dict(t=r['t'], name=r['name'], region=r['region'], cap=r['cap'], m6=r.get('m6'), m12=r.get('m12')) for r in D['rows'] if r['cap'] > 0]
        if len(rows) < 5:
            return ''
        day = datetime.strptime(D['asOf'], '%Y-%m-%d').strftime('%b %-d, %Y')
        js = json.dumps(dict(rows=rows), separators=(',', ':')).replace('</', '<\\/')
    except Exception as e:   # noqa: BLE001 - information only: a bad file must not stop the page
        print(f'  country chart skipped: {e}', file=sys.stderr)
        return ''
    key = ''.join(f'<span><i style="--c:{c}"></i>{n}</span>' for n, c in (('Americas', '#4da3ff'), ('Europe', '#ffb340'), ('Asia Pacific', '#ff6b81'), ('Middle East and Africa', '#3ddc97')))
    return (f'<section id="countries"><style>{COUNTRIES_CSS}</style><p class="section-label">Countries ranked <span class="hint">{len(rows)} stock markets by size and return, in dollars. Information only, not a rule.</span></p>\n'
            '<div class="card" id="cn"><div class="cn-bar"><button type="button" data-k="m6">6 months</button><button type="button" data-k="m12">1 year</button>'
            f'<div class="cn-key">{key}</div></div><p class="cn-say" id="cn-say" aria-live="polite"></p><div id="cn-chart"></div><ol class="cn-rank" id="cn-rank"></ol>'
            f'<p class="cn-note">Higher = did better, further right = a bigger market (each step is several times larger). Dashed line = the US. Tap a dot or a name. '
            f'Prices to {day}: each country is its US-traded fund, so returns are in dollars and include dividends and the currency. Small markets without such a fund are not here. '
            'Sizes are rounded 2026 figures from <a href="https://en.wikipedia.org/wiki/List_of_countries_by_stock_market_capitalization" target="_blank" rel="noopener">Wikipedia</a>.</p></div>\n'
            f'<script type="application/json" id="cn-data">{js}</script>\n<script>{COUNTRIES_JS}</script></section>\n')


def situations_html(markets=None):
    """The Research tab's "What happens next, by situation" (mtl/situations.py; information only), worked out from the saved
    closes at every render. '' when they can't be read."""
    try:
        sys.path.insert(0, ROOT)
        from mtl import situations as sz
        M = sz.build() if markets is None else markets
        heads = ''.join(f'<th>{h}</th>' for h, _ in sz.HORIZONS)

        def cell(c, kind):
            if c is None:
                return f'<td class="sit-c sit-{kind}">–</td>'
            bg = '' if abs(c['c']) < .03 else f' style="background:rgba({"24,160,104" if c["c"] > 0 else "205,62,62"},{.12 + .73 * abs(c["c"]):.2f})"'
            txt = ('0.0' if not c["v"] else f'{c["v"]:+.1f}') if kind == 'avg' else f'{c["v"]}%'
            return f'<td class="sit-c sit-{kind}"{bg}>{txt.replace("-", "−")}{"<i>●</i>" if c["both"] else ""}</td>'
        body = ''
        for m in M:
            base = m['rows'][0]['path']
            body += f'<tr><th class="sit-l sit-m">{_e(m["name"])}</th><th>before ● after</th>{heads}<th>times</th></tr>'
            for i, r in enumerate(m['rows']):
                now = '<span class="sit-now">now</span>' if r.get('now') else ''
                body += (f'<tr><th class="sit-l" scope="row">{_e(r["name"])}{now}<small>{_e(r["when"])}</small></th><td>{_sit_line(r["path"], base if i else None)}</td>'
                         + ''.join(cell(c, 'avg') for c in r['avg']) + ''.join(cell(c, 'lost') for c in r['lost']) + f'<td class="sit-n">{r["times"] or ""}</td></tr>')
        day = lambda d: datetime.strptime(d, '%Y-%m-%d').strftime('%b %-d, %Y')   # noqa: E731
        spans = '; '.join(f'{_e(m["name"])} {day(m["first"])} to {day(m["last"])}' for m in M)
        return (f'<section id="situations"><style>{SITUATIONS_CSS}</style><p class="section-label">What happens next, by situation '
                '<span class="hint">SPY, gold, long bonds and the dollar, 1 week to 14 months later. Information only, not a rule.</span></p>\n'
                '<div class="card sit" data-v="avg"><div class="sit-bar"><span><button type="button" class="bt on" data-v="avg">Average move</button> '
                '<button type="button" class="bt" data-v="lost">How often it lost</button></span>'
                '<span><span class="sit-k" style="background:rgba(24,160,104,.7)">green</span> better than any day &nbsp;<span class="sit-k" style="background:rgba(205,62,62,.7)">red</span> worse</span>'
                '<span>● same result in both halves of the data</span></div>'
                f'<div class="sit-sc" tabindex="0" role="region" aria-label="What happens next, by situation"><table>{body}</table></div>'
                '<details><summary>How this is made</summary><ul>'
                '<li><b>Situation:</b> each day, where the close sits inside its last week, month, 6 months and year. The top third is "high", the bottom third is "low".</li>'
                '<li><b>Numbers:</b> the average move in % from every past day in that situation, or how often the price was lower. "Any day" is the average of all days. Colour compares the two.</li>'
                '<li><b>Times:</b> separate stretches, more than a month apart. The days inside a stretch overlap, so with few times (under about 20) don’t lean on it.</li>'
                '<li><b>● :</b> better (or worse) than any day in both the first and the second half of the years. No dot means it flipped.</li>'
                '<li><b>Small line:</b> the average year before (grey), the day itself (dot), and the next 14 months, green when above any day on average. Dashed is any day. Each line has its own scale.</li>'
                f'<li><b>Days counted:</b> {spans}. The first three years of prices are left out.</li>'
                '<li><b>Prices:</b> SPY with dividends, gold and long-bond prices as in the plan’s backtest, then the funds’ daily closes (SPY, GLD, TLT). The dollar is the Federal Reserve’s broad index to Dec 18, 2026, then the US Dollar Index.</li>'
                '<li><b>Updates:</b> worked out again from the latest closes each time this page is rebuilt. "Now" marks the situation at the last close. No trading costs.</li>'
                '</ul></details></div>'
                "<script>(function () { var s = document.querySelector('#situations .sit'); if (!s) return; [].forEach.call(s.querySelectorAll('.sit-bar .bt'), function (b) { "
                "b.setAttribute('aria-pressed', b.classList.contains('on')); b.onclick = function () { s.setAttribute('data-v', b.getAttribute('data-v')); "
                "[].forEach.call(s.querySelectorAll('.sit-bar .bt'), function (o) { o.classList.toggle('on', o === b); o.setAttribute('aria-pressed', o === b); }); }; }); })();</script></section>\n")
    except Exception as e:   # noqa: BLE001 - information only: a bad file must not stop the page
        print(f'  situations skipped: {e}', file=sys.stderr)
        return ''


HEATLINE_CSS = '''
.hl { padding: 16px 18px 14px; background: #0b0f1a; color: #eef3fb; border-color: #1c2740; }
.hl-ctl { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; font-size: .8rem; margin-bottom: 6px; }
.hl-ctl button, .hl-ctl input { font: inherit; font-weight: 600; color: #dbe5f5; background: #17213a; border: 1px solid #2a3a5e; border-radius: 8px; padding: 6px 12px; min-height: 34px; color-scheme: dark; }
.hl-ctl button { cursor: pointer; } .hl-ctl button.go { background: #ff6a2b; border-color: #ff6a2b; color: #14090a; } .hl-ctl button:disabled { opacity: .55; cursor: default; }
.hl-key { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; font-size: .76rem; color: #9fb0cc; margin: 0 0 10px; }
.hl-key i { display: inline-block; width: 120px; height: 9px; border-radius: 5px; background: linear-gradient(90deg, #1d6bff, #2aa5ff 14%, #5a5fd0 27%, #c2264f 40%, #ff4a1c 56%, #ff9a1f 75%, #ffd84a 90%, #fff3c0); }
.hl canvas { display: block; width: 100%; }
.hl-big { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 18px; }
.hl-h { display: flex; justify-content: space-between; gap: 8px; align-items: baseline; font-size: .8rem; color: #9fb0cc; }
.hl-h b { color: #fff; } .hl-big canvas { height: 190px; touch-action: pan-y; }
.hl-t { font-size: 1.15rem; font-weight: 700; margin: 4px 0 6px; } .hl-t small { font-size: .78rem; font-weight: 400; color: #9fb0cc; margin-left: 6px; }
.hl-g { display: grid; grid-column: 1 / -1; grid-template-columns: 1fr 1fr 14px 1fr 1fr; gap: 4px 10px; font-size: .72rem; font-weight: 700; letter-spacing: .06em; text-transform: uppercase; color: #9fb0cc; border-top: 1px solid #1c2740; margin: 12px 0 2px; padding: 10px 8px 0; } .hl-g span { grid-column: 1 / 4; } .hl-g i:nth-of-type(2) { grid-column: 1; } .hl-g i:nth-of-type(4) { grid-column: 4; } .hl-g i { font-style: normal; font-weight: 400; letter-spacing: 0; text-transform: none; } .hl-g i.k { grid-column: 4 / -1; text-align: right; white-space: nowrap; }
#hl-rows { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 18px; }
.hl-r { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 10px; align-items: center; min-width: 0; width: 100%; font: inherit; font-size: .84rem; text-align: left; color: inherit; background: none; border: 0; border-radius: 8px; padding: 8px; cursor: pointer; }
.hl-r:hover { box-shadow: inset 0 0 0 1px #2a3a5e; } .hl-r.on { box-shadow: inset 0 0 0 1px #ff6a2b; } .hl-r canvas { height: 96px; min-width: 0; }
.hl-n { font-weight: 600; line-height: 1.2; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; } .hl-n small { margin-left: 6px; font-weight: 400; font-size: .7rem; color: #9fb0cc; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.hl-v { display: flex; justify-content: flex-end; align-items: center; gap: 8px; font-variant-numeric: tabular-nums; white-space: nowrap; }
.hl-p { font-size: .72rem; font-weight: 700; border-radius: 999px; padding: 2px 9px; color: #0b0f1a; }
.hl-big canvas { cursor: pointer; }
.hl-any { margin-top: 14px; } .hl-any p { margin: 4px 0 8px; font-size: .82rem; color: #c5d1e6; font-variant-numeric: tabular-nums; } .hl-any p b { color: #fff; font-size: 1.1rem; }
.hl #ha-in { width: 170px; text-transform: uppercase; } .hl-ctl span { color: #9fb0cc; } #hl { scroll-margin-top: 84px; } .hl-vw { display: inline-block; font-style: normal; font-weight: 700; font-size: .72rem; line-height: 1.5; background: #dbe6fb; color: #0b0f1a; border-radius: 999px; padding: 1px 8px; margin-left: 4px; white-space: nowrap; } #hl-fw { margin-left: 0; } .hl-vw[hidden] { display: none; } .hl-h b { white-space: nowrap; } .hl-h span { text-align: right; } #hs-v { color: #9fb0cc; min-height: 1.9em; } .hl-any #hs-v b { display: inline-block; font-size: .84rem; background: #dbe6fb; color: #0b0f1a; border-radius: 999px; padding: 3px 11px; margin-right: 8px; } #ha-no { margin: 4px 0 8px; font-size: .82rem; } .hl-pick p { margin: 0 !important; } .hl #ha-in::placeholder { text-transform: none; color: #7f90ad; } .hl-any label { display: inline-flex; align-items: center; gap: 6px; color: #9fb0cc; } .hl-any label input { min-height: 0; }
.hl-any canvas { height: 400px; touch-action: pan-y; } .hl-any #ha-b { height: 320px; } .hl-any #hs-c { height: 460px; } .hl-pick { display: flex; align-items: center; justify-content: space-between; gap: 12px; } .hl-pick b { font-size: 1.15rem; color: #fff; } .hl-any .hl-key b { font-size: inherit; } #hs-no, #ha-no { color: #ffb38a; } #hs-no:empty, #ha-no:empty { display: none; } .hl-any .hl-h { margin-top: 8px; } .hl-any #ha-w .hl-ctl { margin: 10px 0 0; }
.hl-full { width: 96vw; max-width: 1500px; height: 92vh; max-height: none; border: 1px solid #2a3a5e; border-radius: 14px; padding: 14px 16px; background: #0b0f1a; color: #eef3fb; }
.hl-full[open] { display: flex; flex-direction: column; gap: 6px; } .hl-full::backdrop { background: rgba(0,0,0,.7); }
.hl-full .hl-top { display: flex; align-items: center; gap: 8px; } .hl-full .hl-top b { font-size: 1.3rem; margin-right: auto; } .hl-full .hl-top small { font-size: .82rem; font-weight: 400; color: #9fb0cc; }
.hl-full .hl-w { flex: 1; min-height: 0; } .hl-full canvas { width: 100%; height: 100%; display: block; touch-action: pan-y; }
.hl-full p { margin: 0; font-size: .82rem; color: #c5d1e6; font-variant-numeric: tabular-nums; min-height: 1.3em; } .hl-full p.o { color: #9fb0cc; font-size: .76rem; }
.hl-ctl button[aria-pressed="true"] { background: #2b62c9; border-color: #2b62c9; color: #fff; }
.hl details { margin-top: 12px; font-size: .82rem; line-height: 1.5; color: #c5d1e6; } .hl summary { cursor: pointer; font-weight: 600; color: #7fb6ff; padding: 4px 0; }
.hl details ul { margin: 4px 0 0 18px; padding: 0; } .hl details li { margin: 3px 0; }
@media (max-width: 700px) { .hl-full { width: 100vw; max-width: 100vw; height: 100vh; height: 100dvh; margin: 0; border: 0; border-radius: 0; padding: 10px 10px 14px; } .hl { padding: 14px 12px; } .hl-any canvas { height: 300px; } .hl-any #ha-b { height: 250px; } .hl #ha-in { width: 136px; font-size: 16px; } .hl-big { grid-template-columns: 1fr; } .hl-big canvas { height: 150px; }
  #hl-rows { display: block; } .hl-r { gap: 2px 8px; padding: 5px 4px; } .hl-r canvas { height: 84px; } .hl-g { grid-template-columns: 1fr 1fr; gap: 2px 8px; padding: 10px 4px 0; } .hl-g span { grid-column: 1; } .hl-g i.k { grid-column: 2; } .hl-g i.w { display: none; } }
'''

HEATLINE_MATH = r"""
  // Prices from daily moves in basis points (null before the first price).
  function hlPrices(bp, from, to) { var out = [], v = null; for (var i = from; i <= to; i++) { var x = bp[i]; if (x == null) { out.push(null); continue; } v = v == null ? 1 : v * (1 + x / 1e4); out.push(v); } return out; }
  // The line's points (sub per day, straight between closes) and, at each, the days spent within `band` of that level up to then.
  // band = mult x the average daily move over the half year before the window (the window's own where there is none).
  function hlHeat(px, n, sub, mult) {
    var w = px.slice(-n), pre = px.slice(-n - 126, -n + 1), i, j;
    if (w.length < n || w[0] == null) return null;
    function avg(a) { var s = 0, c = 0; for (var q = 1; q < a.length; q++) if (a[q] != null && a[q - 1] != null) { s += Math.abs(Math.log(a[q] / a[q - 1])); c++; } return c >= 20 ? s / c : null; }
    var band = Math.max(mult * (avg(pre) || avg(w) || 0.01), 0.0003), v = [], g = [], o = [];
    for (i = 0; i < n - 1; i++) for (j = 0; j < sub; j++) v.push(w[i] + (w[i + 1] - w[i]) * j / sub);
    v.push(w[n - 1]);
    for (i = 0; i < v.length; i++) g.push(Math.log(v[i]));
    for (i = 0; i < v.length; i++) { var c = 0; for (j = 0; j <= i; j++) if (Math.abs(g[j] - g[i]) <= band) c++; o.push(c / sub); }
    return { v: v, o: o, g: g, band: band, sub: sub, n: n };
  }
  // The days spent around any price v up to point i (at the line's own price this is o[i]).
  function hlLevel(S, v, i) { var c = 0, q = Math.log(v); for (var j = 0; j <= i; j++) if (Math.abs(S.g[j] - q) <= S.band) c++; return c / S.sub; }
"""

HEATLINE_JS = r"""(function () {
  var box = document.getElementById('hl'), src = document.getElementById('hl-data'), clk = document.getElementById('mclock-data'), dlg = document.getElementById('hl-full');
  if (!box || !src) return;
  if (!clk) { document.getElementById('heatline').hidden = true; return; }
__MATH__
  var RG = { q: { n: 64, sub: 8, mult: 0.75, full: 14, name: '3 months' }, h: { n: 127, sub: 4, mult: 1, full: 25, name: '6 months' }, m: { n: 22, sub: 8, mult: 0.5, full: 6, name: '1 month' }, y: { n: 253, sub: 4, mult: 1.5, full: 45, name: '1 year' },
    sa: { mult: 1.5, full: 80, name: 'All' }, s20: { mult: 1.5, full: 60, name: '20 years' }, s10: { mult: 1.5, full: 36, name: '10 years' }, s5: { mult: 1.5, full: 24, name: '5 years' }, s1: { mult: 1.5, full: 45, name: '1 year' } };   // the s ones: SPY's own long card (weeks, and days for 1 year)
  var BG = '#0b0f1a', INK = '#eef3fb', MU = '#9fb0cc', ST = [[0, 29, 107, 255], [.14, 42, 165, 255], [.27, 90, 95, 208], [.4, 194, 38, 79], [.56, 255, 74, 28], [.75, 255, 154, 31], [.9, 255, 216, 74], [1, 255, 243, 192]];
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var D, DT, BP, X0, end, cur = 'SPY', cache = {}, timer = null, hov = null, G = null, mode = 'c', rng = 'm', geo = {};
  function $(i) { return document.getElementById(i); }
  function esc(x) { return String(x).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function day(d, y) { var p = d.split('-'); return MON[+p[1] - 1] + ' ' + (+p[2]) + (y ? ', ' + p[0] : ''); }
  function rgb(q) { q = Math.max(0, Math.min(1, q)); for (var i = 1; i < ST.length; i++) if (q <= ST[i][0]) { var a = ST[i - 1], b = ST[i], f = (q - a[0]) / (b[0] - a[0]); return [1, 2, 3].map(function (k) { return Math.round(a[k] + (b[k] - a[k]) * f); }); } return ST[ST.length - 1].slice(1); }
  function css(c) { return 'rgb(' + c.join(',') + ')'; }
  var COL = []; for (var q = 0; q <= 30; q++) COL.push(css(rgb(q / 30)));
  function load() {
    var C = JSON.parse(clk.textContent); D = JSON.parse(src.textContent); DT = C.dates; BP = C.trend.r; end = DT.length - 1; X0 = D.from ? DT.indexOf(D.from) : 0;
    var i = $('hl-date'); i.min = DT[300]; i.max = i.value = DT[end];
  }
  var OT = {};   // tickers outside the list: their moves and candles, made from docs/ohlc.json when picked
  function other(k) {
    if (D.x[k] || D.bars[k] || BP[k] || !PK || !PK.t[k]) return null; if (OT[k]) return OT[k];
    var by = {}, x = [], bars, p = null; PK.t[k].forEach(function (b, i) { if (b && b[3]) by[PK.dates[i]] = b; });
    bars = DT.slice(X0).map(function (d) { var b = by[d]; if (!b) { x.push(null); return null; } x.push(p ? (b[3] / p - 1) * 1e4 : 0); p = b[3]; return b[0] ? [b[0], b[1], b[2], b[3]].concat(b[4] ? [Math.max(1, b[4] / 1000)] : []) : null; });
    return (OT[k] = { x: x, bars: bars });
  }
  function ser(k, r) {   // one market's line for a range, ending on the picked date (kept until the date changes)
    var id = k + r; if (id in cache) return cache[id];
    var R = RG[r], ot = other(k), own = ot ? ot.x : D.x[k], o = own ? X0 : 0, px = hlPrices(own || BP[k], Math.max(0, end - o - R.n - 126), end - o);
    var S = end - o < R.n - 1 ? null : hlHeat(px, R.n, R.sub, R.mult), bk = ot ? ot.bars : D.bars[k], b = bk, a = end - R.n + 1 - X0;
    if (S) S.dt = DT.slice(end - R.n + 1, end + 1);
    if (S && b && a >= 0) { b = b.slice(a, a + R.n); var q = R.n - 1; while (q > 0 && !b[q]) q--; if (q > R.n - 6 && b.filter(Boolean).length > R.n * .75) { S.c = b; S.last = b[q][3] * S.v[S.v.length - 1] / S.v[q * R.sub]; S.rv = relVol(bk.slice(0, a + R.n), R.n); } }   // the days' open, high, low, close and the price scale
    return (cache[id] = S);
  }
  function pct(x) { return (x >= 0 ? '+' : '−') + Math.abs(x).toFixed(1) + '%'; }
  function move(S, i) { return S ? (S.v[i == null ? S.v.length - 1 : i] / S.v[0] - 1) * 100 : 0; }
  function mood(S, r) { var q = S.o[S.o.length - 1] / RG[r].full; return q < .25 ? ['New price', '#2aa5ff'] : q < .6 ? ['Warming up', '#ff7a4a'] : ['Settled', '#ffd84a']; }
  // The candles of one window: each day's, or each week's where a day would be too thin. ix = the point its colour is read at.
  function weeks(S, D1, by) {   // by: 'm' months, 'q' quarters, 'y' years instead of weeks
    var out = [], key = null;
    D1.forEach(function (b, i) { if (!b) return; var t = S.dt[i], d = new Date(t + 'T12:00:00Z'), m = by === 'y' ? t.slice(0, 4) : by === 'q' ? t.slice(0, 4) + Math.floor((+t.slice(5, 7) - 1) / 3) : by === 'm' ? t.slice(0, 7) : Math.floor((d.getTime() / 864e5 + 3) / 7), q = out[out.length - 1];
      if (m !== key) { key = m; out.push({ a: i, z: i, o: b.o, h: b.h, l: b.l, c: b.c }); } else { q.z = i; q.h = Math.max(q.h, b.h); q.l = Math.min(q.l, b.l); q.c = b.c; } });
    return out;
  }
  function candles(S, w, daily) {
    if (!S.c) return null;
    var D1 = S.c.map(function (b, i) { return b && { a: i, z: i, o: b[0], h: b[1], l: b[2], c: b[3] }; });
    if (daily || w / S.n >= 3.4) return { k: 'daily', b: D1.filter(Boolean), w: weeks(S, D1) };
    if (S.per > 1) {   // years of data: the finest candles that still have room
      var pick = [['monthly', 'm'], ['quarterly', 'q'], ['yearly', 'y']];
      for (var i = 0; i < 3; i++) { var g = weeks(S, D1, pick[i][1]); if (w / g.length >= 5 || i === 2) return { k: pick[i][0], b: g }; }
    }
    return { k: 'weekly', b: weeks(S, D1) };
  }
  // Each day's volume against the average of the 50 days before it (a name's first 20 saved days: against its first 50).
  function relVol(all, n) {
    var v = all.map(function (b) { return b && b[4] || 0; }), k = v.length - n, f = v.filter(Boolean); if (f.length < v.length * .75) return null;
    var m0 = f.slice(0, 50).reduce(function (a, b) { return a + b; }, 0) / Math.min(50, f.length);
    return v.slice(-n).map(function (q, i) { var p = v.slice(Math.max(0, k + i - 50), k + i).filter(Boolean), m = p.length >= 20 ? p.reduce(function (a, b) { return a + b; }, 0) / p.length : m0; return q ? Math.max(.3, Math.min(3, q / m)) : 1; });
  }
  // One glowing line (or its candles) into the box x, y, w, h of g. The glow is the drawing made small and stretched, so it
  // works in every browser. Returns what the pointer needs: at(px) -> the point under it.
  function chart(g, x, y, w, h, S, r, frac, o) {
    if (!S || w < 8 || h < 8) return null;
    o = o || {};
    var N = S.v.length, last = Math.max(1, Math.round((N - 1) * frac)), full = RG[r].full, step = o.small ? S.sub / (r === 'm' ? 4 : 1) : 1, big = !o.small, i;
    var usd = big && S.last ? S.last / S.v[N - 1] : null, R = usd ? 50 : 10, K = big && o.candle ? candles(S, w - 4 - R, o.plain) : null, k1 = usd || 1, UP = '#2fbf71', DN = '#ef5350';
    var lo = Math.min.apply(null, S.v) * k1, hi = Math.max.apply(null, S.v) * k1;
    if (K) K.b.forEach(function (b) { lo = Math.min(lo, b.l); hi = Math.max(hi, b.h); });
    var pt = h * (o.small ? (h < 60 ? .2 : .1) : .08), VH = o.vol && S.vol ? Math.min(70, h * .18) : 0, pb = o.small ? pt : Math.max(30, h * .08) + VH, PW = w - 4 - R;
    var RV = S.rv;
    // 0 for a chart's quietest stretches, 1 for its busiest: between its own 10th and 95th percentile, so the difference shows at any size.
    function spread(a) { var q = a.slice().sort(function (m, n) { return m - n; }), l = q[Math.floor((q.length - 1) * .1)], d = Math.max(.25, q[Math.floor((q.length - 1) * .95)] - l); return a.map(function (m) { return Math.max(0, Math.min(1, (m - l) / d)); }); }
    var E = null; if (K) { var wt = S.c.map(function (b, i) { return RV ? RV[i] : 1; });
      if (RV && (K.k !== 'daily' || S.per > 1)) {   // a week, a quarter or a year averages out near normal: its width is spread out instead
        var gm = K.b.map(function (b) { var t = 0; for (var q = b.a; q <= b.z; q++) t += wt[q]; return t / (b.z - b.a + 1); }), gs = spread(gm);
        K.b.forEach(function (b, j) { for (var q = b.a; q <= b.z; q++) wt[q] *= (.35 + 2.4 * gs[j]) / gm[j]; }); }
      var sm = wt.reduce(function (a, b) { return a + b; }, 0); E = [4]; wt.forEach(function (q) { E.push(E[E.length - 1] + PW * q / sm); }); }
    function mid(d) { return (E[d] + E[d + 1]) / 2; }
    var TH = null;
    function thick(i) {   // the days within a few pixels averaged together, then spread out
      if (!TH) { var z = Math.max(1, Math.round((o.small ? S.n > 60 ? 7 : 2.5 : S.per > 1 ? 6 : 4) * S.n / PW)); TH = spread(RV.map(function (_, d) { var t = 0, c = 0; for (var q = Math.max(0, d - z); q <= Math.min(S.n - 1, d + z); q++) { var k = z + 1 - Math.abs(q - d); t += RV[q] * k; c += k; } return t / c; })); }
      var d = i / S.sub, a = Math.min(S.n - 1, Math.floor(d)), f = d - a; return TH[a] * (1 - f) + TH[Math.min(S.n - 1, a + 1)] * f;
    }
    var X = function (i) { if (K) { var d = i / S.sub, a = Math.min(S.n - 1, Math.floor(d)), f = d - a; return f && a < S.n - 1 ? mid(a) + (mid(a + 1) - mid(a)) * f : mid(a); } return K ? 4 + PW * (i / S.sub + .5) / S.n : 4 + PW * i / (N - 1); }, sc = o.log ? Math.log : function (p) { return p; }, Y = function (p) { return pt + (h - pt - pb) * (1 - (sc(p) - sc(lo)) / ((sc(hi) - sc(lo)) || 1)); };
    function lv(i) { return Math.min(30, Math.round(30 * Math.min(1, S.o[i] / full))); }
    var ix = []; for (i = 0; i < last; i += step) ix.push(i); ix.push(last);
    var lev = ix.map(lv), day1 = Math.floor(last / S.sub + 1e-9);
    // A candle's colour by price level: from its high to its low, how long price had spent around each price by that day.
    function levels(b) {
      var z = Math.min(b.z * S.sub, last), id = K.k + b.a + '_' + z, C = S.lev || (S.lev = {}); if (C[id]) return C[id];
      var n = Math.max(2, Math.min(28, Math.round((Y(b.l) - Y(b.h)) / 4))), out = [], mx = 0;
      for (var q = 0; q <= n; q++) { var d = Math.min(1, hlLevel(S, (b.h - (b.h - b.l) * q / n) / k1, z) / full); mx = Math.max(mx, d); out.push(d); }
      return (C[id] = { q: out, L: Math.round(30 * mx) });
    }
    function ink(c, b, k) {
      var v = levels(b), y0 = Y(b.h) * k, y1 = Y(b.l) * k; if (y1 - y0 < .5) return COL[v.L];
      var gr = c.createLinearGradient(0, y0, 0, y1); v.q.forEach(function (d, i) { gr.addColorStop(i / (v.q.length - 1), css(rgb(d))); }); return gr;
    }
    function strokes(c, k, lw, al, grow) {
      c.lineCap = c.lineJoin = 'round';
      if (K) {
        K.b.forEach(function (b) {
          if (b.a > day1) return;
          var L = o.plain ? 0 : levels(b).L, xm = (E[b.a] + E[b.z + 1]) / 2, sw = E[b.z + 1] - E[b.a], bw = S.rv ? Math.max(1.2, sw - Math.min(3, sw * .25)) : Math.max(1, Math.min(26, PW / K.b.length * .62)), top = Y(Math.max(b.o, b.c)), bot = Y(Math.min(b.o, b.c)), soft = k < 1;
          c.strokeStyle = c.fillStyle = o.plain ? (b.c < b.o ? DN : UP) : ink(c, b, k); c.globalAlpha = soft ? al + (1 - al) * .6 * L / 30 : 1; c.lineWidth = soft ? lw * .5 * k : 1.3;
          c.beginPath(); c.moveTo(xm * k, Y(b.h) * k); c.lineTo(xm * k, top * k); c.moveTo(xm * k, bot * k); c.lineTo(xm * k, Y(b.l) * k); c.stroke();
          if (o.plain || b.c < b.o || bw < 3) c.fillRect((xm - bw / 2) * k, top * k, bw * k, Math.max(1.4, bot - top) * k);
          else { if (S.rv && !soft) { c.globalAlpha = .22; c.fillRect((xm - bw / 2) * k, top * k, bw * k, Math.max(1.4, bot - top) * k); c.globalAlpha = 1; } c.strokeRect((xm - bw / 2 + .7) * k, top * k, (bw - 1.4) * k, Math.max(1.4, bot - top) * k); }
        });
        c.globalAlpha = 1; return;
      }
      if (S.rv) {   // thick on heavy volume, thin on light; the colour is still the heat
        var top1 = o.small ? S.n > 60 ? 7.5 : 8.5 : Math.max(9, Math.min(S.per > 1 ? 18 : 20, h * .04, PW / 20)), th0 = o.small ? .7 : 1;
        function wid(p) { return th0 + (top1 - th0) * Math.pow(thick(p), 1.6); }
        function heat(p) { return Math.min(1, S.o[p] / full); }
        for (var e = 1; e < ix.length; e++) {   // short pieces, so width and colour change smoothly
          var i0 = ix[e - 1], i1 = ix[e], x0 = X(i0), y0 = Y(S.v[i0] * k1), dx = X(i1) - x0, dy = Y(S.v[i1] * k1) - y0, m = Math.max(1, Math.min(24, Math.ceil(Math.sqrt(dx * dx + dy * dy) * k / 2))), w0 = wid(i0), w1 = wid(i1), h0 = heat(i0), h1 = heat(i1);
          for (var u = 0; u < m; u++) {
            var f = (u + .5) / m, ht = h0 + (h1 - h0) * f, wd = w0 + (w1 - w0) * f, dim = k < 1 ? al + (1 - al) * .6 * ht : 1;
            c.strokeStyle = css(rgb(ht).map(function (q) { return Math.round(q * dim); })); c.lineWidth = (k < 1 ? wd * .8 + lw * .9 + grow * ht : wd) * k;
            c.beginPath(); c.moveTo((x0 + dx * u / m) * k, (y0 + dy * u / m) * k); c.lineTo((x0 + dx * (u + 1) / m) * k, (y0 + dy * (u + 1) / m) * k); c.stroke();
          }
        }
        c.globalAlpha = 1; return;
      }
      for (var a = 1; a < ix.length;) {
        var L = lev[a], b = a; c.beginPath(); c.moveTo(X(ix[a - 1]) * k, Y(S.v[ix[a - 1]] * k1) * k);
        while (b < ix.length && lev[b] === L) { c.lineTo(X(ix[b]) * k, Y(S.v[ix[b]] * k1) * k); b++; }
        c.strokeStyle = COL[L]; c.lineWidth = (lw + grow * L / 30) * k; c.globalAlpha = al + (1 - al) * .6 * L / 30; c.stroke(); a = b;
      }
      c.globalAlpha = 1;
    }
    function cv(a, b) { var c = document.createElement('canvas'); c.width = Math.max(2, Math.ceil(a)); c.height = Math.max(2, Math.ceil(b)); return c; }
    g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.fillStyle = BG; g.fillRect(x, y, w, h);
    if (usd) {   // price lines
      var sp = (hi - lo) / (S.per ? 6 : 4), mg = Math.pow(10, Math.floor(Math.log10(sp))), st = [1, 2, 2.5, 5, 10].map(function (q) { return q * mg; }).filter(function (q) { return q >= sp; })[0], pv, PL = [];
      if (o.log && hi / lo > 3) [[1, 2, 5], [1, 5], [1]].some(function (set) { PL = []; for (var e = Math.floor(Math.log10(lo)); Math.pow(10, e) <= hi; e++) set.forEach(function (q) { var p = +(q * Math.pow(10, e)).toPrecision(2); if (p >= lo && p <= hi) PL.push(p); }); return PL.length <= 7; }); else for (pv = Math.ceil(lo / st) * st; pv <= hi; pv += st) PL.push(pv);
      g.strokeStyle = '#18223a'; g.lineWidth = 1; g.beginPath(); PL.forEach(function (pv) { g.moveTo(x, y + Y(pv)); g.lineTo(x + w - R, y + Y(pv)); }); g.stroke();
    }
    if (o.week && K && K.w) K.w.forEach(function (b) {   // the week's candle behind its days: blue up, yellow down
      if (b.a > day1) return;
      var c = b.c >= b.o ? '#4d9bff' : '#e8c33a', x0 = x + E[b.a] + .5, x1 = x + E[b.z + 1] - .5, xm = (x0 + x1) / 2, y0 = y + Y(Math.max(b.o, b.c)), y1 = y + Y(Math.min(b.o, b.c));
      g.strokeStyle = g.fillStyle = c; g.lineWidth = 1.2; g.globalAlpha = .7; g.beginPath(); g.moveTo(xm, y + Y(b.h)); g.lineTo(xm, y0); g.moveTo(xm, y1); g.lineTo(xm, y + Y(b.l)); g.stroke();
      g.strokeRect(x0, y0, x1 - x0, Math.max(1, y1 - y0)); g.globalAlpha = .16; g.fillRect(x0, y0, x1 - x0, Math.max(1, y1 - y0)); g.globalAlpha = 1;
    });
    g.imageSmoothingEnabled = true; g.imageSmoothingQuality = 'high'; g.globalCompositeOperation = 'lighter';
    if (!o.plain) (o.small ? [[2, 4, .3], [4, 8, .2]] : [[3, 8, .3], [8, 18, .22]]).forEach(function (p) {
      var a = cv(w / p[0], h / p[0]), c = a.getContext('2d'); strokes(c, 1 / p[0], p[1], .5, p[1] * .5);
      var b = cv(w / p[0] / 2, h / p[0] / 2), d = b.getContext('2d'); d.imageSmoothingEnabled = true; d.drawImage(a, 0, 0, b.width, b.height);
      var e = cv(a.width, a.height), f = e.getContext('2d'); f.imageSmoothingEnabled = true; f.drawImage(b, 0, 0, a.width, a.height);
      var m = cv(w / 1.5, h / 1.5), u = m.getContext('2d'); u.imageSmoothingEnabled = true; u.drawImage(e, 0, 0, m.width, m.height);
      g.globalAlpha = p[2] * 1.6; g.drawImage(m, x, y, w, h);
    });
    g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
    [[0, 0, 0, h * (big ? .07 : .22), 0], [0, h, 0, h - (big ? 22 : h * .22), 0], [0, 0, 6, 0, 1], [w, 0, w - 8, 0, 1]].forEach(function (e) {   // the glow fades out before the edge
      var q = g.createLinearGradient(x + e[0], y + e[1], x + e[2], y + e[3]); q.addColorStop(0, BG); q.addColorStop(1, 'rgba(11,15,26,0)'); g.fillStyle = q; g.fillRect(x, y, w, h); });
    g.translate(x, y);
    if (VH) {   // volume under the prices
      var mv = Math.max.apply(null, S.vol.map(function (q) { return q || 0; })) || 1, vw = Math.max(1, PW / S.n * .62);
      S.vol.forEach(function (q, i) { if (!q || i > day1) return; var b = S.c[i]; g.fillStyle = b && b[3] < b[0] ? DN : UP; g.globalAlpha = .6; if (E && S.rv) vw = Math.max(1, (E[i + 1] - E[i]) * .75); g.fillRect(X(i * S.sub) - vw / 2, h - 20 - VH * .88 * q / mv, vw, VH * .88 * q / mv); }); g.globalAlpha = 1;
    }
    strokes(g, 1, o.small ? 1.3 : 1.7, .85, o.small ? .9 : 1.4);
    var at = o.at != null ? o.at : last, P = S.v[at] * k1;
    if (o.at != null) { g.strokeStyle = 'rgba(238,243,251,.35)'; g.setLineDash([3, 4]); g.beginPath(); g.moveTo(X(at), 0); g.lineTo(X(at), h - 18); g.stroke(); g.setLineDash([]); }
    if (!K || o.at != null) { g.fillStyle = '#fff'; g.strokeStyle = BG; g.lineWidth = 1.5; g.beginPath(); g.arc(X(at), Y(P), o.small ? 2.8 : 4.5, 0, 7); g.fill(); g.stroke(); }
    if (big) {
      g.font = '11px ' + (o.ff || 'sans-serif'); g.textBaseline = 'alphabetic';
      function money(p) { return '$' + p.toFixed(p >= 200 || S.per && p % 1 === 0 ? 0 : p >= 20 ? 1 : 2); }
      if (usd) {
        g.fillStyle = MU; PL.forEach(function (pv) { if (Math.abs(Y(pv) - Y(P)) > 13) g.fillText(money(pv), w - R + 6, Y(pv) + 4); });
        g.fillStyle = o.plain ? '#dbe5f5' : COL[lv(at)]; g.fillRect(w - R + 2, Y(P) - 9, R - 2, 18); g.fillStyle = !o.plain && lv(at) < 15 ? '#fff' : '#0b0f1a'; g.font = '700 11px ' + (o.ff || 'sans-serif'); g.fillText(money(P), w - R + 6, Y(P) + 4); g.font = '11px ' + (o.ff || 'sans-serif');
      }
      g.fillStyle = MU; var ld = '', far = S.n > 90, yr = S.per > 1, lx = -99;
      for (i = 0; i < S.n; i++) { var d = S.dt[i], m = yr ? d.slice(0, 4) : far ? d.slice(0, 7) : d, xx = X(i * S.sub);
        if (m === ld) continue; var first = !ld; ld = m; if (first || xx - lx < 52 || xx > w - R - 26) continue; lx = xx; g.fillText(yr ? m : far ? S.per && d.slice(5, 7) === '01' ? d.slice(0, 4) : MON[+d.slice(5, 7) - 1] : day(d), xx - (K && r === 'm' ? 16 : 0), h - 3); }
    }
    g.restore();
    return { k: K ? K.k : 'line', at: function (px) { var q = 0; if (K) { while (q < S.n - 1 && E[q + 1] <= px) q++; q *= S.sub; } else q = Math.round((px - 4) / PW * (N - 1)); return Math.max(0, Math.min(N - 1, q)); } };
  }
  function fit(c) { var r = Math.min(2, window.devicePixelRatio || 1), w = c.clientWidth, h = c.clientHeight; if (!w) return null; if (c.width !== Math.round(w * r)) c.width = Math.round(w * r); if (c.height !== Math.round(h * r)) c.height = Math.round(h * r); var g = c.getContext('2d'); g.setTransform(r, 0, 0, r, 0, 0); return [g, w, h]; }
  function name(k) { var o = null; D.groups.forEach(function (g) { g[1].forEach(function (x) { if (x[0] === k) o = x[1]; }); }); return o; }
  function dateAt(S, i) { return S.dt[Math.floor(i / S.sub)]; }
  function said(S, r, i) { return day(dateAt(S, i), 1) + ': ' + pct(move(S, i)) + ', ' + S.o[i].toFixed(1) + ' days at this price'; }
  function ohlc(S, i) { var b = S.c && S.c[Math.floor(i / S.sub)]; return b ? 'open ' + b[0].toFixed(2) + ' · high ' + b[1].toFixed(2) + ' · low ' + b[2].toFixed(2) + ' · close ' + b[3].toFixed(2) : ''; }
  function one(c, txt, id, r, frac) {   // draws one large chart and its line of text
    var F = fit(c), S = ser(cur, r); if (!F) return null;
    if (!S) { F[0].fillStyle = BG; F[0].fillRect(0, 0, F[1], F[2]); txt.textContent = 'no saved prices that far back'; return (geo[id] = null); }
    var at = hov && hov.id === id ? hov.i : null, i = at != null ? at : Math.max(1, Math.round((S.v.length - 1) * frac));
    geo[id] = chart(F[0], 0, 0, F[1], F[2], S, r, frac, { at: at, candle: mode === 'c', ff: getComputedStyle(box).fontFamily }); txt.textContent = said(S, r, i); return i;
  }
  function tag(id, k) { var t = !k ? '' : k === 'line' ? 'Daily' : k.charAt(0).toUpperCase() + k.slice(1), e = $(id); if (e.textContent !== t) e.textContent = t; e.hidden = !t; e.title = !k ? '' : k === 'line' ? '1 point = 1 day' : '1 candle = 1 ' + (k === 'weekly' ? 'week' : 'day'); }   // the daily or weekly label by a chart's name
  function big(frac) { ['m', 'y'].forEach(function (r) { one($('hl-' + r), $('hl-' + r + 't'), r, r, frac); tag('hl-' + r + 'w', geo[r] && geo[r].k); }); }
  function full(frac) {   // the full-screen view
    if (!dlg.hasAttribute('open')) return;
    var i = one($('hl-fc'), $('hl-ft'), 'f', rng, frac), S = ser(cur, rng); tag('hl-fw', geo.f && geo.f.k); if (!S || i == null) { $('hl-fo').textContent = ''; return; }
    $('hl-fo').textContent = !S.c ? 'candles need saved highs and lows, which go back about a year: line only here' : geo.f.k === 'line' ? '' : ohlc(S, i) + (geo.f.k === 'weekly' ? ' · weekly candles, daily numbers' : '');
  }
  function seg() { [].forEach.call(document.querySelectorAll('[data-hlr]'), function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-hlr') === rng); }); [].forEach.call(document.querySelectorAll('[data-hlm]'), function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-hlm') === mode); }); }
  function pick(k) { cur = k; hov = null; [].forEach.call(box.querySelectorAll('.hl-r'), function (o) { var on = o.getAttribute('data-k') === k; o.classList.toggle('on', on); o.setAttribute('aria-pressed', on); }); title(); if (k !== AT) anyGo(k); }   // a row, an arrow and the ticker box all pick for every chart
  function open(r) { stop(); if (r) rng = r; if (!dlg.hasAttribute('open')) { if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', ''); } seg(); big(1); full(1); }
  function next(d) { var L = []; D.groups.forEach(function (g) { order(g).forEach(function (x) { L.push(x[0]); }); }); stop(); pick(L[(L.indexOf(cur) + d + L.length) % L.length]); big(1); full(1); }
  function rows(frac) { [].forEach.call(box.querySelectorAll('.hl-r canvas'), function (c) { var F = fit(c); if (F) { F[0].fillStyle = BG; F[0].fillRect(0, 0, F[1], F[2]); chart(F[0], 0, 0, F[1], F[2], ser(c.getAttribute('data-k'), c.getAttribute('data-r')), c.getAttribute('data-r'), frac, { small: 1 }); } }); }
  function order(g) { return g[1].slice().sort(function (a, b) { if (g[0] === 'The market') return 0; return move(ser(b[0], 'y')) - move(ser(a[0], 'y')); }); }
  function build() {   // the rows, biggest 1-year gain on top in each group
    $('hl-rows').innerHTML = D.groups.map(function (g) {
      return '<div class="hl-g"><span>' + esc(g[0]) + '</span><i class="k">1-month heat · 1Y move</i>' + ['', ' class="w"'].map(function (w) { return '<i' + w + '>1 month, daily</i><i' + w + '>1 year, daily</i>'; }).join('') + '</div>' + order(g).map(function (x) {
        var k = x[0], M = ser(k, 'm'), Y = ser(k, 'y'), md = M && mood(M, 'm');
        return '<button type="button" class="hl-r' + (k === cur ? ' on' : '') + '" data-k="' + esc(k) + '" aria-pressed="' + (k === cur) + '"><span class="hl-n">' + esc(k) + '<small>' + esc(x[1]) + '</small></span>' +
          '<span class="hl-v">' + (md ? '<span class="hl-p" style="background:' + md[1] + '">' + md[0] + '</span>' : '') + (Y ? '<span title="1-year move">' + pct(move(Y)) + '</span>' : '<span>–</span>') + '</span>' +
          '<canvas data-k="' + esc(k) + '" data-r="m" aria-hidden="true"></canvas><canvas data-k="' + esc(k) + '" data-r="y" aria-hidden="true"></canvas>' + '</button>';
      }).join('');
    }).join('');
    [].forEach.call(box.querySelectorAll('.hl-r'), function (b) { b.onclick = function () { pick(b.getAttribute('data-k')); open(); }; });
  }
  function title() { var nm = name(cur) || (PK && PK.n && PK.n[cur]) || ''; $('hl-title').innerHTML = esc(cur) + '<small>' + esc(nm) + (nm ? ' · ' : '') + 'tap any chart for the big view</small>'; $('hl-fn').innerHTML = esc(cur) + ' <small>' + esc(nm) + '</small>'; }
  function draw() { big(1); rows(1); full(1); }
  function stop() { if (timer) clearInterval(timer); timer = null; $('hl-play').textContent = $('hl-fplay').textContent = 'Play'; }
  function play() {
    if (timer) { stop(); draw(); return; }
    var f = 0; hov = null; $('hl-play').textContent = $('hl-fplay').textContent = 'Stop';
    timer = setInterval(function () { f = Math.min(1, f + 1 / 90); if (!box.offsetWidth) { stop(); return; } if (dlg.hasAttribute('open')) full(f); else { big(f); rows(f); } if (f >= 1) stop(); }, 70);
  }
  function pal() { var p = []; for (var a = 0; a < 24; a++) for (var b = 1; b <= 9; b++) { var c = rgb(a / 23), f = b / 9; p.push([Math.round(11 + (c[0] - 11) * f), Math.round(15 + (c[1] - 15) * f), Math.round(26 + (c[2] - 26) * f)]); } [[255, 255, 255, 24], [95, 208, 138, 8], [255, 122, 112, 8]].forEach(function (c) { for (var k = 0; k < c[3]; k++) { var t = k / (c[3] - 1); p.push([Math.round(11 + (c[0] - 11) * t), Math.round(15 + (c[1] - 15) * t), Math.round(26 + (c[2] - 26) * t)]); } }); return p; }
  function paint(all, ff) {   // {w, h, f(ctx, frac)}: the picture a GIF frame shows
    var L = []; if (all) D.groups.forEach(function (g) { L.push([g[0]]); order(g).forEach(function (x) { L.push(x); }); });
    var W = all ? 520 : 640, H = 0; if (all) L.forEach(function (x) { H += x.length === 1 ? 26 : 34; }); H = all ? H + 66 : 520; H += H % 2;
    return { w: W, h: H, f: function (g, fr) {
      function t(s, x, y, z, c, b, a) { g.font = (b ? '700 ' : '') + z + 'px ' + ff; g.fillStyle = c; g.textAlign = a || 'left'; g.textBaseline = 'alphabetic'; g.fillText(s, x, y); g.textAlign = 'left'; }
      g.fillStyle = BG; g.fillRect(0, 0, W, H);
      if (!all) {
        t(cur + ' heats up the longer it stays', 16, 30, 20, '#fff', 1); t('Blue = new price. Red to yellow = it has been staying here.', 16, 49, 12, MU);
        ['m', 'y'].forEach(function (r, j) { var S = ser(cur, r), y = 74 + j * 224; t(RG[r].name, 16, y + 4, 14, '#fff', 1); if (!S) return; t(said(S, r, Math.max(1, Math.round((S.v.length - 1) * fr))), W - 16, y + 4, 12, MU, 0, 'right'); chart(g, 12, y + 12, W - 24, 190, S, r, fr, { ff: ff, candle: mode === 'c' }); });
        return;
      }
      var y = 60; t('Where price has been staying', 14, 25, 17, '#fff', 1); t('Blue = new price. Yellow = settled. To ' + day(DT[end], 1), 14, 43, 11, MU); t('1 month', 96, 58, 11, MU); t('1 year', 276, 58, 11, MU);
      L.forEach(function (x) {
        if (x.length === 1) { t(x[0], 14, y + 18, 11, MU, 1); y += 26; return; }
        t(x[0], 14, y + 21, 13, '#fff', 1); chart(g, 92, y, 172, 33, ser(x[0], 'm'), 'm', fr, { small: 1 }); chart(g, 272, y, 172, 33, ser(x[0], 'y'), 'y', fr, { small: 1 });
        var S = ser(x[0], 'y'); if (S) { var mv = move(S, Math.max(1, Math.round((S.v.length - 1) * fr))); t(pct(mv), W - 12, y + 21, 12, mv >= 0 ? '#5fd08a' : '#ff7a70', 0, 'right'); } y += 34;
      });
    } };
  }
  function gif(btn, all, own) {
    if (G) return; if (!window.nibiiGifEncode) { btn.textContent = 'GIF not available'; return; }
    stop(); draw(); var P = own || paint(all, getComputedStyle(box).fontFamily), c = document.createElement('canvas'), fr = [], n = all ? 36 : 54, i = 0, lab = btn.textContent; c.width = P.w; c.height = P.h; var g = c.getContext('2d', { willReadFrequently: true });
    G = 1; btn.disabled = true;
    function done() { G = null; btn.disabled = false; btn.textContent = lab; }
    (function step() {
      try {
        if (i < n) { P.f(g, (i + 1) / n); fr.push(g.getImageData(0, 0, P.w, P.h).data); i++; btn.textContent = 'Drawing ' + Math.round(100 * i / n) + '%'; setTimeout(step, 0); return; }
        btn.textContent = 'Making GIF…';
        setTimeout(function () {
          try {
            var b = new Blob([window.nibiiGifEncode(fr, P.w, P.h, fr.map(function (_, j) { return j === n - 1 ? 350 : all ? 16 : 11; }), pal())], { type: 'image/gif' }), a = document.createElement('a');
            a.href = URL.createObjectURL(b); a.download = (own ? own.name : all ? 'all-markets' : cur.toLowerCase()) + '-heat-' + (own ? own.day : DT[end]) + '.gif'; document.body.appendChild(a); a.click(); setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 8000);
          } finally { done(); }
        }, 30);
      } catch (e) { done(); }
    })();
  }
  // Any ticker: the usual chart (daily and weekly candles, volume) and the heat chart under it, on the same days.
  var PK = null, AS = null, AT = null, ar = 'h', ah = null, aw = true, atimer = null, ageo = null;
  function want() { return $('ha-in').value.trim().toUpperCase().replace('.', '-'); }
  function anyLoad(cb) {
    if (PK) return cb();
    $('ha-no').textContent = 'Loading prices…';
    steady('ohlc.json', { cache: 'no-cache' }).then(function (x) { if (!x.ok) throw new Error(x.status); return x.json(); }).then(function (j) { if (!j || !j.t || !j.dates) throw new Error('bad file'); PK = j; }).then(cb, function () {   // no price file: the card's own names still work, and the next try loads again
      if (D.bars[want()]) { PK = { dates: [], t: {} }; try { cb(); } finally { PK = null; } } else $('ha-no').textContent = 'The prices could not be loaded. Try again, or pick a name from the list above.'; });
  }
  function anyBars(t) { if (PK && PK.t[t]) return [PK.dates, PK.t[t], (PK.n && PK.n[t]) || name(t) || '']; if (D.bars[t]) return [DT.slice(X0), D.bars[t], name(t) || '']; return null; }
  function anySet() {   // the picked ticker's last n sessions with a price
    var B = anyBars(AT), R = RG[ar], dt = [], bs = []; B[1].forEach(function (b, i) { if (b && b[3]) { dt.push(B[0][i]); bs.push(b); } });
    AS = null; if (bs.length < 25) return;
    var n = Math.min(R.n, bs.length), px = bs.map(function (b) { return b[3]; }); AS = hlHeat(px, n, R.sub, R.mult); if (!AS) return;
    AS.dt = dt.slice(-n); AS.c = bs.slice(-n); AS.last = px[px.length - 1]; AS.rv = relVol(bs, n); AS.vol = AS.c.map(function (b) { return b[4] || 0; }); if (!AS.vol.some(Boolean)) AS.vol = null;
  }
  function anyDraw(fr) {
    if (!AT) return; var A = $('ha-a'), B = $('ha-b');
    if (!AS) { $('ha-t').textContent = AT + ': too few saved prices.'; $('ha-w').hidden = true; return; }
    $('ha-w').hidden = false; var i = ah != null ? ah : Math.max(1, Math.round((AS.v.length - 1) * fr)), F = fit(A), G2 = fit(B), ff = getComputedStyle(box).fontFamily; if (!F || !G2) return;
    ageo = chart(F[0], 0, 0, F[1], F[2], AS, ar, fr, { at: ah, candle: 1, plain: 1, week: aw, vol: 1, ff: ff }); var hk = chart(G2[0], 0, 0, G2[1], G2[2], AS, ar, fr, { at: ah, candle: 1, week: aw, ff: ff });   // the week's boxes only where daily candles have room
    tag('ha-aw', ageo && ageo.k); if (aw && AS.c) $('ha-aw').textContent = 'Daily + weekly'; tag('ha-bw', hk && hk.k); var wb = aw && AS.c && hk && hk.k === 'daily'; $('ha-bk').hidden = !wb; if (wb) $('ha-bw').textContent = 'Daily + weekly';
    var v = AS.vol && AS.vol[Math.floor(i / AS.sub)]; $('ha-t').innerHTML = '<b>' + esc(AT) + '</b> ' + esc(anyBars(AT)[2]); $('ha-o').textContent = said(AS, ar, i) + ' · ' + ohlc(AS, i) + (v ? ' · volume ' + (v / 1e6).toFixed(1) + 'M' : '');
  }
  function anyStop() { if (atimer) clearInterval(atimer); atimer = null; $('ha-play').textContent = 'Play'; }
  function anyGo(k) {   // the one ticker entry: the big chart on top, the two charts under the list and the "any dates" card all follow it
    var t = typeof k === 'string' ? k : want(); if (!t) return; $('ha-no').textContent = '';
    function go() {
      if (!anyBars(t)) { if (AT) anyDraw(1); $('ha-no').textContent = t + ' is not in the saved prices (S&P 500, Nasdaq-100, the sector funds, SPY, QQQ, RSP, GLD, TLT, IEF, UUP, DBC, BIL, DBMF).'; return; }
      AT = t; ah = null; anyStop(); $('ha-in').value = SF[t] ? '' : t; [].forEach.call(document.querySelectorAll('[data-hsk]'), function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-hsk') === t); });
      if (cur !== t) { stop(); pick(t); big(1); full(1); } anySet(); anyDraw(1); spyFollow(t);
    }
    if (D.bars[t]) go(); else anyLoad(function () { spyNames(); go(); });
  }
  function anyPaint() {
    var ff = getComputedStyle(box).fontFamily, S = AS, r = ar, t = AT, w = aw;
    return { w: 640, h: 620, name: t.toLowerCase(), day: S.dt[S.dt.length - 1], f: function (g, fr) {
      var i = Math.max(1, Math.round((S.v.length - 1) * fr)); g.fillStyle = BG; g.fillRect(0, 0, 640, 620); g.textBaseline = 'alphabetic'; g.textAlign = 'left';
      g.fillStyle = '#fff'; g.font = '700 20px ' + ff; g.fillText(t + ', ' + RG[r].name, 16, 30); g.fillStyle = MU; g.font = '12px ' + ff; g.fillText(said(S, r, i), 16, 50);
      chart(g, 12, 60, 616, 290, S, r, fr, { candle: 1, plain: 1, week: w, vol: 1, ff: ff }); chart(g, 12, 356, 616, 256, S, r, fr, { candle: 1, week: w, ff: ff });
    } };
  }
  function anyStart() {
    $('ha-go').onclick = function () { anyGo(); }; $('ha-in').onfocus = function () { spyPrices().catch(function () {}); }; [].forEach.call(document.querySelectorAll('[data-hsk]'), function (b) { b.onclick = function () { anyGo(b.getAttribute('data-hsk')); }; }); anyGo('SPY');
    [].forEach.call(document.querySelectorAll('.hl-chg'), function (b) { b.onclick = function () { box.scrollIntoView({ block: 'start' }); $('ha-in').focus({ preventScroll: true }); $('ha-in').select(); }; });
    $('ha-in').onkeydown = function (e) { if (e.key === 'Enter') anyGo(); }; $('ha-in').onchange = function () { var t = want(); if (t && t !== AT && (PK || D.bars[t]) && anyBars(t)) anyGo(); };
    [].forEach.call(document.querySelectorAll('[data-har]'), function (b) { b.onclick = function () { ar = b.getAttribute('data-har'); ah = null; anyStop(); [].forEach.call(document.querySelectorAll('[data-har]'), function (q) { q.setAttribute('aria-pressed', q === b); }); if (AT) { anySet(); anyDraw(1); } }; });
    $('ha-wk').onchange = function () { aw = this.checked; anyDraw(1); };
    $('ha-play').onclick = function () { if (!AS) return; if (atimer) { anyStop(); anyDraw(1); return; } var f = 0; ah = null; this.textContent = 'Stop'; atimer = setInterval(function () { f = Math.min(1, f + 1 / 90); if (!box.offsetWidth) { anyStop(); return; } anyDraw(f); if (f >= 1) anyStop(); }, 70); };
    $('ha-gif').onclick = function () { if (AS) { anyStop(); gif(this, 0, anyPaint()); } };
    ['ha-a', 'ha-b'].forEach(function (id) { var c = $(id); c.onpointermove = c.onpointerdown = function (e) { if (!ageo || atimer) return; ah = ageo.at(e.clientX - c.getBoundingClientRect().left); anyDraw(1); }; c.onpointerleave = function () { if (ah != null) { ah = null; anyDraw(1); } }; });
  }
  // The by-date card: SPY and QQQ from every saved day (docs/spy_history.json and qqq_history.json, written by the scan; days newer than the file come from the page),
  // any other ticker from its whole daily history (docs/daily/TICKER.json) and then the last year or so (docs/ohlc.json or the page's own bars); ten years of weeks (docs/weekly) stand in when that file is missing.
  function spyLong(j, d) {   // the whole history in days, or null when it can't be joined to the page's own days
    if (!j || !j.c || !d.length) return null; var t = new Date(j.d + 'T12:00:00Z').getTime(), by = {}, f = 0, o = [], i;
    for (i = 0; i < j.c.length; i++) { if (i) t += j.g[i - 1] * 864e5; o.push([new Date(t).toISOString().slice(0, 10), j.o[i], j.h[i], j.l[i], j.c[i], j.v[i]]); }
    d.forEach(function (b) { by[b[0]] = b[4]; }); for (i = o.length - 1; i >= 0 && !f; i--) if (by[o[i][0]]) f = by[o[i][0]] / o[i][4]; if (!f) return null;
    o = o.filter(function (r) { return r[0] < d[0][0]; }); if (Math.abs(f - 1) >= .002) o = o.map(function (r) { return [r[0], r[1] * f, r[2] * f, r[3] * f, r[4] * f, r[5] / f]; });   // a split since the file was made rescales it
    o = o.concat(d); o.full = 1; return o;
  }
  function wkOf(d) { return Math.floor((new Date(d + 'T12:00:00Z').getTime() / 864e5 + 3) / 7); }
  function spyJoin(w, d) {   // [rows, how many of them are weeks]: whole weeks up to the one the days start in, then the days
    var by = {}, f = 0, i, z, old; if (!w || !w.length || !d.length) return [d, 0];
    d.forEach(function (b) { by[b[0]] = b[4]; }); for (i = w.length - 1; i >= 0 && !f; i--) if (by[w[i][0]]) f = by[w[i][0]] / w[i][4];
    if (!f) return [d, 0]; z = wkOf(d[0][0]);   // both files hold the last year: a split or dividend only one of them knows rescales the weeks
    old = w.filter(function (r) { return wkOf(r[0]) <= z; }).map(function (r) { return Math.abs(f - 1) < .002 ? r : [r[0], r[1] * f, r[2] * f, r[3] * f, r[4] * f, r[5]]; });
    if (!old.length) return [d, 0]; i = old[old.length - 1][0]; return [old.concat(d.filter(function (b) { return b[0] > i; })), old.length];
  }
  var SF = { SPY: 'spy_history.json', QQQ: 'qqq_history.json' }, SL = {}, sk = 'SPY', SH = null, SZ = 0, SV = null, SS = {}, sr = 'sa', sm = 'l', sy = 'auto', sh = null, stimer = null, sgeo = null;
  // A picked range ('c:from:to'): days up to two years, weeks beyond; the colour scale grows with the length like the buttons' own.
  function along(x, T) { if (x <= T[0][0]) return T[0][1]; for (var i = 1; i < T.length; i++) if (x <= T[i][0]) return T[i - 1][1] + (T[i][1] - T[i - 1][1]) * (x - T[i - 1][0]) / (T[i][0] - T[i - 1][0]); return T[T.length - 1][1]; }
  function spyPick(a, z) {   // the range's key, or null when it holds too few days to draw
    var n = SH.reduce(function (s, b, i) { return s + (b[0] >= a && b[0] <= z ? i < SZ ? 5 : 1 : 0); }, 0), k = 'c:' + a + ':' + z, dy = n <= 510 && (!SZ || a >= SH[SZ][0]); if (n < (dy ? 15 : 40)) return null;   // SZ: the rows before it are weeks
    RG[k] = dy ? { day: 1, mult: along(n, [[22, .5], [64, .75], [127, 1], [253, 1.5]]), full: along(n, [[22, 6], [64, 14], [127, 25], [253, 45], [510, 70]]) } : { mult: 1.5, full: along(n / 5, [[8, 2], [100, 14], [260, 24], [520, 36], [1040, 60], [1770, 80]]) };
    return k;
  }
  function spyBars(r) {
    if (SS[r]) return SS[r];
    var own = r.charAt(0) === 'c' ? r.split(':') : null, day1 = own ? RG[r].day : r === 's1', SX = own ? SH.filter(function (b) { return b[0] <= own[2]; }) : SH, from = own ? own[1] : spyFrom(r), out = [], key = null, i;
    var lead = [];   // what came before the window sets how wide "around that level" is
    if (day1) SX.forEach(function (b, i) { if (i >= SZ) (b[0] >= from ? out : lead).push({ d: b[0], b: b.slice(1), v: SV[i], n: 1 }); });
    else SX.forEach(function (b, i) {
      var m = wkOf(b[0]), q = out[out.length - 1];
      if (m !== key) { key = m; out.push({ d: b[0], b: b.slice(1), v: SV[i], n: 1 }); } else { q.d = b[0]; q.b[1] = Math.max(q.b[1], b[2]); q.b[2] = Math.min(q.b[2], b[3]); q.b[3] = b[4]; q.v += SV[i]; q.n++; } });
    if (!day1) { lead = out.filter(function (q) { return q.d < from; }); out = out.filter(function (q) { return q.d >= from; }); }
    var px = lead.concat(out).map(function (q) { return q.b[3]; }), S = hlHeat(px, out.length, day1 ? 4 : 2, RG[r].mult);
    S.per = day1 ? 1 : 5; S.dt = out.map(function (q) { return q.d; }); S.c = out.map(function (q) { return q.b; }); S.vt = out.map(function (q) { return q.v / q.n; }); S.last = px[px.length - 1];
    S.rv = S.vt;
    return (SS[r] = S);
  }
  function spyDraw(fr) {
    var F = fit($('hs-c')); if (!F || !SH) return; var key = spyKey(), S = spyBars(key), i = sh != null ? sh : Math.max(1, Math.round((S.v.length - 1) * fr)), j = Math.min(S.n - 1, Math.floor(i / S.sub)), b = S.c[j], n = S.o[i] * S.per;
    sgeo = chart(F[0], 0, 0, F[1], F[2], S, key, fr, { at: sh, candle: sm === 'c', log: sy === 'log', ff: getComputedStyle($('hs-c')).fontFamily });
    var nm = SF[sk] ? '' : (PK && PK.n && PK.n[sk]) || name(sk) || ''; $('hs-k').textContent = sk + (nm && nm !== sk ? ' ' + nm : ''); $('hs-t').textContent = (S.per > 1 ? 'Week to ' : '') + day(S.dt[j], 1) + ': $' + b[3].toFixed(2) + ', ' + pct((b[3] / S.c[0][3] - 1) * 100) + ' since ' + day(S.dt[0], 1);
    $('hs-o').textContent = 'about ' + Math.round(n) + ' days around this price so far' + (SL[sk].nv ? '' : ' · volume ' + S.vt[j].toFixed(1) + 'x normal');
    spyView(S);
  }
  function spyView(S) {   // says what one step of the chart is: a day, a week, or (candles over many years) a month or more
    var k = sgeo.k === 'line' || sgeo.k === 'daily' ? (S.per > 1 ? 'weekly' : 'daily') : sgeo.k, u = { daily: 'day', weekly: 'week', monthly: 'month', quarterly: 'quarter', yearly: 'year' }[k];
    var h = '<b>' + k.charAt(0).toUpperCase() + k.slice(1) + ' view</b>' + (sr.charAt(0) === 'c' ? 'Your dates' : spyAll() ? 'All' : RG[sr].name) + ' · 1 ' + (sgeo.k === 'line' ? 'point' : 'candle') + ' = 1 ' + u, v = $('hs-v');
    if (v.getAttribute('data-h') !== h) { v.setAttribute('data-h', h); v.innerHTML = h; }
  }
  function spyDates() {   // the two date boxes show the range on screen
    var S = spyBars(spyKey()), a = $('hs-from'), z = $('hs-to'), own = sr.charAt(0) === 'c' ? sr.split(':') : null; a.min = z.min = SH[0][0]; a.max = z.max = SH[SH.length - 1][0];
    a.value = own ? own[1] : S.dt[0]; z.value = own ? own[2] : S.dt[S.n - 1];
  }
  function spyRange() {
    var a = $('hs-from').value, z = $('hs-to').value, no = $('hs-no'), k; if (!SH || !a || !z) return; no.textContent = '';
    if (a < SH[0][0]) a = SH[0][0]; if (z > SH[SH.length - 1][0]) z = SH[SH.length - 1][0];
    if (a >= z) { no.textContent = 'The first date has to be before the second one.'; return; }
    k = spyPick(a, z); if (!k) { no.textContent = SZ && a < SH[SZ][0] ? 'Before ' + day(SH[SZ][0], 1) + ' ' + sk + ' is saved in weeks: pick at least 8 of them.' : 'Pick at least 15 trading days (about 3 weeks).'; return; }
    sr = k; sh = null; spyStop(); spySeg(); spyDraw(1);
  }
  function spyStop() { if (stimer) clearInterval(stimer); stimer = null; $('hs-play').textContent = 'Play'; }
  function spySeg() { [].forEach.call(document.querySelectorAll('[data-hsr]'), function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-hsr') === sr); }); [].forEach.call(document.querySelectorAll('[data-hsm]'), function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-hsm') === sm); }); [].forEach.call(document.querySelectorAll('[data-hsy]'), function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-hsy') === sy); }); }
  function spyFrom(r) { var z = SH[SH.length - 1][0]; return r === 'sa' ? '' : (+z.slice(0, 4) - +r.slice(1)) + z.slice(4); }
  function spyAll() { return sr === 'sa' ? !SF[sk] : sr.charAt(0) === 's' && sr !== 's1' && spyFrom(sr) < SH[0][0]; }   // a range longer than what is saved shows all of it, on the scale for its real length
  function spyKey() { return spyAll() && spyPick(SH[0][0], SH[SH.length - 1][0]) || sr; }
  function spyNote() {   // a button never just does nothing: say why the chart is shorter than asked
    if (sr !== 'sa' && spyAll()) $('hs-no').textContent = (SZ || SF[sk] || SL[sk].full ? sk + '’s saved prices start ' + day(SH[0][0], 1) : 'Only prices since ' + day(SH[0][0], 1) + ' are saved for ' + sk + ' so far') + ', so this is all of it.';
  }
  function spyNames() { if (PK && !$('ha-list').children.length) $('ha-list').innerHTML = Object.keys(PK.t).map(function (k) { return '<option value="' + esc(k) + '">' + esc((PK.n && PK.n[k]) || '') + '</option>'; }).join(''); }
  function spyPrices() {   // docs/ohlc.json, shared with the box above
    if (PK) { spyNames(); return Promise.resolve(PK); }
    return steady('ohlc.json', { cache: 'no-cache' }).then(function (x) { if (!x.ok) throw new Error(x.status); return x.json(); }).then(function (j) { if (!j || !j.t || !j.dates) throw new Error('bad file'); PK = j; spyNames(); return j; });
  }
  function spyRows(k) {   // a promise of [[date, open, high, low, close, thousands of shares], ...], or of null for an unknown ticker
    if (!D) load();
    if (SF[k]) return steady(SF[k], { cache: 'no-cache' }).then(function (x) { if (!x.ok) throw new Error(x.status); return x.json(); }).then(function (j) {
      var z = j[j.length - 1][0]; (D.bars[k] || []).forEach(function (b, i) { if (b && b[4] && DT[X0 + i] > z) j.push([DT[X0 + i]].concat(b)); }); return j; });
    function rows(dt, bs, per) { var o = []; bs.forEach(function (b, i) { if (b && b[0] && b[3]) o.push([dt[i], b[0], b[1], b[2], b[3], b[4] ? Math.max(1, b[4] / per) : 0]); }); return o; }
    return (D.bars[k] ? Promise.resolve(rows(DT.slice(X0), D.bars[k], 1)) : spyPrices().then(function (P) { return P.t[k] ? rows(P.dates, P.t[k], 1000) : null; })).then(function (d) {
      if (!d) return d; return steady('daily/' + encodeURIComponent(k) + '.json', { cache: 'no-cache' }).then(function (x) { return x.ok ? x.json() : null; }).then(function (h) { return spyLong(h, d); }).catch(function () { return null; }).then(function (all) { if (all) return all; return steady('weekly/' + encodeURIComponent(k) + '.json', { cache: 'no-cache' }).then(function (x) { return x.ok ? x.json() : null; }).then(function (w) { var j = spyJoin(w, d); j[0].z = j[1]; return j[0]; }).catch(function () { return d; }); }); });
  }
  var spyOn = false, spyNext = null;   // the picked ticker waits here until this card is on screen
  function spyFollow(k) { if (k === sk && (SH || !spyOn)) { spyNext = null; return; } var b = $('hs-c').getBoundingClientRect(); if (spyOn && b.width && b.top < window.innerHeight + 320 && b.bottom > -320) spyLoad(k); else spyNext = k; }
  function spyLoad(k) {   // one ticker's history: read once, then kept
    var was = sk; sk = k; sh = null; spyStop(); $('hs-no').textContent = '';
    function show() {
      var own = sr.charAt(0) === 'c' ? sr.split(':') : null; SH = SL[k].h; SV = SL[k].v; SS = SL[k].s; SZ = SL[k].z;
      if (own) { sr = spyPick(own[1], own[2]) || 'sa'; if (sr === 'sa') $('hs-no').textContent = own[2] > SH[0][0] ? k + ' has too few saved prices between those dates, so this is all of it.' : k + '’s saved prices start ' + day(SH[0][0], 1) + ', too late for those dates, so this is all of it.'; }
      spyNote();
      $('hs-c').setAttribute('aria-label', k + '’s whole history, coloured by time spent at the price and thick where volume was heavy'); spySeg(); spyDraw(1); spyDates();
    }
    if (SL[k]) return show();
    SH = null; $('hs-t').textContent = 'Loading prices…'; $('hs-o').textContent = $('hs-v').innerHTML = ''; $('hs-v').removeAttribute('data-h');
    Promise.resolve(k).then(spyRows).then(function (j) {
      if (!j || j.length < 15) { if (sk === k) { spyLoad(SL[was] ? was : 'SPY'); $('hs-no').textContent = k + (j ? ' has too few saved prices yet.' : ' is not in the saved prices (S&P 500 and Nasdaq-100 stocks, and the funds on this page).'); } return; }
      var z = j.z || 0, cut = function (b) { return b.slice(1); }, wv = z && relVol(j.slice(0, z).map(cut), z), rv = relVol(j.slice(z).map(cut), j.length - z), one = function () { return 1; };   // weeks against the 50 weeks before, days against the 50 days before
      SL[k] = { h: j, v: (z ? wv || j.slice(0, z).map(one) : []).concat(rv || j.slice(z).map(one)), nv: !rv, z: z, full: j.full, s: {} }; if (sk === k) show();
    }).catch(function (e) { if (sk === k) { $('hs-t').innerHTML = esc(k) + '’s history could not be loaded. <button type="button" id="hs-again">Try again</button>'; $('hs-again').onclick = function () { spyLoad(k); }; } if (window.console) console.warn(k + ' history skipped: ' + e); });
  }
  function spyStart() {
    spyOn = true; var k0 = spyNext || AT || 'SPY'; spyNext = null; spyLoad(k0);
        [].forEach.call(document.querySelectorAll('[data-hsr]'), function (b) { b.onclick = function () { sr = b.getAttribute('data-hsr'); if (!SH) { spySeg(); return; } sh = null; $('hs-no').textContent = ''; spyStop(); spySeg(); spyDraw(1); spyDates(); spyNote(); }; });
    $('hs-from').onchange = $('hs-to').onchange = spyRange;
    [].forEach.call(document.querySelectorAll('[data-hsy]'), function (b) { b.onclick = function () { sy = b.getAttribute('data-hsy'); sh = null; spyStop(); spySeg(); spyDraw(1); }; });   // the price scale
    [].forEach.call(document.querySelectorAll('[data-hsm]'), function (b) { b.onclick = function () { sm = b.getAttribute('data-hsm'); sh = null; spyStop(); spySeg(); spyDraw(1); }; });
    $('hs-play').onclick = function () { if (!SH) return; if (stimer) { spyStop(); spyDraw(1); return; } var f = 0; sh = null; this.textContent = 'Stop'; stimer = setInterval(function () { f = Math.min(1, f + 1 / 120); if (!$('hs-c').clientWidth) { spyStop(); return; } spyDraw(f); if (f >= 1) spyStop(); }, 70); };
    var c = $('hs-c'), w0 = c.clientWidth; c.onpointermove = c.onpointerdown = function (e) { if (!sgeo || stimer) return; sh = sgeo.at(e.clientX - c.getBoundingClientRect().left); spyDraw(1); }; c.onpointerleave = function () { if (sh != null) { sh = null; spyDraw(1); } };
    window.addEventListener('resize', function () { if (c.clientWidth && c.clientWidth !== w0) { w0 = c.clientWidth; if (!stimer) spyDraw(1); } });
  }
  function spyWait() {   // like the card above: nothing is read until it is on screen
    var el = $('hs-c'), ran = false; if (!el) return;
    function run() { if (!el.clientWidth) return; if (!ran) { ran = true; spyStart(); } else if (spyNext) { var k = spyNext; spyNext = null; spyLoad(k); } }
    if ('IntersectionObserver' in window) { var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) run(); }, { rootMargin: '300px' }); io.observe(el); }
    else { run(); document.addEventListener('click', function () { setTimeout(run, 50); }); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', spyWait); else spyWait();
  function setDate(d) { var k = DT.length - 1; while (k > 300 && DT[k] > d) k--; end = k; $('hl-date').value = DT[k]; cache = {}; hov = null; stop(); build(); draw(); }
  function start() {
    load(); title(); build(); draw(); anyStart();
    $('hl-play').onclick = $('hl-fplay').onclick = play; $('hl-gif').onclick = $('hl-fgif').onclick = function () { gif(this, 0); };
    [].forEach.call(document.querySelectorAll('[data-hlr]'), function (b) { b.onclick = function () { rng = b.getAttribute('data-hlr'); hov = null; stop(); seg(); full(1); }; });
    [].forEach.call(document.querySelectorAll('[data-hlm]'), function (b) { b.onclick = function () { mode = b.getAttribute('data-hlm'); hov = null; stop(); seg(); big(1); full(1); }; });
    $('hl-prev').onclick = function () { next(-1); }; $('hl-next').onclick = function () { next(1); }; $('hl-close').onclick = function () { if (dlg.close) dlg.close(); else dlg.removeAttribute('open'); };
    dlg.addEventListener('close', function () { hov = null; stop(); draw(); }); dlg.addEventListener('keydown', function (e) { if (e.key === 'ArrowLeft') next(-1); else if (e.key === 'ArrowRight') next(1); });
    seg(); $('hl-gifall').onclick = function () { gif(this, 1); };
    $('hl-date').onchange = function () { if (this.value) setDate(this.value); }; $('hl-last').onclick = function () { setDate(DT[DT.length - 1]); };
    ['m', 'y', 'f'].forEach(function (id) { var c = $(id === 'f' ? 'hl-fc' : 'hl-' + id);
      function re() { if (id === 'f') full(1); else big(1); }
      c.onpointermove = c.onpointerdown = function (e) { if (!geo[id] || timer) return; hov = { id: id, i: geo[id].at(e.clientX - c.getBoundingClientRect().left) }; re(); };
      c.onpointerleave = function () { if (hov) { hov = null; re(); } };
      if (id !== 'f') c.onclick = function () { hov = null; open(id); }; });
    var w0 = box.clientWidth; window.addEventListener('resize', function () { if (box.clientWidth && box.clientWidth !== w0) { w0 = box.clientWidth; if (!timer) draw(); if (!atimer) anyDraw(1); } else if (!timer) full(1); });
  }
  var on = false;   // nothing is read or drawn until the card is on screen; bad data hides this card and nothing else
  function go() { if (!on && box.clientWidth) { on = true; try { start(); } catch (e) { document.getElementById('heatline').hidden = true; if (window.console) console.warn('heat charts skipped: ' + e); } } }
  if ('IntersectionObserver' in window) { var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); go(); } }, { rootMargin: '300px' }); io.observe(box); }
  else { go(); document.addEventListener('click', function () { setTimeout(go, 50); }); }
})();"""


def heatline_html(scan, path=None):
    """The Research tab's "Where price has been staying" (mtl/heatline.py; information only). '' when there is nothing to draw."""
    try:
        sys.path.insert(0, ROOT)
        from mtl import heatline
        d = heatline.build(scan, path)
        if not d:
            return ''
        js = json.dumps(d, separators=(',', ':')).replace('</', '<\\/')
        return (f'<section id="heatline"><style>{HEATLINE_CSS}</style><p class="section-label">Where price has been staying '
                '<span class="hint">the line heats up the longer price stays at a level, 1 month and 1 year. Information only, not a rule.</span></p>\n'
                '<div class="card hl" id="hl"><div class="hl-ctl" id="hl-pickrow"><button type="button" data-hsk="SPY">SPY</button><button type="button" data-hsk="QQQ">QQQ</button>'
                '<input type="text" id="ha-in" list="ha-list" placeholder="Type a ticker" aria-label="Ticker" autocomplete="off" autocapitalize="characters" spellcheck="false"><datalist id="ha-list"></datalist>'
                '<button type="button" class="go" id="ha-go">Show</button><span>One pick changes every chart below</span></div><p id="ha-no" role="status"></p>'
                '<div class="hl-ctl"><button type="button" class="go" id="hl-play">Play</button>'
                '<button type="button" id="hl-gif">Save GIF</button><button type="button" id="hl-gifall">Save GIF, all</button>'
                '<input type="date" id="hl-date" aria-label="Show it as of this date"><button type="button" id="hl-last">Latest</button></div>'
                '<p class="hl-key"><span>New price</span><i></i><span>Settled (6 days or more in 1 month, 45 in 1 year)</span><span>·</span><span><b>Thick</b> = heavy volume, <b>thin</b> = light volume</span></p>'
                '<div class="hl-t" id="hl-title"></div><div class="hl-big">'
                '<div><div class="hl-h"><b>1 month <em class="hl-vw" id="hl-mw" hidden></em></b><span id="hl-mt"></span></div><canvas id="hl-m" role="img" aria-label="1 month"></canvas></div>'
                '<div><div class="hl-h"><b>1 year <em class="hl-vw" id="hl-yw" hidden></em></b><span id="hl-yt"></span></div><canvas id="hl-y" role="img" aria-label="1 year"></canvas></div></div>'
                '<div id="hl-rows"></div>'
                '<dialog class="hl-full" id="hl-full" aria-label="Big view"><div class="hl-top hl-ctl"><b id="hl-fn"></b><button type="button" id="hl-prev" aria-label="Previous market">◀</button>'
                '<button type="button" id="hl-next" aria-label="Next market">▶</button><button type="button" id="hl-close" aria-label="Close">✕</button></div>'
                '<div class="hl-ctl"><button type="button" data-hlr="m">1M</button><button type="button" data-hlr="q">3M</button><button type="button" data-hlr="h">6M</button><button type="button" data-hlr="y">1Y</button>'
                '<button type="button" data-hlm="c">Candles</button><button type="button" data-hlm="l">Line</button>'
                '<button type="button" class="go" id="hl-fplay">Play</button><button type="button" id="hl-fgif">Save GIF</button></div>'
                '<p><em class="hl-vw" id="hl-fw" hidden></em> <span id="hl-ft"></span></p><p class="o" id="hl-fo"></p><div class="hl-w"><canvas id="hl-fc" role="img" aria-label="Price with its heat"></canvas></div>'
                '<p class="o">Hollow candle = up, filled = down. Each part of a candle is coloured by the days spent around that price so far.</p></dialog>'
                '<details><summary>How this is made</summary><ul>'
                '<li><b>Colour:</b> at each point, how many days the price had spent around that level so far. Only time already spent counts, so later prices never change it. If price leaves and comes back, the old days still count.</li>'
                '<li><b>Around that level:</b> within half of that market’s average daily move for 1 month, three quarters for 3 months, one for 6 months, and one and a half for 1 year. The average comes from the half year before the window, or from the window itself where there is no earlier price saved.</li>'
                '<li><b>Same scale for all:</b> yellow-white is 6 days or more in 1 month, 14 in 3 months, 25 in 6 months, 45 in 1 year.</li>'
                '<li><b>New price, Warming up, Settled:</b> where the last point sits on the 1-month scale: under 1.5 days, under 3.6, or more. The % is the 1-year move.</li>'
                '<li><b>Rows:</b> biggest 1-year gain on top in each group. The Boost list is the list this page shows now, also when you pick an older date.</li>'
                '<li><b>Candles:</b> in the large charts, coloured by price level: each part of a candle shows how long price had spent around that price by then. Hollow is up, filled is down. A year on a narrow screen shows weekly candles. With Weekly candles on, the two charts for one ticker also show each week as a box behind its days, blue for an up week and yellow for a down week; the heat chart leaves the boxes out where a day’s candles have no room. Highs and lows are saved for about the last year; older dates show the line.</li>'
                '<li><b>Thickness:</b> the day’s volume against the average of the 50 days before it. A thick line or a wide candle is heavy volume, a thin one is light. Busy days take more room in the candle charts, so dates are not evenly spaced. The first days of the saved year are compared with its first 50 days, and dates with no saved volume show the plain line.</li>'
                '<li><b>Prices:</b> the heat uses daily closes, straight lines between them. Funds have their dividends counted in, so their older prices sit a little lower than they traded; stocks do not. Funds go back to 2000 where they existed, QQQ and the stocks about a year.</li>'
                '<li><b>Updates:</b> by itself with each nightly scan. Settled does not say which way price goes next; that is not tested.</li>'
                '</ul></details></div>\n'
                '<div class="card hl hl-any" id="hl-any"><div class="hl-ctl hl-pick"><p id="ha-t"></p><button type="button" class="hl-chg">Change ticker</button></div><div class="hl-ctl"><button type="button" data-har="m" aria-pressed="false">1M</button><button type="button" data-har="q" aria-pressed="false">3M</button>'
                '<button type="button" data-har="h" aria-pressed="true">6M</button><button type="button" data-har="y" aria-pressed="false">1Y</button>'
                '<label><input type="checkbox" id="ha-wk" checked> Weekly candles (blue up, yellow down)</label></div>'
                ''
                '<div id="ha-w" hidden><p class="o" id="ha-o"></p><div class="hl-h"><b>Candles and volume <em class="hl-vw" id="ha-aw" hidden></em></b><span>green up, red down</span></div><canvas id="ha-a" role="img" aria-label="Daily and weekly candles with volume"></canvas>'
                '<div class="hl-h"><b>Heat <em class="hl-vw" id="ha-bw" hidden></em></b><span>blue = new price, yellow = settled<i id="ha-bk" style="font-style:normal" hidden>. Boxes = weeks: blue up, yellow down</i></span></div><canvas id="ha-b" role="img" aria-label="The same days, coloured by time spent at the price"></canvas>'
                '<div class="hl-ctl"><button type="button" class="go" id="ha-play">Play</button><button type="button" id="ha-gif">Save GIF</button></div></div></div>\n'
                f'<script type="application/json" id="hl-data">{js}</script>\n<script>{HEATLINE_JS.replace("__MATH__", HEATLINE_MATH, 1)}</script></section>\n'
                '<section id="spyall"><p class="section-label">Fire and ice for any dates <span class="hint">SPY since 1993, and QQQ and any saved stock since then or since it was listed. Information only.</span></p>'
                '<div class="card hl hl-any"><div class="hl-ctl hl-pick"><b id="hs-k">SPY</b><button type="button" class="hl-chg">Change ticker</button></div>'
                '<div class="hl-ctl"><button type="button" data-hsr="sa">All</button><button type="button" data-hsr="s20">20Y</button><button type="button" data-hsr="s10">10Y</button>'
                '<button type="button" data-hsr="s5">5Y</button><button type="button" data-hsr="s1">1Y</button><button type="button" data-hsm="l">Line</button><button type="button" data-hsm="c">Candles</button><button type="button" data-hsy="auto" aria-label="Normal price scale">Auto</button><button type="button" data-hsy="log" aria-label="Log price scale">Log</button>'
                '<button type="button" class="go" id="hs-play">Play</button></div>'
                '<div class="hl-ctl"><label>From <input type="date" id="hs-from"></label><label>to <input type="date" id="hs-to"></label></div><p id="hs-no" role="status"></p>'
                '<p class="hl-key"><span>New price</span><i></i><span>Settled</span><span>·</span><span><b>Thick</b> = heavy volume, <b>thin</b> = light volume</span></p>'
                '<p id="hs-v" role="status"></p><p id="hs-t"></p><p class="o" id="hs-o"></p><canvas id="hs-c" role="img" aria-label="The whole history, coloured by time spent at the price and thick where volume was heavy"></canvas>'
                '<details><summary>How this is made</summary><ul>'
                '<li><b>Prices:</b> SPY from January 1993 and QQQ from March 1999, without dividends counted in; QQQ’s prices before its March 2000 split are halved to match. Stocks are as traded, adjusted for splits; the other funds have their dividends counted in. Auto is a normal price scale: equal steps up are equal dollar moves. Log makes equal steps equal % moves, so old moves at low prices stay visible.</li>'
                '<li><b>Points:</b> one a week for All, 20, 10 and 5 years, one a day for 1 year. Dates you pick show days up to two years and weeks beyond. Candles are the finest that fit the screen.</li>'
                '<li><b>Thickness:</b> each day’s volume against the average of the 50 days before it, averaged over the days that share the same few pixels. The thinnest and thickest parts are the quietest and busiest stretches of the range on screen, so it shows which times were busier, not by exactly how much: touch the chart for the number. Daily candles are the exception: twice the volume is twice as wide, up to 3x. So 1995 is compared with 1995, not with today.</li>'
                '<li><b>Colour:</b> time spent around that price so far inside the range you picked. Yellow-white is about 400 trading days for All, 300 for 20 years, 180 for 10, 120 for 5 and 45 for 1 year; dates you pick use the scale for their length.</li>'
                '<li><b>Stocks:</b> any S&amp;P 500 or Nasdaq-100 stock and the funds on this page, every day since January 1993 or since they were listed. A button that asks for more than that shows all there is and says so. A company that changed its name or merged carries the history its ticker has today, and one that split off a big part or paid out a huge one-time dividend shows a sudden drop that day.</li>'
                '</ul></details></div></section>\n')
    except Exception as e:   # noqa: BLE001 - information only: a bad file must not stop the page
        print(f'  heat lines skipped: {e}', file=sys.stderr)
        return ''


DROPODDS_CSS = '''
.dropodds { padding: 16px 20px; }
.dropodds .do-head { margin: 0 0 10px; line-height: 1.5; }
.dropodds .do-tiles { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; margin: 10px 0; }
.dropodds .do-tiles.short { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.dropodds .do-tile { border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px; min-width: 0; }
.dropodds .do-tile .k { font-size: .72rem; color: var(--muted); text-transform: uppercase; letter-spacing: .05em; }
.dropodds .do-tile .v { font-size: 1.5rem; font-weight: 700; font-variant-numeric: tabular-nums; }
.dropodds .do-tile .s { font-size: .75rem; color: var(--muted); }
.dropodds .do-state { display: inline-block; font-size: .75rem; font-weight: 600; padding: 3px 10px; border-radius: 999px; }
.dropodds .do-state.on { background: rgba(236, 70, 71, .14); color: var(--down, #ec4647); }
.dropodds .do-state.wait { background: rgba(37, 125, 224, .14); color: var(--accent); }
.dropodds details { margin-top: 8px; font-size: .82rem; }
.dropodds summary { cursor: pointer; font-weight: 600; color: var(--accent); padding: 6px 0; }
.dropodds ul { margin: 6px 0 0 18px; padding: 0; }
.dropodds li { margin: 4px 0; line-height: 1.45; }
.dropodds .do-past { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
.dropodds .do-past span { border: 1px solid var(--border); border-radius: 6px; padding: 2px 7px; font-variant-numeric: tabular-nums; }
@media (max-width: 520px) { .dropodds .do-tiles.short { grid-template-columns: repeat(2, minmax(0, 1fr)); } .dropodds .do-tiles { gap: 6px; } .dropodds .do-tile { padding: 8px; } .dropodds .do-tile .v { font-size: 1.2rem; } }
'''


def dropodds_html(scan):
    """The "Odds of a 10% SPY drop" card under Today's market (mtl/dropodds.py; information only)."""
    sys.path.insert(0, ROOT)
    from mtl import dropodds as dz
    R = (scan or {}).get('dropOdds')
    if not R:
        return ''

    def day(d):
        try:
            return datetime.strptime(d, '%Y-%m-%d').strftime('%b %-d, %Y')
        except (TypeError, ValueError):
            return _e(d)

    def p(x):
        return f'{x * 100:.0f}%'
    dd, odds = R['dd'], {int(k): v for k, v in R['odds'].items()}
    where = f'SPY closed at ${R["close"]:,.2f} on {day(R["date"])}, ' + (
        'at its 52-week high' if dd >= 0 else f'{-dd * 100:.1f}% below its 52-week high of ${R["high"]:,.2f} ({day(R["highDate"])})')
    if R['armed']:
        tag = '<span class="do-state on">Counting: SPY is in a stretch where a 10% drop can start</span>'
        line = (f'{where}. A 10% drop would mean a close under ${R["high"] * 0.9:,.2f}. Since 2000 these drops have come about '
                f'{R["rate"]:.2f} times a year while SPY was in this state, at random times. The chance of at least one:')
        lead = ''
    else:
        depth = f' (it fell as far as {-R["lastDropDepth"] * 100:.1f}% below the high)' if R.get('lastDropDepth') is not None else ''
        tag = '<span class="do-state wait">Waiting: the count restarts at SPY’s next 52-week high</span>'
        line = (f'{where}. SPY already had its 10% drop on {day(R["lastDrop"])}{depth}, so the next one only counts after SPY closes '
                f'at a new 52-week high (${R["high"]:,.2f}, {R["toNewHigh"] * 100:.1f}% above this close). From that day on, the chance of '
                f'another 10% drop is:')
        lead = 'from the new high: '
    tiles = ''.join(
        f'<div class="do-tile"><div class="k">{lead}within {m} months</div><div class="v">{p(odds[m])}</div>'
        f'<div class="s">it happened {p(dz.HIST[m])} of the time</div></div>' for m, _ in dz.HORIZONS)
    def p1(x):
        return f'{x * 100:.1f}%'
    PL = R.get('plan') or None
    short_t = [(f'SPY 10% drop{"" if R["armed"] else " (from its new high)"}: within {nm}', p1(dz.poisson_days(n)),
                f'it happened {p1(dz.SHORT_HIST[n])}') for nm, n in dz.SHORT]
    if PL:
        wait_ = PL.get('since') is None
        short_t += [(f'Plan 10% fall{" (from its next high)" if wait_ else ""}: within {nm}', p1(dz.poisson_days(n, dz.PLAN_RATE)),
                     f'it happened {p1(dz.PLAN_SHORT_HIST[n])}') for nm, n in dz.SHORT]
    short = ''.join(f'<div class="do-tile"><div class="k">{_e(k)}</div><div class="v">{v}</div><div class="s">{t}</div></div>' for k, v, t in short_t)
    short = f'<div class="do-tiles short">{short}</div>'
    if PL and PL.get('since') is None:
        short += (f'<p class="do-head muted">The plan is {-PL["dd"] * 100:.0f}% below its high after a 10% fall, so its count restarts at its next '
                  'new high. Short odds come from the same steady rates (SPY 0.63 a year, the plan 3.1 a year while a new fall can start); '
                  'right at a high they ran lower (SPY 0.2% / 2.8%, the plan 2.4% / 18% for 1 week / 1 month).</p>')
    else:
        short += ('<p class="do-head muted">Short odds come from the same steady rates (SPY 0.63 a year, the plan 3.1 a year while a new fall '
                  'can start); right at a high they ran lower (SPY 0.2% / 2.8%, the plan 2.4% / 18% for 1 week / 1 month).</p>')
    near = ''
    if R.get('dist'):
        band = next((f'{lo * 100:.0f}–{hi * 100:.0f}%' for lo, hi, _ in dz.DIST if lo <= -dd < hi), '')
        near = (f'<p class="do-head"><b>From where SPY is now</b> ({-dd * 100:.1f}% below the high, a 10% drop needs a close under '
                f'${R["high"] * 0.9:,.2f}). On past days {band} below the high, that close came within '
                + ' / '.join(dz.DIST_H) + ': ' + ' / '.join(p1(x) for x in R['dist']) + '.</p>')
    fc = (f'<p class="do-head"><b>10% below today’s close</b> (under ${R["close"] * 0.9:,.2f}): since 2000 a close that low came within '
          + ', '.join(f'{nm} {p1(x)}' for nm, x in dz.FROM_CLOSE) + ' <span class="muted">(every day counted, wherever SPY stood).</span></p>')
    near += fc
    upl = ''
    U_ = R.get('up')
    if U_ and R.get('vix') is not None:
        band = f'{U_["lo"]}–{U_["hi"]}' if U_['hi'] < 999 else f'{U_["lo"]}+'
        upl = (f'<p class="do-head"><b>Big up days</b> (VIX {R["vix"]:.1f}). Since 1990, days with the VIX at {band} were followed by a +3% day '
               f'within 1 week {p1(U_["w3"])} and 1 month {p1(U_["m3"])} of the time, and by a +5% day {p1(U_["w5"])} and {p1(U_["m5"])}. '
               '<span class="muted">They bunch up in storms rather than coming at a steady rate: 80% of +3% days came within a month of a −3% day, '
               'and every +5% day had the VIX at 26 or higher the day before.</span>')
        if R.get('rally'):
            Q = R['rally']
            upl += (f' SPY set a new 52-week low on {day(Q["lowDate"])} (${Q["low"]:,.2f}); a 10% rally means a close above ${Q["target"]:,.2f} '
                    f'({Q["toTarget"] * 100:.1f}% above this close). After a new low that came within '
                    + ', '.join(f'{nm} {p(x)}' for nm, x in dz.RALLY) + ' of the time <span class="muted">(15 since 1991; 6 of them saw a lower low within 6 months).</span>')
        upl += '</p>'
    vix = ''
    if R['armed'] and R.get('vix') is not None and R.get('vix6') is not None:
        band = next(f'{lo}–{hi}' if hi < 999 else f'{lo}+' for lo, hi, x in dz.VIX6 if lo <= R['vix'] < hi)
        vix = (f'<p class="do-head muted">VIX {R["vix"]:.1f}. On near-high days with the VIX at {band}, a 10% drop followed within '
               f'6 months {p(R["vix6"])} of the time (all near-high days: {p(dz.HIST[6])}). That rests on about 11 drops, so treat it as a hint.</p>')
    if not R['armed'] and R.get('recover'):
        rec = ' · '.join(f'{m} month{"s" if m > 1 else ""} {h} of {n}' for m, h, n in R['recover'])
        med = sorted(dz.RECOVER)[len(dz.RECOVER) // 2]
        vix = (f'<p class="do-head muted">How long until that new high? The {len(dz.RECOVER)} past 10% drops took {min(dz.RECOVER)} to '
               f'{max(dz.RECOVER)} sessions (median about {med / 21:.0f} months; the bear markets 15 to 40 months). Of the past drops still short of a new high '
               f'{R["sinceDrop"]} sessions after the drop day, how many made one within: {rec}. Ten drops is a small sample.</p>')
    storm = ''
    if R.get('storm') and R.get('vix') is not None:
        W = R['storm']
        band = f'{W["lo"]}–{W["hi"]}' if W['hi'] < 999 else f'{W["lo"]}+'
        level = 'calm' if R['vix'] < 16 else 'unsettled' if R['vix'] < 20 else 'stormy' if R['vix'] < 30 else 'very stormy'
        storm = (f'<p class="do-head"><b>Storm level: {level}</b> (VIX {R["vix"]:.1f}). Since 1990, days with the VIX at {band} were followed '
                 f'within a month by a −5% day {W["day5"] * 100:.1f}% of the time and by a 10% fall {W["fall10"] * 100:.1f}% of the time '
                 '<span class="muted">(VIX under 13: 0% and 0.5%; above 40: 33% and 31%). Every −5% day since 1990 came with the VIX '
                 'already 23 or higher the day before, so the crash days come in storms; the first leg down can still start from calm.</span></p>')
    jumpy = ''
    J = R.get('jumpy')
    if J:
        band = f'under {J["hi"] * 100:.0f}%' if J['lo'] == 0 else f'{J["lo"] * 100:.0f}–{J["hi"] * 100:.0f}%' if J['hi'] < 99 else f'{J["lo"] * 100:.0f}%+'
        cash = (' <span class="muted">The plan sat out most of that month (in cash or a haven), so its swings are small now; the odds were '
                'measured while it was in stocks.</span>') if J.get('flat', 0) >= dz.JUMPY_N // 2 else ''
        jumpy = (f'<p class="do-head"><b>Plan jumpiness: {J["level"]}</b> (its daily swings over the last month, {J["vol"] * 100:.0f}% a year). '
                 f'When the plan’s swings were {band}, a 10% fall in the plan followed within a month {p(J["fall1m"])} of the time '
                 '<span class="muted">(calmest fifth, under 16%: 11%; wildest, 34%+: 35%). Stepping aside or scaling down on it cost '
                 'more than it saved in every version tested, because the wild spells carry the big gains too, so it is a heads-up only.</span>'
                 f'{cash}</p>')
    vfade = ''
    V = R.get('volFade')
    if V:
        C_ = V.get('clock') or {}
        if C_.get('since') is None:
            clock = ('The plan is still below its high after its last 10% fall, so the 2½-month clock starts at its next new high.')
        elif C_['since'] < dz.VFADE_CLOCK:
            clock = (f'The plan is {C_["since"]} sessions past its first new high after its last 10% fall; the 2½-month mark '
                     f'(the typical wait to its next 10% fall) comes in {dz.VFADE_CLOCK - C_["since"]} sessions.')
        else:
            clock = (f'The plan is {C_["since"]} sessions past its first new high after its last 10% fall, beyond the 2½-month mark '
                     '(the typical wait to its next 10% fall).')
        state = 'fading' if V['fading'] else 'normal'
        vfade = (f'<p class="do-head"><b>SPY volume: {state}</b> (its 20-day average is {V["ratio"] * 100:.0f}% of its 100-day; '
                 f'fading means under {dz.VFADE_TH * 100:.0f}%). {clock} <span class="muted">Past the 2½-month mark, the plan’s next month '
                 f'was {dz.VFADE_NEXT[0] * 100:+.1f}% (middle case) when volume was fading and {dz.VFADE_NEXT[1] * 100:+.1f}% when it wasn’t. '
                 'Getting out on it made less in every version tested, so it is a heads-up only.</span></p>')
    past = ''.join(f'<span>{y} <b class="neg">−{-x * 100:.0f}%</b></span>' for y, x in dz.PAST)
    vtab = ', '.join((f'under {hi}' if lo == 0 else f'{lo}–{hi}' if hi < 999 else f'{lo}+') + f': {p(x)}' for lo, hi, x in dz.VIX6)
    how = ('<details><summary>How this works and its limits (Poisson model)</summary><ul>'
           '<li><b>What counts:</b> the first close 10% or more below SPY’s 52-week closing high. After one, the next only counts once '
           'SPY makes a fresh 52-week high, so a long bear market is one drop, not several.</li>'
           '<li><b>Why Poisson:</b> since 2000 there were 11 drops. Counted by year they match a Poisson distribution, the math for '
           'events that arrive at a steady average rate with no memory: 17 years with none (17.7 expected), 8 with one (6.8), '
           '1 with two (1.3). The odds above are 1 − e<sup>−0.64 × years</sup>.</li>'
           f'<li><b>Checked against history:</b> from every day SPY was within 2% of its high, the model said {p(dz.poisson(3))} / '
           f'{p(dz.poisson(6))} / {p(dz.poisson(12))} within 3 / 6 / 12 months; what happened was {p(dz.HIST[3])} / {p(dz.HIST[6])} / '
           f'{p(dz.HIST[12])}. A 10% fall below that day’s own close was rarer: {p(dz.HIST_CLOSE[3])} / {p(dz.HIST_CLOSE[6])} / '
           f'{p(dz.HIST_CLOSE[12])}.</li>'
           '<li><b>Odds, not timing:</b> a steady rate means it can’t say when. It also isn’t “overdue” after a quiet stretch: '
           'near-high days 4+ years after the last drop saw one within 6 months only 8% of the time.</li>'
           f'<li><b>VIX on near-high days</b> (6 months): {vtab}. Higher fear helped a little; few drops, so weak.</li>'
           '<li><b>How far the 11 drops went</b> (worst close below the high):<div class="do-past">' + past + '</div></li>'
           '<li>Information only: the plan doesn’t read this. Research test 337 (Dec 6, 2026), SPY closes Jan 2000 to Dec 4, 2026.</li>'
           '</ul></details>')
    return (f'<style>{DROPODDS_CSS}</style><p class="section-label">Odds of a 10% SPY drop <span class="hint">Poisson model on SPY since 2000 · '
            f'information only</span></p><div class="card dropodds"><p class="do-head">{tag}</p><p class="do-head">{line}</p><div class="do-tiles">{tiles}</div>{short}{near}{vix}{storm}{upl}{jumpy}{vfade}{how}</div>')


STORY_PATH = os.path.join(ROOT, 'data', 'story_log.json')
STORY_CSS = '''
.story { padding: 18px 20px; }
.story .st-kick { font: 600 .7rem ui-monospace, Menlo, monospace; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.story h2 { font-family: "Fraunces", Georgia, serif; font-size: clamp(1.25rem, 4.6vw, 1.6rem); line-height: 1.2; margin: 6px 0 4px; text-wrap: balance; }
.story .st-tape { display: flex; flex-wrap: wrap; gap: 4px 16px; font: .82rem ui-monospace, Menlo, monospace; color: var(--ink-2); margin: 8px 0 10px; }
.story .st-chart { margin: 4px 0 6px; }
.story .st-chart svg { display: block; width: 100%; max-width: 560px; height: auto; }
.story p { color: var(--ink-2); font-size: .92rem; line-height: 1.6; margin: 10px 0; max-width: 72ch; }
.story p b { color: var(--ink); }
.story h3 { font-size: .72rem; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); margin: 16px 0 6px; font-weight: 600; }
.story ul { margin: 0; padding-left: 18px; color: var(--ink-2); font-size: .9rem; line-height: 1.6; }
.story .st-plan { background: var(--surface-2); border-left: 3px solid var(--gold); padding: 10px 14px; border-radius: 6px; font-size: .9rem; color: var(--ink-2); line-height: 1.55; }
.story .st-plan div + div { margin-top: 3px; }
.story .st-plan .st-back b { color: var(--gold); }
.story .st-copy { margin-top: 12px; font: .78rem ui-monospace, Menlo, monospace; color: var(--accent); background: transparent; border: 1px solid var(--accent); border-radius: 6px; padding: 6px 11px; cursor: pointer; }
.story .st-copied { font-size: .78rem; color: var(--muted); margin-left: 8px; }
.story textarea.st-wa { width: 100%; min-height: 12rem; margin-top: 8px; font: .8rem ui-monospace, Menlo, monospace; color: var(--ink); background: var(--surface-2); border: 1px solid var(--hairline); border-radius: 6px; padding: 8px; }
.story .st-src { font-size: .74rem; color: var(--muted); margin-top: 12px; line-height: 1.5; }
.story .st-src a { color: var(--muted); }
.story .st-arch { margin-top: 14px; border-top: 1px solid var(--hairline); padding-top: 8px; }
.story .st-arch summary { cursor: pointer; font-size: .8rem; color: var(--muted); }
.story .st-row { display: grid; grid-template-columns: 6.2rem 1fr; gap: 8px; padding: 5px 0; font-size: .84rem; color: var(--ink-2); border-top: 1px solid var(--hairline); }
.story .st-row:first-of-type { border-top: 0; }
.story .st-row .d { font: .76rem ui-monospace, Menlo, monospace; color: var(--muted); padding-top: 2px; }
.story .st-empty { color: var(--muted); font-size: .88rem; }
.story .st-movers { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 6px 18px; font-size: .86rem; color: var(--ink-2); }
.story .st-mh { font-size: .72rem; color: var(--muted); margin-bottom: 2px; }
.story .st-mv { padding: 1px 0; }
.story ul.st-heads li { margin: 3px 0; }
.story ul.st-heads a { color: var(--ink); text-decoration-color: var(--muted); text-underline-offset: 2px; }
'''


def _story_pct(x):
    return '–' if x is None else ('+' if x > 0 else '') + f'{x * 100:.1f}'.replace('-', '−') + '%'


def _story_tone(x):
    return 'muted' if not x else ('pos' if x > 0 else 'neg')


def _story_date(d, year=True):
    from datetime import date as _d
    x = _d.fromisoformat(d)
    return x.strftime('%a %b ') + str(x.day) + (x.strftime(', %Y') if year else '')


def _story_chart(part):
    """SPY's last closes with the back-in line and the stretch out of stocks (inline SVG, theme colors)."""
    spy = (part or {}).get('spy') or []
    if len(spy) < 5:
        return ''
    bi = (part or {}).get('backIn') or None
    dates = [d for d, _ in spy]
    idx = {d: i for i, d in enumerate(dates)}
    ahead = (bi or {}).get('ahead') or []
    n = len(dates) + (min(len(ahead), 4) if bi else 0)
    line = [(idx[d], v) for d, v in (bi or {}).get('line') or [] if d in idx] + [(len(dates) - 1 + i + 1, v) for i, (d, v) in enumerate(ahead[:4])]
    vals = [v for _, v in spy] + [v for _, v in line]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.08 or 1
    lo, hi = lo - pad, hi + pad
    W, H, L, R, T, B = 480, 180, 4, 52, 12, 20
    X = lambda i: L + (W - L - R) * i / max(1, n - 1)
    Y = lambda v: T + (H - T - B) * (hi - v) / (hi - lo)
    out = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="SPY closes for the last {len(spy)} sessions'
           + (', with the line it needs to close above to go back into stocks' if bi else '') + '">']
    if bi and bi.get('fired') in idx:
        x0 = X(idx[bi['fired']])
        out.append(f'<rect x="{x0:.1f}" y="0" width="{W - R - x0:.1f}" height="{H - B}" fill="var(--neg)" opacity=".08"/>')
        out.append(f'<text x="{x0 + 5:.1f}" y="{T + 12}" fill="var(--neg)" font-size="13" font-family="ui-monospace,Menlo,monospace" paint-order="stroke" stroke="var(--surface)" stroke-width="3">out of stocks</text>')
    if len(line) >= 2:
        pts = ' '.join(f'{X(i):.1f},{Y(v):.1f}' for i, v in line)
        out.append(f'<polyline points="{pts}" fill="none" stroke="var(--gold)" stroke-width="1.5" stroke-dasharray="5 4"/>')
        i_, v_ = line[-1]
        out.append(f'<text x="{X(i_):.1f}" y="{Y(v_) - 10:.1f}" fill="var(--gold)" font-size="13" text-anchor="end" font-family="ui-monospace,Menlo,monospace" paint-order="stroke" stroke="var(--surface)" stroke-width="3">back-in line</text>')
    pts = ' '.join(f'{X(i):.1f},{Y(v):.1f}' for i, (_, v) in enumerate(spy))
    out.append(f'<polyline points="{pts}" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linejoin="round"/>')
    xe, ye = X(len(spy) - 1), Y(spy[-1][1])
    out.append(f'<circle cx="{xe:.1f}" cy="{ye:.1f}" r="3.5" fill="var(--accent)"/>')
    out.append(f'<text x="{xe + 6:.1f}" y="{ye + 4:.1f}" fill="var(--ink-2)" font-size="13" font-family="ui-monospace,Menlo,monospace" paint-order="stroke" stroke="var(--surface)" stroke-width="3">{spy[-1][1]:,.2f}</text>')
    for i, anchor in ((0, 'start'), (len(spy) - 1, 'end')):
        out.append(f'<text x="{X(i):.1f}" y="{H - 3}" fill="var(--muted)" font-size="12" text-anchor="{anchor}" font-family="ui-monospace,Menlo,monospace" paint-order="stroke" stroke="var(--surface)" stroke-width="3">'
                   f'{_story_date(dates[i], False)[4:]}</text>')
    out.append('</svg>')
    return '<div class="st-chart">' + ''.join(out) + '</div>'


def _story_tape(it):
    out = []
    for x in it.get('tape') or []:
        c = f' {x["close"]:,.2f}' if x.get('close') is not None else ''
        out.append(f'<span>{_e(x["t"])}{c} <span class="{_story_tone(x.get("pct"))}">{_story_pct(x.get("pct"))}</span></span>')
    return out


def story_whatsapp(item, plan_short):
    """The WhatsApp version: bold headings with *, bullets, no tables, no links."""
    lines = ['*Market – ' + _story_date(item['date'], False) + '*', item['headline']]
    tape = item.get('tape') or []
    if tape:
        lines.append(' · '.join(f'{x["t"]}' + (f' {x["close"]:,.2f}' if x.get('close') is not None else '') + f' {_story_pct(x.get("pct"))}' for x in tape))
    lines += item.get('facts') or []
    mv = [f'{x["t"]} {_story_pct(x["pct"])}' for x in (item.get('up') or [])] + [f'{x["t"]} {_story_pct(x["pct"])}' for x in (item.get('down') or [])]
    if mv:
        lines += ['', '*Biggest S&P movers*', '• ' + ', '.join(mv)]
    if item.get('headlines'):
        lines += ['', '*Headlines*'] + ['• ' + x['src'].replace('.com', '') + ': ' + x['t'] for x in item['headlines']]
    if item.get('coming'):
        lines += ['', '*Coming up*'] + ['• ' + x for x in item['coming']]
    if plan_short:
        lines += ['', '*Plan*'] + ['• ' + x for x in plan_short]
    return '\n'.join(lines)


def _story_movers(it):
    def col(title, xs):
        if not xs:
            return ''
        return (f'<div><div class="st-mh">{title}</div>' + ''.join(
            f'<div class="st-mv"><b>{_e(x["t"])}</b> <span class="{_story_tone(x["pct"])}">{_story_pct(x["pct"])}</span>'
            f' <span class="muted">{_e(x.get("n") or "")}</span></div>' for x in xs) + '</div>')
    up, dn = col('Up most', it.get('up')), col('Down most', it.get('down'))
    return f'<h3>Biggest S&amp;P 500 movers</h3><div class="st-movers">{up}{dn}</div>' if up or dn else ''


def story_html(scan, path=None):
    """The "Today's story" card, built by scripts only (scripts/story_build.py): the newest day in full - SPY, QQQ and
    RSP, the chart with the back-in line, the S&P 500's biggest movers, the day's market headlines (linked), what's
    coming up and where the plan stands from the night's data - then the earlier days a line each."""
    sys.path.insert(0, ROOT)
    from mtl import story as st
    items = st.load(path or STORY_PATH)[:st.KEEP]
    part = (scan or {}).get('story') or {}
    plan = st.plan_lines(scan)
    head = ('<p class="section-label">Today’s market <span class="hint">what moved and what the news said, built by the '
            'scanner each weekday evening from its prices and the news feeds’ headlines · information only</span></p>')
    if not items:
        body = '<div class="card story"><p class="st-empty">Nothing yet: the first one is built after the next close.</p></div>'
        return '<!--story-->\n<style>' + STORY_CSS + '</style><section id="story">' + head + body + '</section>\n<!--/story-->'
    it = items[0]
    tape = _story_tape(it)
    h = ['<div class="card story">',
         f'<div class="st-kick">{_e(_story_date(it["date"]))}</div>',
         f'<h2>{_e(it["headline"])}</h2>',
         '<div class="st-tape">' + ''.join(tape) + '</div>' if tape else '',
         _story_chart(part)]
    if it.get('facts'):
        h.append('<p>' + ' '.join(_e(x) for x in it['facts']) + '</p>')
    h.append(_story_movers(it))
    if it.get('headlines'):
        h.append('<h3>What the news said</h3><ul class="st-heads">' + ''.join(
            f'<li><span class="muted">{_e(x["src"].replace(".com", ""))}:</span> '
            + (f'<a href="{_e(x["link"])}" target="_blank" rel="noopener">{_e(x["t"])}</a>' if x.get('link', '').startswith('http') else _e(x['t']))
            + '</li>' for x in it['headlines']) + '</ul>')
    if it.get('coming'):
        h.append('<h3>Coming up</h3><ul>' + ''.join(f'<li>{_e(x)}</li>' for x in it['coming']) + '</ul>')
    if plan:
        h.append('<h3>Where the plan stands <span class="muted" style="text-transform:none;letter-spacing:0;font-weight:400">· from '
                 + _e(_story_date((scan or {}).get('asOf') or it['date'], False)) + '’s close</span></h3><div class="st-plan">'
                 + ''.join(f'<div class="st-{k}">' + (_story_back(t) if k == 'back' else _e(t)) + '</div>' for t, k in plan) + '</div>')
    wa = story_whatsapp(it, st.plan_short(scan))
    h.append('<button type="button" class="st-copy" id="st-copy">⧉ Copy WhatsApp version</button><span class="st-copied" id="st-copied" aria-live="polite"></span>'
             f'<textarea class="st-wa" id="st-wa" readonly hidden aria-label="WhatsApp version">{_e(wa)}</textarea>')
    h.append('<div class="st-src">Numbers: the scanner’s closing prices. Headlines: picked by a fixed rule from the free news feeds '
             'saved each night (wire services and market wraps first); the words are the publishers’.</div>')
    if len(items) > 1:
        rows = []
        for x in items[1:]:
            top = (x.get('headlines') or [{}])[0]
            rows.append(f'<div class="st-row"><span class="d">{_e(_story_date(x["date"], False))}</span><span><b>{_e(x["headline"])}</b>'
                        + (f' · <span class="muted">{_e(top["src"].replace(".com", ""))}:</span> {_e(top["t"])}' if top.get('t') else '') + '</span></div>')
        h.append(f'<details class="st-arch"><summary>Earlier days ({len(items) - 1})</summary>' + ''.join(rows) + '</details>')
    h.append('</div>')
    js = '''<script>
(function () {
  var b = document.getElementById('st-copy'), t = document.getElementById('st-wa'), m = document.getElementById('st-copied');
  if (!b || !t) return;
  b.addEventListener('click', function () {
    var done = function () { m.textContent = 'Copied – paste it into WhatsApp'; };
    var show = function () { t.hidden = false; t.focus(); t.select(); m.textContent = 'Select all and copy'; };
    try { navigator.clipboard.writeText(t.value).then(done, show); } catch (e) { show(); }
  });
})();
</script>'''
    return '<!--story-->\n<style>' + STORY_CSS + '</style><section id="story">' + head + ''.join(h) + js + '</section>\n<!--/story-->'


def _story_back(t):
    """The back-in line, with its level in bold."""
    import re as _re
    return _re.sub(r'above ([\d,]+\.\d\d)', lambda m: 'above <b>' + m.group(1) + '</b>', _e(t), count=1)


EVENTS_SECTION = r'''<section id="events-find"><p class="section-label">Market events <span class="hint">search __N__ events since 2000
    and how the S&amp;P 500 moved · <a href="events.html">all events →</a></span></p>
  <div class="card evf" role="search">
    <input class="evf-q" id="ev-q" type="search" placeholder="Search events (Fed, COVID, 2008…)" aria-label="Search market events" autocomplete="off">
    <div class="evf-mv"><select id="ev-per" aria-label="Which move"><option value="day">Day</option><option value="month">1 month</option></select>
      <select id="ev-dir" aria-label="Direction"><option value="any">up/down</option><option value="up">up</option><option value="down">down</option></select>
      <span class="evf-n"><span aria-hidden="true">≥</span><input id="ev-min" type="number" inputmode="decimal" min="0" step="0.5" placeholder="0" aria-label="Moved at least this many percent"><span>%</span></span>
      <button id="ev-clear" type="button" hidden>Clear</button></div>
    <p class="evf-count" id="ev-count" aria-live="polite" hidden></p>
    <table id="ev-res" hidden><thead><tr><th>Date</th><th>Event</th><th class="n">Day</th><th class="n">1 month</th></tr></thead><tbody></tbody></table>
    <p class="evf-more" id="ev-more" hidden><a id="ev-all" href="events.html">See them all on the events page →</a></p>
  </div>
<script type="application/json" id="ev-data">__ROWS__</script>
<script>
__MATCH__
(function () {
  var $ = function (id) { return document.getElementById(id); };
  var rows = JSON.parse($('ev-data').textContent), q = $('ev-q'), per = $('ev-per'), dir = $('ev-dir'), min = $('ev-min'),
      clear = $('ev-clear'), count = $('ev-count'), table = $('ev-res'), body = table.tBodies[0], more = $('ev-more'), SHOW = __SHOW__;
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function pct(x) {
    var td = document.createElement('td');
    td.className = 'n';
    if (x === null || x === undefined) { td.textContent = '–'; td.classList.add('muted'); return td; }
    td.textContent = (x > 0 ? '+' : '') + (x * 100).toFixed(1).replace('-', '−') + '%';
    if (x) td.classList.add(x > 0 ? 'pos' : 'neg');
    return td;
  }
  function apply() {
    var f = evFilter(q, per, dir, min), on = evOn(f);
    clear.hidden = !on; count.hidden = !on; body.textContent = '';
    if (!on) { table.hidden = true; more.hidden = true; return; }
    var hits = rows.filter(function (r) { return evMatch(r[5], r[3], r[4], f); });
    count.textContent = hits.length ? 'Found ' + hits.length + ' of ' + rows.length + ' events' +
      (hits.length > SHOW ? ' · newest ' + SHOW + ' shown here' : '') : 'No events match. Try fewer words or a smaller move.';
    hits.slice(0, SHOW).forEach(function (r) {
      // built with text nodes, never innerHTML: "added by you" items are free text from the form
      var tr = document.createElement('tr'), d = document.createElement('td'), td = document.createElement('td'), p = r[0].split('-');
      var w = document.createElement('div');   // the event, cut to two lines (full text on the events page)
      w.className = 'clamp'; td.appendChild(w);
      d.className = 'd';
      var y = document.createElement('small');
      d.textContent = MON[+p[1] - 1] + ' ' + (+p[2]); y.textContent = p[0]; d.appendChild(y);
      if (r[6]) {
        var a = document.createElement('a');
        a.href = r[6]; a.target = '_blank'; a.rel = 'noopener'; a.textContent = r[1];
        w.appendChild(a);
      } else w.textContent = r[1];
      if (r[2]) {
        var t = document.createElement('span');
        t.className = 'tag'; t.textContent = r[2];
        w.appendChild(document.createTextNode(' ')); w.appendChild(t);
      }
      tr.appendChild(d); tr.appendChild(td); tr.appendChild(pct(r[3])); tr.appendChild(pct(r[4]));
      body.appendChild(tr);
    });
    table.hidden = !hits.length;
    more.hidden = hits.length <= SHOW;
    $('ev-all').textContent = 'See all ' + hits.length + ' on the events page →';
    var h = new URLSearchParams();
    if (q.value.trim()) h.set('q', q.value.trim());
    if (per.value !== 'day') h.set('per', per.value);
    if (dir.value !== 'any') h.set('dir', dir.value);
    if (min.value) h.set('min', min.value);
    $('ev-all').href = 'events.html#' + h.toString();
  }
  [q, min].forEach(function (el) { el.addEventListener('input', apply); });
  [per, dir].forEach(function (el) { el.addEventListener('change', apply); });
  clear.addEventListener('click', function () { q.value = ''; min.value = ''; dir.value = 'any'; per.value = 'day'; apply(); q.focus(); });
  apply();
})();
</script></section>
'''


def events_html(path=None, show=5):
    """The market events search: the events page's search box and move filter (same matching, mtl/events.py). It
    searches every event but lists at most `show` hits here, newest first, each cut to two lines, so the card's height
    has a fixed ceiling; the rest are a link away on the events page, with the same search filled in."""
    sys.path.insert(0, ROOT)
    from mtl import events as ev
    try:
        doc = ev.load(path) if path else ev.load()
    except (OSError, ValueError):
        return ''
    evs = sorted(doc['events'], key=lambda e: e['d'], reverse=True)
    rows = [[e['d'], e['what'], ev.tag(e), e.get('day'), e.get('month'), ev.search_text(e),
             e['link'] if (e.get('link') or '').startswith(('http://', 'https://')) else ''] for e in evs]
    # every '<' and '__' escaped, so form text can't end the script block or hit the page's __PLACEHOLDERS__
    data = json.dumps(rows, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c').replace('__', '_\\u005f')
    return (EVENTS_SECTION.replace('__N__', str(len(rows)), 1).replace('__SHOW__', str(show), 1)
            .replace('__MATCH__', ev.MATCH_JS, 1).replace('__ROWS__', data, 1))


EVR_ASSETS = (('S&P 500', 'S&amp;P 500'), ('Bonds', 'bonds'), ('Gold', 'gold'), ('Oil', 'oil'), ('Dollar', 'the dollar'))
EVR_NOTE = ('Tendencies, not forecasts: tested from 2000, calling each event only from the ones before it, these patterns '
            'were right less often than simply assuming each market keeps its recent trend. A few held up: fear spikes (VIX '
            'over 40) were followed by a higher S&amp;P 500 3 months later 7 times in 8, Fed and government rescues by a '
            'higher S&amp;P 500 a month later 9 in 10, and wars by lower oil a month later 7 in 10. The plan doesn\'t use this.')


def recent_events_html(asof=None, path=None, pats_path=None, days=92, show=10):
    """Recent events: everything on the events list from the last `days`, plus the macro signals (mtl/macro_events.py)
    from the last year, newest first, each with what usually followed its type since 2000 (data/event_patterns.json):
    how often the S&P 500, long Treasuries, gold, oil and the dollar were higher 3 months later, against any 3 months."""
    sys.path.insert(0, ROOT)
    from mtl import events as ev, event_types as et
    from scripts import event_patterns as ep
    try:
        doc = ev.load(path) if path else ev.load()
    except (OSError, ValueError):
        return ''
    pats = ep.load(pats_path) if pats_path else ep.load()
    today = date.fromisoformat(asof) if asof else date.today()
    cut, cut_sig = (today - timedelta(days=days)).isoformat(), (today - timedelta(days=365)).isoformat()
    pick = [e for e in doc['events'] if e['d'] <= today.isoformat() and et.group(e.get('type')) != 'Hindsight'
            and (e['d'] > cut or (e['src'] == ev.SIGNAL_SRC and e['d'] > cut_sig))]
    pick.sort(key=lambda e: (e['d'], e['what']), reverse=True)
    if not pick:
        return ''
    more = len(pick) - show
    base = (pats or {}).get('baseline', {})
    norm = {a: base.get(a, {}).get('63', {}).get('up') for a, _ in EVR_ASSETS}

    plain_notes = []

    def odds(c, a, lab):
        """'S&P 500 up only 40% of the time (normally 69%)' where it differs from normal by 10+ points, else None."""
        b = norm.get(a)
        if b is None or abs(c['up'] - b) < 0.10:
            return None
        lo = c['up'] < b
        txt = f"{round(c['up'] * c['n'])} of {c['n']}" if c['n'] < 10 else f"{round(c['up'] * 100)}%"
        held = '<span class="ok" title="held in both halves of 2000-2026">✓</span>' if c.get('held') else ''
        return (f'<span class="evr-c {"neg" if lo else "pos"}">{lab} {"▼" if lo else "▲"} <b>{txt}</b> '
                f'<small>vs {round(b * 100)}%</small>{held}</span>')

    def line(e):
        t = e.get('type')
        T = (pats or {}).get('types', {}).get(t)
        g = et.group(t) if t else None
        G = (pats or {}).get('groups', {}).get(g)
        src, who = (T, f"{T['n']} past {html.escape(t)} events") if T and T['assets']['S&P 500']['quarter'] else \
            (G, f"{G['n']} past {et.GROUP_SHORT[g]}") if G and G['assets']['S&P 500']['quarter'] else (None, '')
        if not src:
            return 'Too few past events of this type to say what usually followed.'
        notes = [x for x in (odds(src['assets'][a]['quarter'], a, lab) for a, lab in EVR_ASSETS
                             if (src['assets'].get(a) or {}).get('quarter')) if x]
        sp = src['assets'].get('S&P 500', {}).get('quarter')
        if sp and norm.get('S&P 500') is not None:
            plain_notes.append((e, who, sp['up'] - norm['S&P 500'], sp))
        if not notes:
            return f'After the {who}, nothing moved differently from normal 3 months later.'
        return f'After the {who}, higher 3 months later:<span class="evr-cs">' + ''.join(notes) + '</span>'

    rows = []
    for e in pick[:show]:
        d = date.fromisoformat(e['d'])
        when = d.strftime('%b %-d') + ('' if d.year == today.year else d.strftime(" '%y"))
        t = e.get('type') or ''
        tag = '' if not t or e['what'].startswith(t) else f'<span class="tag">{html.escape(t)}</span>'   # a signal names itself
        rows.append(f'<div class="evr-row"><div class="evr-h"><span class="when">{when}</span>'
                    f'<span class="evr-t">{html.escape(e["what"])}</span>{tag}</div>'
                    f'<div class="evr-o">{line(e)}</div></div>')
    nm = ' · '.join(f"{lab} {round(norm[a] * 100)}%" for a, lab in EVR_ASSETS if norm.get(a) is not None)
    plain = ''
    recent = [x for x in plain_notes if x[0]['d'] > (today - timedelta(days=31)).isoformat()] or plain_notes[:1]
    if recent:
        e0, who0, d0, sp0 = recent[0]
        weak = sum(1 for x in recent if x[2] <= -0.10)
        strong = sum(1 for x in recent if x[2] >= 0.10)
        how = (f'less often than usual ({round(sp0["up"] * 100)}% of the time, against {round(norm["S&P 500"] * 100)}% normally)' if d0 <= -0.10
               else f'more often than usual ({round(sp0["up"] * 100)}% of the time, against {round(norm["S&P 500"] * 100)}% normally)' if d0 >= 0.10
               else 'about as often as usual')
        n_ = len(recent)
        same = weak if d0 <= -0.10 else strong if d0 >= 0.10 else n_ - weak - strong
        lean = ('' if n_ < 2 else (' Both news items of the last month have that same record.' if n_ == 2 else
                f' All {n_} news items of the last month have that same record.') if same == n_ else
                f' Of the {n_} news items in the last month, {weak} usually came before weaker stocks than normal and {strong} before stronger.')
        plain = (f'<div class="plain"><b>In plain words:</b> the latest news is “{html.escape(e0["what"])}”. After the {who0}, '
                 f'stocks (the S&amp;P 500) were higher 3 months later {how}.{lean} These are tendencies, not forecasts, and the '
                 'plan does not trade on them.</div>')
    head = (f'<p class="evr-norm">Under each event: how often each market was higher 3 months after past events of the same '
            f'kind, against how often it is normally (any 3 months since 2000: {nm}). Shown only where the two differ by 10 '
            f'points or more: <b class="pos">▲</b> more often, <b class="neg">▼</b> less often; ✓ = held in both halves of 2000–2026.</p>' if nm else '<p class="evr-norm">What usually followed each type is not built yet.</p>')
    tail = f'<p class="evr-note">{len(pick) - show} more on the <a href="events.html">events page</a>. {EVR_NOTE}</p>' if more > 0 \
        else f'<p class="evr-note">{EVR_NOTE}</p>'
    return ('<section id="events-recent"><p class="section-label">Recent events <span class="hint">the last 3 months and this '
            'year\'s macro signals · what usually followed each · <a href="events.html">all events →</a></span></p>\n'
            f'  <div class="card evr">{plain}{head}{"".join(rows)}{tail}</div></section>\n')


DOMINOES_PATH = os.path.join(ROOT, 'data', 'dominoes.json')


def expect_html(E):
    """The dominoes card's "what to expect" table (mtl/dominoes.expect): what followed past days with the same number of
    dominoes down and the S&P about as far from its high, at 1, 3 and 6 months, with the comparisons under it."""
    if not E or not E.get('same'):
        return ''
    S, A, O = E['same'], E.get('all') or {}, E.get('other') or {}
    sg = lambda x: '–' if x is None else '0.0%' if round(x * 100, 1) == 0 else f"{x * 100:+.1f}%".replace('-', '−')
    pc = lambda x: '–' if x is None else f"{round(x * 100)}%"
    cells = lambda f: ''.join(f'<td>{f(S[h]) if S.get(h) else "–"}</td>' for h in ('1', '3', '6'))
    rows = [('S&amp;P typical move', lambda c: sg(c['med'])),
            ('8 in 10 ended between', lambda c: f"{sg(c['p10'])} and {sg(c['p90'])}"),
            ('S&amp;P higher', lambda c: pc(c['up'])),
            ('A 5% dip on the way', lambda c: pc(c['fall5'])),
            ('A 10%+ fall on the way', lambda c: pc(c['fall10'])),
            ('Bonds / gold typical', lambda c: f"{sg(c.get('bonds'))} / {sg(c.get('gold'))}")]
    body = ''.join(f'<tr><td>{lab}</td>{cells(f)}</tr>' for lab, f in rows)
    cnt = '4 or more' if E['count'] >= 4 else str(E['count'])
    lo, hi = abs(E['lo']) * 100, abs(E['hi']) * 100
    where = f"within {lo:.0f}% of its high" if hi < 0.05 else f"{hi:.0f}–{lo:.0f}% under its high"
    f10 = lambda X: ' / '.join(pc((X.get(h) or {}).get('fall10')) for h in ('1', '3', '6'))
    other = 'with 3 or more dominoes down' if E.get('otherLabel') == '3+' else 'with 0–2 down'
    cmp_ = (f"A 10%+ fall on the way at 1 / 3 / 6 months: days like this {f10(S)}; any day this close to the high "
            f"{f10(A)}" + (f"; {other} {f10(O)}" if O else '') + '.')
    return (f'<p class="sub"><b>What to expect</b>: what followed past days like this ({cnt} dominoes down, S&amp;P {where}): '
            f'{S["days"]:,} days since 1988, in {S["stretches"]} separate stretches.</p>'
            f'<table class="exp"><thead><tr><th></th><th>1 month</th><th>3 months</th><th>6 months</th></tr></thead><tbody>{body}</tbody></table>'
            f'<p class="sub">{cmp_} History, not a promise.</p>')


def dominoes_html(asof=None, path=None):
    """The dominoes card (data/dominoes.json, mtl/dominoes.py): which of the eight are down now, how deep past falls went
    by dominoes down on the day the S&P first closed 5% under its top, and the closest past times with what followed.
    On the scanner page and docs/stress.html."""
    try:
        with open(path or DOMINOES_PATH) as fh:
            D = json.load(fh)
    except (OSError, ValueError):
        return ''
    if not D.get('dominoes'):
        return ''
    sg = lambda x, d=1: f"{0:.{d}f}%" if round(x * 100, d) == 0 else f"{x * 100:+.{d}f}%".replace('-', '−')
    mo = lambda d: date.fromisoformat(d).strftime('%b %Y')

    def chip(x):
        v, how = x.get('value'), x['how']
        if v is None:
            val, ln = '–', ''
        elif how == 'off':
            val, ln = sg(v), f"line −{round(x['line'] * 100)}%"
        elif how == 'fed':
            val, ln = f"{v:+.2f} pt in a year".replace('-', '−'), 'line +1 pt'
        elif how == 'curve':
            val, ln = f"lowest {v:+.2f} in the last year".replace('-', '−'), 'line: under 0'
        else:
            val, ln = f"{sg(v, 0)} in a year", f"line +{round(x['line'] * 100)}%"
        name = {'fed': 'Fed rate', 'curve': 'Yield curve', 'oil': 'Oil'}.get(how, x['label'])   # the reading, not the domino
        return (f'<span class="chip{" on" if x["on"] else ""}" title="{html.escape(ln)}">{html.escape(name)} {val}'
                f'{" <small>(" + html.escape(ln) + ")</small>" if x["on"] else ""}</span>')

    when = date.fromisoformat(D['asOf']).strftime('%b %-d')
    stale = f' <span class="neg">(last good reading; the scan is from {asof})</span>' if asof and D['asOf'] < \
        (date.fromisoformat(asof) - timedelta(days=4)).isoformat() else ''
    infl = f" · inflation {D['infl'] * 100:.1f}%" if D.get('infl') is not None else ''
    head = (f'<p class="dom-now"><b>{D["count"]} of 8 dominoes down</b> · S&amp;P 500 {abs(D["spxOff"]) * 100:.1f}% under its '
            f'1-year high{infl} · as of {when}{stale}</p><div class="dom-chips">{"".join(chip(x) for x in D["dominoes"])}</div>')
    exp = expect_html(D.get('expect'))
    cnt = D['count']
    rows = ''.join(f'<tr class="{"now" if (r["dominoes"] == str(cnt) or (r["dominoes"] == "4+" and cnt >= 4)) else ""}">'
                   f'<td>{r["dominoes"]}</td><td>{r["falls"]}</td><td>{r["to10"]}</td><td>{r["to20"]}</td><td>{r["to30"]}</td></tr>'
                   for r in D.get('table', []))
    lo, hi = D.get('split', {}).get('low', {}), D.get('split', {}).get('high', {})
    table = (f'<p class="sub">If the S&amp;P closes 5% under its high: how far the fall went, by dominoes down that day '
             f'({D.get("falls", 0)} falls since {D["since"][:4] if D.get("since") else "1988"}). With 0–2 down, '
             f'{lo.get("deep", 0)} of {lo.get("falls", 0)} reached −20%; with 3 or more, {hi.get("deep", 0)} of {hi.get("falls", 0)} did.</p>'
             f'<table><thead><tr><th>Dominoes down</th><th>Falls</th><th>to −10%</th><th>to −20%</th><th>to −30%</th></tr></thead>'
             f'<tbody>{rows}</tbody></table>') if rows else ''
    names = {x['key']: x['label'] for x in D['dominoes']}
    ms = []
    for m in D.get('matches', []):
        nx = m['next']
        b = lambda x: '–' if x is None else f'<b class="{"pos" if round(x * 100) > 0 else "neg" if round(x * 100) < 0 else ""}">{sg(x, 0)}</b>'
        then = ('Happening then: ' + html.escape(' · '.join(m['then'])) + '. ') if m.get('then') else ''
        ms.append(f'<div class="m"><span class="when">{mo(m["d"])}</span><span class="what">dominoes down: '
                  f'{html.escape(", ".join(names.get(k, k) for k in m["on"]) or "none")} · inflation '
                  f'{"–" if m.get("infl") is None else format(m["infl"] * 100, ".1f") + "%"} · S&amp;P '
                  f'{abs(m["spxOff"]) * 100:.1f}% under its high</span>'
                  f'<div class="what">{then}</div>'
                  f'<div class="next">Next 6 months, the S&amp;P\'s worst: {b(nx.get("fall6"))}. After 6 / 12 months: '
                  f'S&amp;P {b(nx.get("spx6"))} / {b(nx.get("spx12"))} · bonds {b(nx.get("bonds6"))} / {b(nx.get("bonds12"))} · '
                  f'gold {b(nx.get("gold6"))} / {b(nx.get("gold12"))}</div></div>')
    deep = sum(1 for m in D.get('matches', []) if (m['next'].get('fall6') or 0) <= -0.10)
    past = (f'<p class="sub">Past times like now: the closest days on the same dominoes, inflation above or below 3% and the '
            f'S&amp;P\'s distance from its high (one per six months). {deep} of {len(ms)} fell 10% or more within six months'
            + (f" (any six months since 1988: {round(D['normal10'] * 100)}%)" if D.get('normal10') is not None else '') + '.</p>'
            + ''.join(ms)) if ms else ''
    T = D.get('test')
    test = (f"Tested from {T['since'][:4]} ({T['n']} month-ends, each matched only with earlier days), these matches ranked the "
            f"months before a 10%+ fall no better than a coin flip ({round(T['auc'] * 100)}%, where 50% is chance) and "
            f"scored {'worse' if T['brier'] > T['brierNormal'] else 'no better'} than the normal rate; the domino count "
            f"alone did better ({round(T['aucCount'] * 100)}%). ") if T else ''
    note = (f'<p class="note">History, not a forecast. {test}Acting on the dominoes cost the plan: stepping out of stocks on '
            'them made 20–26% a year from 2000 against the plan\'s 45.8% (research, Oct 2026). Information only: the plan '
            'doesn\'t use this.</p>')
    return ('<section id="dominoes"><p class="section-label">Dominoes <span class="hint">what had fallen before past S&amp;P '
            'falls · past times like now · information only</span></p>\n'
            f'  <div class="card dom">{head}{exp}{table}{past}{note}</div></section>\n')


ISSUES_PATH = os.path.join(ROOT, 'docs', 'issues.html')
ISSUES_SHOW = 5   # the scanner page lists this many; the rest are on docs/issues.html


def issue_rows(scan, entries=None, today=None):
    """[(date, text)]: every data problem and failed run in the issues log (mtl/health.py) from the last 14 days,
    newest first, plus a stale side scan or track record."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    sys.path.insert(0, ROOT)
    from mtl import health
    if entries is None:
        try:
            entries = health.load()
        except ValueError:
            entries = [dict(d=scan.get('asOf') or '', src='run', at='', text='The issues log (data/issues_log.json) is damaged and could not be read.')]
    today = today or datetime.now(ZoneInfo('America/New_York')).date()
    rows = [(e['d'], f"Fixed {e['fixedOn']}: {e['fixed']}. Logged: {e['text']}" if e.get('fixed') else e['text'])
            for e in health.recent(entries, today)]   # a fixed issue stays listed for its 14 days, marked as fixed
    try:
        with open(IGNITION_PATH) as f:
            ig = json.load(f).get('asOf')
    except (OSError, ValueError):
        ig = None
    if scan.get('asOf') and (ig is None or ig < scan['asOf']):
        rows.insert(0, (scan['asOf'], f"The Next big thing scan is from {ig or 'no date'}, not {scan['asOf']}: tonight's scan failed or was skipped (it never affects the plan)."))
    if not scan.get('track'):
        rows.insert(0, (scan.get('asOf') or '', 'The point-in-time track record (data/track_record.json) is missing, so the growth chart shows the replay on today\'s index members, which flatters every year.'))
    return rows


def stress_html(scan, events_path=None):
    """The market stress card at the top of the page (information only, mtl/stress.py): where the S&P 500 sits against
    its highs with the drop study's warning signs, how many of 12 asset classes made a sharp move, and the
    trigger types in the last three weeks of news with how deep past drops they set off went. '' when the scan has none."""
    S_ = ((scan.get('plan') or {}).get('auto') or {}).get('stress')
    if not S_ or not S_.get('warn'):
        return ''
    sys.path.insert(0, ROOT)
    from mtl import stress as st
    W, D = S_['warn'], S_.get('dominoes') or {}

    def sign(on, txt):
        return f'<span class="st-sign {"on" if on else "off"}"><i>{"●" if on else "○"}</i>{txt}</span>'
    off = W['offHigh']
    if W.get('mode') == 'drop':
        g = W['signs']
        hit, of = W['odds']
        idx = (f'<b>In a {abs(W["drop"]) * 100:.1f}% drop</b> from its {_e(W["peak"])} high ({_p(off, 1)} from the 52-week high). '
               f'Signs it goes on to 10%: {sign(g["below200"], "under its 200-day average")}'
               f'{sign(g["credit"], "junk bonds 2%+ behind Treasuries this month")}{sign(g["fast"], "fell 5% within 5 sessions")}'
               f'<br>{W["n"]} of 3 on. Of the 99 drops since 2000, {hit} of {of} with {"2 or 3" if W["n"] >= 2 else "0 or 1"} of these on went on to 10% or more.')
    elif W.get('mode') == 'calm':
        g, v = W['signs'], W.get('vals') or {}
        idx = (f'<b>Near its high</b> ({_p(off, 1)} from the 52-week high). Narrow-market signs: '
               f'{sign(g["small"], "small caps lagging (" + _p(v.get("small"), 1) + " vs the index, 3 months)")}'
               f'{sign(g["ew"], "equal-weight index lagging (" + _p(v.get("ew"), 1) + ")")}'
               f'{sign(g["cg"], "copper lagging gold (" + _p(v.get("cg"), 1) + ")")}'
               f'<br>{W["n"]} of 3 on. Since 2013, a 5% fall followed within a month after {W["odds"] * 100:.1f}% of calm days with '
               f'{W["n"]} on, against {W["base"] * 100:.1f}% for all calm days.')
    else:
        idx = (f'<b>{abs(off) * 100:.1f}% under its 52-week high</b>, not yet in a 5% drop from its recent high: the drop study\'s '
               'warning signs apply near the high or once a 5% drop is under way.')
    bars = ''
    h = S_.get('hist') or []
    if h:
        w, ht, mx = 180, 28, max(4, max(n for _, n in h))
        bw = w / len(h)
        bars = (f'<svg width="{w}" height="{ht + 12}" viewBox="0 0 {w} {ht + 12}" role="img" aria-label="Sharp movers each day, last {len(h)} sessions">'
                + ''.join(f'<rect x="{i * bw:.1f}" y="{ht - n / mx * ht:.1f}" width="{max(1, bw - 1):.1f}" height="{max(0.5, n / mx * ht):.1f}" '
                          f'fill="{"var(--neg)" if n >= 3 else "var(--muted)"}"><title>{_e(d)}: {n}</title></rect>' for i, (d, n) in enumerate(h))
                + f'<text x="0" y="{ht + 11}" font-size="9" fill="var(--muted)">last {len(h)} sessions</text></svg>')
    mv = ' · '.join(f'{_e(m[0])} {_p(m[2], 1)}' for m in D.get('moves') or [])
    dom = (f'<b>{D.get("n", 0)} of {D.get("of", 12)}</b> asset classes made a sharp 5-day move (over twice their normal size)'
           + (f': {mv}.' if mv else '.') + bars +
           '<p class="st-note">Stocks, long and medium Treasuries, gold, oil, copper, the dollar and 5 major currencies. Since 2004, 3 or more '
           'moved together on 7% of days: a further 5% fall followed within a month 23% of the time (16% normally), but the month ahead '
           'averaged +1.2% (+0.8% normally). Big swings both ways, often near a bottom.</p>')
    try:
        from mtl import events as ev
        evs = (ev.load(events_path) if events_path else ev.load())['events']
    except (OSError, ValueError, KeyError):
        evs = []
    fams = st.news_context(evs, S_['asOf'])
    if fams:
        news = ''.join(f'<div><b>{_e(f)} news:</b> {_e("; ".join(x))}.<br><span class="muted">Past 5%+ drops set off by this kind of news: '
                       f'{n}, median {_p(md, 1)}, back to the old high in a median {sess} sessions.</span></div>'
                       for f, x, n, md, sess in fams)
    else:
        news = 'No credit, tightening, war, tariff or oil news on the events list in the last 3 weeks.'
    return ('<section id="stress"><p class="section-label">Market stress <span class="hint">information only · close of '
            f'{_e(S_["asOf"])} · the plan does not trade on this</span></p>\n'
            '  <div class="card stress">'
            f'<div class="st-row"><div class="st-k">S&amp;P 500</div><div class="st-v">{idx}</div></div>'
            f'<div class="st-row"><div class="st-k">Sharp moves</div><div class="st-v">{dom}</div></div>'
            f'<div class="st-row"><div class="st-k">News, 3 weeks</div><div class="st-v">{news}</div></div>'
            '<p class="st-note">From the study of all 99 drops of 5% or more since 2000. Tested as trading rules, these signs lost money '
            '(the plan\'s own exits already act on the drops that matter), so they are here as context only.</p>'
            '</div></section>\n')


def crowding_html(scan):
    """The speculator crowding gauge (information only, mtl/crowding.py): each market's speculator net long share of
    open futures contracts, placed in its own 3-year range, from the CFTC's weekly report. A plain summary first, a
    short-to-long bar per market, what crowding has meant, and the market-by-market history folded away.
    '' when the scan has none."""
    G = ((scan.get('plan') or {}).get('auto') or {}).get('crowding')
    if not G or not G.get('rows'):
        return ''
    cr = G['crowded']

    def spark(h):
        h = h[-26:]
        if len(h) < 2:
            return ''
        w, ht = 90, 22
        pts = ' '.join(f'{i * w / (len(h) - 1):.1f},{ht - 2 - x[1] * (ht - 4):.1f}' for i, x in enumerate(h))
        return (f'<svg width="{w}" height="{ht}" viewBox="0 0 {w} {ht}" aria-hidden="true">'
                f'<line x1="0" x2="{w}" y1="{ht - 2 - 0.9 * (ht - 4):.1f}" y2="{ht - 2 - 0.9 * (ht - 4):.1f}" stroke="var(--grid)" stroke-dasharray="2 2"/>'
                f'<line x1="0" x2="{w}" y1="{ht - 2 - 0.1 * (ht - 4):.1f}" y2="{ht - 2 - 0.1 * (ht - 4):.1f}" stroke="var(--grid)" stroke-dasharray="2 2"/>'
                f'<polyline points="{pts}" fill="none" stroke="var(--accent)" stroke-width="1.5"/></svg>')

    def label(v):
        return (('Crowded long', 'sell') if v >= cr else ('Crowded short', 'buy') if v <= 1 - cr
                else ('Leaning long', '') if v >= 0.7 else ('Leaning short', '') if v <= 0.3 else ('Mid-range', ''))

    def bar(v):
        col = 'var(--neg)' if v >= cr else 'var(--accent)' if v <= 1 - cr else 'var(--muted)'
        return (f'<span class="cw-bar" title="{v * 100:.0f}% of its 3-year range"><span class="cw-zone l"></span><span class="cw-zone r"></span>'
                f'<span class="cw-dot" style="left:{max(0, min(1, v)) * 100:.0f}%;background:{col}"></span></span>')

    def move(r):
        if r.get('prev') is None:
            return ''
        d = round((r['pct'] - r['prev']) * 100)
        return '' if d == 0 else f' <span class="cw-mv">{"▲" if d > 0 else "▼"}{abs(d)}</span>'

    def cell(r):
        txt, tag = label(r['pct'])
        lab = f'<span class="tag {tag}">{txt}</span>' if tag else f'<span class="cw-lab">{txt}</span>'
        return f'{bar(r["pct"])}<div class="cw-read">{lab} <b>{r["pct"] * 100:.0f}%</b>{move(r)}</div>'
    rows = ''.join(
        f'<tr><td class="l"><b>{_e(r["name"])}</b></td><td class="l cw-cell">{cell(r)}</td>'
        f'<td class="num hide-sm {_tone(r["net"])}">{_p(r["net"], 0)}</td>'
        f'<td class="hide-sm">{spark(r.get("hist") or [])}</td></tr>'
        for r in G['rows'])
    summary = crowding_plain(G['rows'])
    pct = round((1 - cr) * 100)
    return ('<section id="crowding"><p class="section-label">Speculator crowding <span class="hint">information only · '
            f'CFTC futures positions as of {_e(G.get("asOf"))} (published the Friday after)</span></p>'
            f'<div class="plain"><b>In plain words:</b> {summary}</div>'
            '<div class="tablebox"><table class="cw"><thead><tr><th class="l">Market</th>'
            '<th class="l cw-cell"><span class="cw-ends"><span>more short</span><span>more long</span></span></th>'
            '<th class="hide-sm" title="Speculators\u2019 long contracts minus short contracts, as a share of all open contracts">Net long</th>'
            '<th class="hide-sm">Last 26 weeks</th>'
            f'</tr></thead><tbody>{rows}</tbody></table></div>'
            '<p class="note">Where hedge funds and other speculators sit in each futures market, against their own last 3 years: '
            f'0% = the most short they have been, 100% = the most long. The shaded ends are the top and bottom {pct}%, '
            '<b>crowded</b>. ▲▼ = change since the week before.</p>'
            '<ul class="cw-meant"><li><b>Crowded long has not been a reliable sell warning.</b> Since 2000 a 10%+ fall within 2 months '
            'followed more often than usual only in silver (33% of crowded weeks, 24% normally) and S&amp;P 500 futures (28% against '
            '11%, few cases), not in gold, copper, oil or Nasdaq-100 futures. It also missed the May–June 2006 metals crash.</li>'
            '<li><b>Crowded short in stock futures has been a good sign for stocks.</b> The S&amp;P 500 was higher 3 months later '
            '79% of the time (+5.1% on average, against +2.4% normally).</li>'
            '<li><b>Neither works as a trading rule:</b> tested on the plan, stepping out when crowded long or into the index when '
            'crowded short both did worse. A heads-up on positioning, not a timing signal; it changes nothing the plan does.</li></ul>'
            + crowding_history_html(G) + '</section>\n')


CROWD_PLAIN = {'Nasdaq-100 futures': 'the Nasdaq-100', 'S&P 500 futures': 'the S&P 500', '10-yr Treasury': '10-year Treasury bonds',
               '30-yr Treasury': '30-year Treasury bonds', 'Crude oil': 'oil'}


def crowding_plain(rows):
    """The crowding gauge in a few plain sentences: who is betting heavily which way, and what that has meant before."""
    hot = [r for r in rows if r.get('flag')]
    if not hot:
        return ('Big traders (hedge funds and other speculators) are not making any unusually one-sided bets in these '
                f'{len(rows)} markets right now. Nothing to watch here.')
    out = []
    for r in hot:
        what = CROWD_PLAIN.get(r['name'], r['name'].lower())
        up = r['flag'] == 'long'
        stock = r['name'] in ('S&P 500 futures', 'Nasdaq-100 futures')
        lead = (f'Big traders are betting heavily on {_e(what)} going {"up" if up else "down"}: more than at almost any time in '
                f'the last 3 years ({r["pct"] * 100:.0f}% of their 3-year range).')
        if stock and up:
            past = 'In the past that was not a reliable warning of a fall.'
        elif stock:
            past = 'In the past stocks usually rose afterwards: the S&amp;P 500 was higher 3 months later 79% of the time.'
        elif r['name'] == 'Silver' and up:
            past = 'After past weeks like this silver fell 10%+ within 2 months a third of the time (a quarter of the time normally).'
        else:
            past = 'No reliable pattern followed this in the past.'
        out.append(f'{lead} {past}')
    rest = len(rows) - len(hot)
    tail = f' The other {rest} markets look normal.' if rest else ''
    return ' '.join(out) + tail + ' The plan does not act on this.'


NEWS_FWD_PATH = os.path.join(ROOT, 'data', 'news_forward.json')
SRSI_CSS = """.srsi .grid { display: grid; grid-template-columns: minmax(130px, 210px) 1fr 122px; gap: 5px 12px; align-items: center; font-size: 0.82rem; }
.srsi .snm { line-height: 1.25; white-space: normal; overflow-wrap: anywhere; }
.srsi .trk { position: relative; height: 16px; border-radius: 8px; background: linear-gradient(90deg,
  color-mix(in srgb, var(--pos) 22%, transparent) 0 30%, var(--surface-2) 30% 70%, color-mix(in srgb, var(--neg) 22%, transparent) 70% 100%); }
.srsi .trk .mid { position: absolute; left: 50%; top: 2px; bottom: 2px; width: 1px; background: var(--hairline); }
.srsi .trk .was { position: absolute; top: 4px; width: 8px; height: 8px; margin-left: -4px; border-radius: 50%; background: var(--muted); opacity: .7; }
.srsi .trk .mv { position: absolute; top: 7px; height: 2px; background: var(--muted); opacity: .6; }
.srsi .trk .now { position: absolute; top: 1px; width: 14px; height: 14px; margin-left: -7px; border-radius: 50%; border: 2px solid var(--surface); }
.srsi .v { text-align: right; } .srsi .v small { color: var(--muted); }
.srsi .ax { display: grid; grid-template-columns: minmax(130px, 210px) 1fr 122px; gap: 12px; font-size: 0.7rem; color: var(--muted); margin: 2px 0 6px; }
.srsi .ax span { position: relative; height: 1.1em; } .srsi .ax i { position: absolute; transform: translateX(-50%); font-style: normal; white-space: nowrap; }
.srsi .cols { display: grid; grid-template-columns: 1fr 1fr; gap: 14px 26px; margin-top: 14px; }
.srsi h4 { font-size: 0.82rem; margin: 0 0 6px; font-weight: 600; }
.srsi .flow { width: 100%; height: auto; display: block; margin: 2px 0 6px; }
.srsi .flowwrap { overflow-x: auto; } .srsi .flowwrap .flow { min-width: 640px; }
.srsi .fl-r { opacity: .82; stroke: var(--surface); stroke-width: 1.2; } .srsi .fl-r:hover { opacity: 1; }
.srsi .fl-g { stroke: var(--hairline); stroke-width: 1; stroke-dasharray: 2 4; }
.srsi .fl-pill { fill: var(--ink); } .srsi .fl-d { fill: var(--surface); font-size: 10.5px; font-weight: 600; }
.srsi .fl-l { fill: var(--ink-2); font-size: 12.5px; } .srsi .fl-v { fill: var(--muted); font-size: 11px; }
.srsi .fl-n { fill: var(--ink); font-weight: 600; } .srsi .fl-n.fl-ob { fill: var(--neg); } .srsi .fl-n.fl-os { fill: var(--pos); }
.srsi .fl-g2 { opacity: .45; }
.srsi .flow [data-t] { cursor: pointer; transition: opacity .15s; } .srsi .flow .fl-r.dim { opacity: .13; } .srsi .flow text.dim { opacity: .35; }
.srsi .rgwrap { position: relative; }
.srsi .ridges { width: 100%; height: auto; display: block; min-width: 640px; }
.srsi .rg-f { opacity: 1; } .srsi .rg-hot { fill: #ff4d43; opacity: .95; } .srsi .rg-cold { fill: #2fd17e; opacity: .95; } .srsi .rg-l { fill: none; stroke: color-mix(in srgb, var(--ink) 85%, transparent); stroke-width: 1.4; }
.srsi .rg-b { stroke: var(--surface); stroke-width: 2; } .srsi .rg-70 { stroke: var(--ink); stroke-opacity: .16; stroke-dasharray: 3 4; }
.srsi .rg-x { stroke: var(--ink); stroke-opacity: .55; stroke-width: 1; }
.srsi .vs-bg { fill: var(--surface-2); opacity: .55; } .srsi .vs-0 { stroke: var(--ink); stroke-opacity: .25; stroke-width: 1; }
.srsi .rot { width: 100%; height: auto; display: block; min-width: 640px; }
.srsi .rot-os { fill: #2fd17e; opacity: .07; } .srsi .rot-ob { fill: #ff4d43; opacity: .08; } .srsi .rot-ax { stroke: var(--ink); stroke-opacity: .28; }
.srsi .rot-q { fill: var(--muted); font-size: 12px; font-style: italic; } .srsi .rot-dot { stroke: var(--ink); stroke-width: 1.5; } .srsi .rot-l { fill: var(--ink); font-size: 12.5px; font-weight: 600; } .srsi .rot-lead { stroke: var(--muted); stroke-width: .8; }
.srsi .srsi-q { display: inline-flex; gap: 4px; }
.srsi .r6c { stroke: var(--surface); stroke-width: 2; } .srsi .r6c.r6p { fill: #1f9a5a; } .srsi .r6c.r6n { fill: #c8413a; }
.srsi .r6t { fill: #fff; font-size: 10.5px; font-weight: 700; } .srsi .r6lead { stroke: var(--ink); stroke-opacity: .25; stroke-width: 1; stroke-dasharray: 2 2; } .srsi .r6tp { fill: var(--pos); font-weight: 700; } .srsi .r6tn { fill: var(--neg); font-weight: 700; }
.srsi .r6pill { display: inline-block; min-width: 40px; margin-left: 6px; padding: 0 6px; border-radius: 999px; font-size: 0.72rem; font-weight: 700; color: #fff; text-align: center; }
.srsi .r6pill.r6p { background: #1f9a5a; } .srsi .r6pill.r6n { background: #c8413a; }
.srsi .vs-run { font-size: 10.5px; } .srsi .vs-bad { fill: var(--neg); font-weight: 600; }
.srsi .rg-tip { position: absolute; z-index: 2; pointer-events: none; background: var(--surface); border: 1px solid var(--hairline); border-radius: 8px; padding: 6px 9px; font-size: 0.76rem; line-height: 1.35; box-shadow: 0 4px 14px rgba(0,0,0,.35); }
.srsi .srsi-ctl { display: flex; flex-wrap: wrap; gap: 8px 14px; align-items: center; font-size: 0.82rem; margin-bottom: 10px; color: var(--ink-2); }
.srsi .srsi-ctl input, .srsi .srsi-ctl select { font: inherit; background: var(--surface-2); color: var(--ink); border: 1px solid var(--hairline); border-radius: 6px; padding: 3px 6px; }
@media (max-width: 760px) { .srsi .cols { grid-template-columns: 1fr; } .srsi .grid, .srsi .ax { grid-template-columns: minmax(96px, 128px) 1fr 108px; } .srsi .ax .w { display: none; } }"""


SRSI_SHORT = {'XLK': 'Tech', 'XLC': 'Comm services', 'XLY': 'Discretionary', 'XLP': 'Staples', 'XLE': 'Energy', 'XLF': 'Financials',
              'XLV': 'Health care', 'XLI': 'Industrials', 'XLB': 'Materials', 'XLRE': 'Real estate', 'XLU': 'Utilities'}
SRSI_COLORS = {'XLK': '#5b8fd1', 'XLC': '#c9725f', 'XLY': '#d4a24c', 'XLP': '#8fa86b', 'XLE': '#a0785a', 'XLF': '#6aa6a0',
               'XLV': '#b57fb3', 'XLI': '#7d8aa8', 'XLB': '#c4a77c', 'XLRE': '#d08aa0', 'XLU': '#7fb07a'}

SRSI_JS = r"""(function () {
  var D = JSON.parse(document.getElementById('srsi-data').textContent), H = D.hist, dates = H.dates;
  var root = document.getElementById('srsi'), inp = document.getElementById('srsi-date'), frm = document.getElementById('srsi-from');
  var NS = 'http://www.w3.org/2000/svg';
  var ORIG = {sectors: H.sectors, r6s: H.r6s, names: D.names, short: D.short, colors: D.colors};
  var TPAL = ['#5b8fd1', '#c9725f', '#d4a24c', '#8fa86b', '#b57fb3', '#6aa6a0', '#d08aa0', '#7d8aa8', '#c4a77c', '#a0785a', '#7fb07a', '#e0b54a'];
  function esc(x) { return String(x).replace(/[&<>"]/g, function (c) { return {'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;'}[c]; }); }
  function fd(d) { var p = d.split('-'); return ['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'][+p[1] - 1] + ' ' + (+p[2]); }
  inp.min = frm.min = dates[0]; inp.max = frm.max = dates[dates.length - 1]; inp.value = inp.max; frm.value = dates[Math.max(0, dates.length - 30)];
  function endIdx() { var v = inp.value, k = dates.length - 1; while (k > 0 && dates[k] > v) k--; return k; }
  function startIdx(e) { var v = frm.value, k = 0; while (k < e && dates[k] < v) k++; return Math.min(k, Math.max(0, e - 4)); }
  var SM = {};
  function prepSM() { SM = {}; Object.keys(H.sectors).forEach(function (t) { var v = H.sectors[t]; SM[t] = v.map(function (x, i) { var a = v.slice(Math.max(0, i - 4), i + 1).filter(function (y) { return y != null; }); return x == null || a.length < 5 ? null : a.reduce(function (p, q) { return p + q; }, 0) / a.length; }); }); }
  prepSM();
  var focus = null;
  function flow(e, n) {   // the 5-day average, at most ~30 points (every 2nd or 3rd session over longer periods)
    var st = Math.max(1, Math.ceil(n / 30)), idx = [];
    for (var i = e; i > e - n && i >= 0; i -= st) idx.unshift(i);
    var sub = {}; Object.keys(SM).forEach(function (t) { sub[t] = idx.map(function (i) { return SM[t][i]; }); });
    var SR = H.sectors, DT = dates; H = Object.assign({}, H, {sectors: sub}); dates = idx.map(function (i) { return DT[i]; });
    try { return flow0(idx.length - 1, idx.length); } finally { H = Object.assign({}, H, {sectors: SR}); dates = DT; }
  }
  function flow0(e, n) {
    var ts = Object.keys(H.sectors).filter(function (t) { for (var i = e - n + 1; i <= e; i++) if (H.sectors[t][i] == null) return false; return true; });
    if (!ts.length || e - n + 1 < 0) return '<p class="muted">Not enough history before that date.</p>';
    var W = 1000, L = Math.max(150, 12 + 7.4 * Math.max.apply(null, ts.map(function (t) { return D.short[t].length + 4; }))), R = Math.max(205, 40 + 7.2 * Math.max.apply(null, ts.map(function (t) { return (t.length <= 4 ? D.names[t] : D.short[t]).length + 4; }))), top = 66, row = 34, Hh = top + row * ts.length + 26, s0 = e - n + 1;
    var X = function (i) { return L + (W - L - R) * i / (n - 1); }, rank = [];
    for (var i = 0; i < n; i++) { var o = ts.slice().sort(function (a, b) { return H.sectors[b][s0 + i] - H.sectors[a][s0 + i]; }); var r = {}; o.forEach(function (t, k) { r[t] = k; }); rank.push(r); }
    var Y = function (i, t) { return top + row * rank[i][t] + row / 2; }, th = function (v) { return 6 + 22 * Math.max(0, Math.min(100, v)) / 100; };
    var out = ['<svg class="flow" viewBox="0 0 ' + W + ' ' + Hh + '" role="img" aria-label="Sector RSI ranks">'], step = Math.max(1, Math.ceil(n / 12));
    for (var i = 0; i < n; i++) {
      var x = X(i).toFixed(1), last = i === n - 1, lab = (i % step === 0 && n - 1 - i >= step) || last;
      out.push('<line x1="' + x + '" x2="' + x + '" y1="' + (top - 8) + '" y2="' + (Hh - 22) + '" class="fl-g' + (lab ? '' : ' fl-g2') + '"/>');
      if (lab) out.push('<rect x="' + (X(i) - 25).toFixed(1) + '" y="' + (top - 34) + '" width="50" height="18" rx="9" class="fl-pill"/><text x="' + x + '" y="' + (top - 21) + '" text-anchor="middle" class="fl-d">' + fd(dates[s0 + i]) + '</text>');
    }
    ts.slice().sort(function (a, b) { return rank[n - 1][b] - rank[n - 1][a]; }).forEach(function (t) {
      var v = H.sectors[t].slice(s0, e + 1), up = [], dn = [];
      for (var i = 0; i < n; i++) { up.push([X(i), Y(i, t) - th(v[i]) / 2]); dn.push([X(i), Y(i, t) + th(v[i]) / 2]); }
      var d = 'M' + up[0][0].toFixed(1) + ',' + up[0][1].toFixed(1);
      for (var i = 1; i < n; i++) { var mx = ((up[i - 1][0] + up[i][0]) / 2).toFixed(1); d += ' C' + mx + ',' + up[i - 1][1].toFixed(1) + ' ' + mx + ',' + up[i][1].toFixed(1) + ' ' + up[i][0].toFixed(1) + ',' + up[i][1].toFixed(1); }
      d += ' L' + dn[n - 1][0].toFixed(1) + ',' + dn[n - 1][1].toFixed(1);
      for (var i = n - 1; i > 0; i--) { var mx = ((dn[i - 1][0] + dn[i][0]) / 2).toFixed(1); d += ' C' + mx + ',' + dn[i][1].toFixed(1) + ' ' + mx + ',' + dn[i - 1][1].toFixed(1) + ' ' + dn[i - 1][0].toFixed(1) + ',' + dn[i - 1][1].toFixed(1); }
      var tip = D.names[t] + ' (' + t + '): RSI ' + fd(dates[s0]) + ' ' + Math.round(v[0]) + ', ' + fd(dates[e]) + ' ' + Math.round(v[n - 1]) + '; low ' + Math.round(Math.min.apply(null, v)) + ', high ' + Math.round(Math.max.apply(null, v));
      out.push('<path d="' + d + ' Z" fill="' + D.colors[t] + '" class="fl-r" data-t="' + t + '"><title>' + esc(tip) + '</title></path>');
      var b = v[n - 1], cls = b > 70 ? ' fl-ob' : b < 30 ? ' fl-os' : '';
      out.push('<text x="' + (L - 10) + '" y="' + (Y(0, t) + 4).toFixed(1) + '" text-anchor="end" class="fl-l" data-t="' + t + '">' + esc(D.short[t]) + ' <tspan class="fl-v">' + Math.round(v[0]) + '</tspan></text>' +
               '<text x="' + (W - R + 10) + '" y="' + (Y(n - 1, t) + 4).toFixed(1) + '" class="fl-l" data-t="' + t + '"><tspan class="fl-n' + cls + '">' + Math.round(b) + '</tspan> ' + esc(t.length <= 4 ? D.names[t] : D.short[t]) + (t.length <= 4 ? ' <tspan class="fl-v">' + t + '</tspan>' : '') + '</text>');
    });
    out.push('<text x="' + (L - 10) + '" y="14" text-anchor="end" class="fl-v">RSI ' + fd(dates[s0]) + '</text><text x="' + (W - R + 10) + '" y="14" class="fl-v">RSI ' + fd(dates[e]) + '</text></svg>');
    return out.join('');
  }
  function rcol(v) {   // RSI to colour: green under 30, slate in the middle, amber rising, red over 70
    var st = [[20, [47, 191, 113]], [30, [47, 191, 113]], [45, [74, 96, 120]], [55, [96, 110, 132]], [65, [214, 162, 76]], [70, [229, 83, 75]], [90, [240, 70, 60]]];
    v = Math.max(20, Math.min(90, v));
    for (var i = 1; i < st.length; i++) if (v <= st[i][0]) { var a = st[i - 1], b = st[i], f = (v - a[0]) / (b[0] - a[0] || 1);
      return 'rgb(' + [0, 1, 2].map(function (k) { return Math.round(a[1][k] + (b[1][k] - a[1][k]) * f); }).join(',') + ')'; }
    return 'rgb(240,70,60)';
  }
  function ridges(e, n) {
    var ts = Object.keys(H.sectors).filter(function (t) { for (var i = e - n + 1; i <= e; i++) if (H.sectors[t][i] == null) return false; return true; });
    if (!ts.length || e - n + 1 < 0) return '<p class="muted">Not enough history before that date.</p>';
    ts.sort(function (a, b) { return H.sectors[b][e] - H.sectors[a][e]; });
    var heat = view.value === 'heat', W = 1000, L = Math.max(120, 12 + 7.4 * Math.max.apply(null, ts.map(function (t) { return D.short[t].length; }))), R = 150, top = heat ? 70 : 64, row = heat ? 40 : 46, amp = heat ? 74 : 62, s0 = e - n + 1, Hh = top + row * ts.length + 30;
    var X = function (i) { return L + (W - L - R) * i / (n - 1); }, base = function (k) { return top + row * k + 8; };
    var Yv = function (k, v) { return base(k) - (Math.max(20, Math.min(92, v)) - 20) / 72 * amp; };
    var out = ['<svg class="ridges" viewBox="0 0 ' + W + ' ' + Hh + '" role="img" aria-label="Sector RSI ridgelines"><defs><filter id="rg-glow" x="-5%" y="-30%" width="110%" height="160%"><feGaussianBlur stdDeviation="2.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>'];
    ts.forEach(function (t, k) {
      if (heat) {
        out.push('<linearGradient id="rg-' + k + '" x1="' + X(0) + '" x2="' + X(n - 1) + '" y1="0" y2="0" gradientUnits="userSpaceOnUse">');
        var stp = Math.max(1, Math.floor(n / 160));
        for (var i = 0; i < n; i += stp) out.push('<stop offset="' + (i / (n - 1)).toFixed(4) + '" stop-color="' + rcol(H.sectors[t][s0 + i]) + '"/>');
        out.push('<stop offset="1" stop-color="' + rcol(H.sectors[t][e]) + '"/></linearGradient>');
      } else out.push('<linearGradient id="rg-' + k + '" x1="0" x2="0" y1="' + Yv(k, 92).toFixed(1) + '" y2="' + base(k) + '" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="' + D.colors[t] + '" stop-opacity=".95"/><stop offset="1" stop-color="' + D.colors[t] + '" stop-opacity=".08"/></linearGradient>');
    });
    out.push('</defs>');
    var step = Math.max(1, Math.ceil(n / 8));
    for (var i = 0; i < n; i++) if ((i % step === 0 && n - 1 - i >= step) || i === n - 1)
      out.push('<line x1="' + X(i).toFixed(1) + '" x2="' + X(i).toFixed(1) + '" y1="' + (top - 50) + '" y2="' + (Hh - 26) + '" class="fl-g"/><text x="' + X(i).toFixed(1) + '" y="' + (Hh - 10) + '" text-anchor="middle" class="fl-v">' + fd(dates[s0 + i]) + '</text>');
    ts.forEach(function (t, k) {   // back to front: the top ridge first, each lower one drawn over it
      var v = H.sectors[t].slice(s0, e + 1), p = '';
      for (var i = 0; i < n; i++) p += (i ? ' L' : 'M') + X(i).toFixed(1) + ',' + Yv(k, v[i]).toFixed(1);
      var b = base(k), y70 = Yv(k, 70);
      var hot = 'M' + X(0).toFixed(1) + ',' + y70.toFixed(1), cold = 'M' + X(0).toFixed(1) + ',' + Yv(k, 30).toFixed(1), y30 = Yv(k, 30);
      for (var i = 0; i < n; i++) { var yy = Yv(k, v[i]); hot += ' L' + X(i).toFixed(1) + ',' + Math.min(yy, y70).toFixed(1); cold += ' L' + X(i).toFixed(1) + ',' + Math.max(yy, y30).toFixed(1); }
      hot += ' L' + X(n - 1).toFixed(1) + ',' + y70.toFixed(1) + ' Z'; cold += ' L' + X(n - 1).toFixed(1) + ',' + y30.toFixed(1) + ' Z';
      out.push('<path d="' + p + ' L' + X(n - 1).toFixed(1) + ',' + b + ' L' + X(0).toFixed(1) + ',' + b + ' Z" fill="url(#rg-' + k + ')" class="rg-f"/>' +
               (heat ? '' : '<path d="' + hot + '" class="rg-hot" filter="url(#rg-glow)"/><path d="' + cold + '" class="rg-cold" filter="url(#rg-glow)"/>') +
               '<line x1="' + X(0).toFixed(1) + '" x2="' + X(n - 1).toFixed(1) + '" y1="' + y70.toFixed(1) + '" y2="' + y70.toFixed(1) + '" class="rg-70"/>' +
               '<path d="' + p + '" class="rg-l" filter="url(#rg-glow)"/><line x1="' + X(0).toFixed(1) + '" x2="' + X(n - 1).toFixed(1) + '" y1="' + b + '" y2="' + b + '" class="rg-b"/>');
      var ch = Math.round(v[n - 1]) - Math.round(v[0]), c = v[n - 1] > 70 ? ' fl-ob' : v[n - 1] < 30 ? ' fl-os' : '';
      var r6 = (H.r6s || {})[t] ? H.r6s[t][e] : null, cy = b - 14;
      if (r6 != null) out.push('<circle cx="' + (W - R + 30) + '" cy="' + cy.toFixed(1) + '" r="17" class="r6c ' + (r6 >= 0 ? 'r6p' : 'r6n') + '"><title>' + esc(D.names[t] + ': ' + (r6 >= 0 ? '+' : '') + Math.round(r6 * 100) + '% over the 6 months to ' + fd(dates[e])) + '</title></circle>' +
        '<text x="' + (W - R + 30) + '" y="' + (cy + 4).toFixed(1) + '" text-anchor="middle" class="r6t">' + (r6 >= 0 ? '+' : '') + Math.round(r6 * 100) + '%</text>');
      out.push('<text x="' + (L - 10) + '" y="' + (b - 4) + '" text-anchor="end" class="fl-l">' + esc(D.short[t]) + '</text>' +
               '<line x1="' + X(n - 1).toFixed(1) + '" y1="' + Yv(k, v[n - 1]).toFixed(1) + '" x2="' + (W - R + 13) + '" y2="' + cy.toFixed(1) + '" class="r6lead"/><text x="' + (W - R + 54) + '" y="' + (b - 10) + '" class="fl-l"><tspan class="fl-v">RSI </tspan><tspan class="fl-n' + c + '">' + Math.round(v[n - 1]) + '</tspan> <tspan class="fl-v">' + (ch >= 0 ? '+' : '') + ch + '</tspan></text>');
    });
    out.push('<text x="' + (W - R + 30) + '" y="' + (top - 52) + '" text-anchor="middle" class="fl-v">6 mo</text><text x="' + (W - R + 54) + '" y="' + (top - 52) + '" class="fl-v">RSI, change</text><line id="rg-x" class="rg-x" y1="' + (top - 50) + '" y2="' + (Hh - 26) + '" x1="-9" x2="-9"/></svg><div class="rg-tip" id="rg-tip" hidden></div>');
    ridges.ctx = {ts: ts, X: X, n: n, s0: s0, L: L, W: W, R: R};
    return out.join('');
  }
  function gaps() {   // each sector's 5-day-average RSI minus the median of all sectors that day
    if (gaps.v) return gaps.v;
    var ts = Object.keys(SM), G = {}; ts.forEach(function (t) { G[t] = []; });
    for (var i = 0; i < dates.length; i++) {
      var xs = ts.map(function (t) { return SM[t][i]; }).filter(function (x) { return x != null; }).sort(function (a, b) { return a - b; });
      var med = xs.length ? (xs.length % 2 ? xs[(xs.length - 1) / 2] : (xs[xs.length / 2 - 1] + xs[xs.length / 2]) / 2) : null;
      ts.forEach(function (t) { G[t].push(SM[t][i] == null || med == null ? null : SM[t][i] - med); });
    }
    return (gaps.v = G);
  }
  function vsOthers(e, n) {
    var G = gaps(), ts = Object.keys(G).filter(function (t) { for (var i = e - n + 1; i <= e; i++) if (G[t][i] == null) return false; return true; });
    if (!ts.length || e - n + 1 < 0) return '<p class="muted">Not enough history before that date.</p>';
    ts.sort(function (a, b) { return G[b][e] - G[a][e]; });
    var W = 1000, L = Math.max(120, 12 + 7.4 * Math.max.apply(null, ts.map(function (t) { return D.short[t].length; }))), R = 150, top = 30, row = 52, amp = 22, cap = 26, s0 = e - n + 1, Hh = top + row * ts.length + 30;
    var X = function (i) { return L + (W - L - R) * i / (n - 1); }, mid = function (k) { return top + row * k + row / 2; };
    var Yg = function (k, g) { return mid(k) - Math.max(-cap, Math.min(cap, g)) / cap * amp; };
    var out = ['<svg class="ridges vso" viewBox="0 0 ' + W + ' ' + Hh + '" role="img" aria-label="Sector RSI against the other sectors"><defs><filter id="vs-glow" x="-5%" y="-40%" width="110%" height="180%"><feGaussianBlur stdDeviation="2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>' +
      '<linearGradient id="vs-up" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#2fd17e" stop-opacity=".95"/><stop offset="1" stop-color="#2fd17e" stop-opacity=".25"/></linearGradient>' +
      '<linearGradient id="vs-dn" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stop-color="#ff4d43" stop-opacity=".25"/><stop offset="1" stop-color="#ff4d43" stop-opacity=".95"/></linearGradient></defs>'];
    var step = Math.max(1, Math.ceil(n / 8));
    for (var i = 0; i < n; i++) if ((i % step === 0 && n - 1 - i >= step) || i === n - 1)
      out.push('<line x1="' + X(i).toFixed(1) + '" x2="' + X(i).toFixed(1) + '" y1="' + (top - 6) + '" y2="' + (Hh - 26) + '" class="fl-g"/><text x="' + X(i).toFixed(1) + '" y="' + (Hh - 10) + '" text-anchor="middle" class="fl-v">' + fd(dates[s0 + i]) + '</text>');
    ts.forEach(function (t, k) {
      var g = G[t].slice(s0, e + 1), m = mid(k), up = 'M' + X(0).toFixed(1) + ',' + m, dn = up, ln = '';
      for (var i = 0; i < n; i++) { var y = Yg(k, g[i]); up += ' L' + X(i).toFixed(1) + ',' + Math.min(y, m).toFixed(1); dn += ' L' + X(i).toFixed(1) + ',' + Math.max(y, m).toFixed(1); ln += (i ? ' L' : 'M') + X(i).toFixed(1) + ',' + y.toFixed(1); }
      up += ' L' + X(n - 1).toFixed(1) + ',' + m + ' Z'; dn += ' L' + X(n - 1).toFixed(1) + ',' + m + ' Z';
      var run = 0; for (var i = e; i >= 0 && G[t][i] != null && (g[n - 1] < 0 ? G[t][i] < 0 : G[t][i] >= 0); i--) run++;
      var now = g[n - 1], lab = (now < 0 ? 'weaker ' : 'stronger ') + run + (run === 1 ? ' day' : ' days');
      out.push('<rect x="' + L + '" y="' + (m - row / 2 + 3) + '" width="' + (W - L - R) + '" height="' + (row - 6) + '" rx="6" class="vs-bg"/>' +
               '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + m + '" y2="' + m + '" class="vs-0"/>' +
               '<path d="' + up + '" fill="url(#vs-up)"/><path d="' + dn + '" fill="url(#vs-dn)"/><path d="' + ln + '" class="rg-l" filter="url(#vs-glow)"/>' +
               '<text x="' + (L - 10) + '" y="' + (m + 4) + '" text-anchor="end" class="fl-l">' + esc(D.short[t]) + '</text>' +
               '<text x="' + (W - R + 10) + '" y="' + (m - 2) + '" class="fl-l"><tspan class="fl-n ' + (now < 0 ? 'fl-ob' : 'fl-os') + '">' + (now >= 0 ? '+' : '') + Math.round(now) + '</tspan> <tspan class="fl-v">RSI ' + Math.round(H.sectors[t][e]) + '</tspan></text>' +
               '<text x="' + (W - R + 10) + '" y="' + (m + 13) + '" class="fl-v vs-run' + (now < 0 && run >= 10 ? ' vs-bad' : '') + '">' + lab + '</text>');
    });
    out.push('<line id="rg-x" class="rg-x" y1="' + (top - 6) + '" y2="' + (Hh - 26) + '" x1="-9" x2="-9"/></svg><div class="rg-tip" id="rg-tip" hidden></div>');
    vsOthers.ctx = {ts: ts, X: X, n: n, s0: s0, L: L, W: W, R: R};
    return out.join('');
  }
  function vsHover() {
    var svg = root.querySelector('svg.vso'), tip = document.getElementById('rg-tip'), xl = document.getElementById('rg-x'), C = vsOthers.ctx, G = gaps();
    if (!svg || !C) return;
    function at(ev) {
      var r = svg.getBoundingClientRect(), x = (ev.clientX - r.left) / r.width * C.W, i = Math.round((x - C.L) / (C.W - C.L - C.R) * (C.n - 1));
      if (i < 0 || i >= C.n) { tip.hidden = true; xl.setAttribute('x1', -9); xl.setAttribute('x2', -9); return; }
      var d = C.s0 + i, xs = C.X(i); xl.setAttribute('x1', xs); xl.setAttribute('x2', xs);
      var vals = C.ts.map(function (t) { return [t, G[t][d]]; }).sort(function (a, b) { return b[1] - a[1]; });
      tip.innerHTML = '<b>' + fd(dates[d]) + '</b> <span class="muted">vs the median sector</span>' + vals.map(function (p) { return '<div><span style="color:' + (p[1] < 0 ? '#ff4d43' : '#2fd17e') + '">●</span> ' + esc(D.short[p[0]]) + ' <b>' + (p[1] >= 0 ? '+' : '') + Math.round(p[1]) + '</b></div>'; }).join('');
      tip.hidden = false; var px = xs / C.W * r.width; tip.style.left = (px > r.width * 0.6 ? px - tip.offsetWidth - 14 : px + 14) + 'px'; tip.style.top = '30px';
    }
    svg.addEventListener('mousemove', at); svg.addEventListener('touchstart', function (ev) { at(ev.touches[0]); }, {passive: true});
    svg.addEventListener('mouseleave', function () { tip.hidden = true; xl.setAttribute('x1', -9); xl.setAttribute('x2', -9); });
  }
  var R3 = {};
  function prepR3() { R3 = {}; Object.keys(H.sectors).forEach(function (t) { var v = H.sectors[t]; R3[t] = v.map(function (x, i) { if (x == null || i < 2 || v[i - 1] == null || v[i - 2] == null) return null; return (x + v[i - 1] + v[i - 2]) / 3; }); }); }
  prepR3();
  function rotation(e) {   // x: RSI (3-day average), y: its change over 5 sessions; a 10-session tail ending at e
    var T = 10, ts = Object.keys(R3).filter(function (t) { for (var i = e - T - 4; i <= e; i++) if (i < 0 || R3[t][i] == null) return false; return true; });
    if (!ts.length) return '<p class="muted">Not enough history before that date.</p>';
    var P = {}, ym = 20; ts.forEach(function (t) { P[t] = []; for (var i = e - T + 1; i <= e; i++) { var y = R3[t][i] - R3[t][i - 5]; P[t].push([R3[t][i], y]); ym = Math.max(ym, Math.abs(y)); } });
    ym = Math.ceil(ym / 5) * 5 + 2;
    var W = 1000, Hh = 600, L = 60, R = 30, top = 20, bot = 50, x0 = 15, x1 = 90;
    var X = function (v) { return L + (W - L - R) * (Math.max(x0, Math.min(x1, v)) - x0) / (x1 - x0); }, Y = function (v) { return top + (Hh - top - bot) * (ym - v) / (2 * ym); };
    var out = ['<svg class="rot" viewBox="0 0 ' + W + ' ' + Hh + '" role="img" aria-label="Sector rotation map">',
      '<rect x="' + X(x0) + '" y="' + top + '" width="' + (X(30) - X(x0)) + '" height="' + (Hh - top - bot) + '" class="rot-os"/><rect x="' + X(70) + '" y="' + top + '" width="' + (X(x1) - X(70)) + '" height="' + (Hh - top - bot) + '" class="rot-ob"/>'];
    for (var v = 20; v <= 90; v += 10) out.push('<line x1="' + X(v) + '" x2="' + X(v) + '" y1="' + top + '" y2="' + (Hh - bot) + '" class="fl-g"/><text x="' + X(v) + '" y="' + (Hh - bot + 18) + '" text-anchor="middle" class="fl-v">' + v + '</text>');
    for (var v = -ym + (ym % 10); v <= ym; v += 10) out.push('<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(v).toFixed(1) + '" y2="' + Y(v).toFixed(1) + '" class="fl-g"/><text x="' + (L - 8) + '" y="' + (Y(v) + 4).toFixed(1) + '" text-anchor="end" class="fl-v">' + (v > 0 ? '+' : '') + v + '</text>');
    out.push('<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(0) + '" y2="' + Y(0) + '" class="rot-ax"/><line x1="' + X(50) + '" x2="' + X(50) + '" y1="' + top + '" y2="' + (Hh - bot) + '" class="rot-ax"/>');
    [[X(22), Y(ym * .85), 'oversold, turning up'], [X(82), Y(ym * .85), 'overbought, still rising'], [X(82), Y(-ym * .85), 'overbought, rolling over'], [X(22), Y(-ym * .85), 'oversold, still falling']].forEach(function (q) {
      out.push('<text x="' + q[0].toFixed(1) + '" y="' + q[1].toFixed(1) + '" text-anchor="middle" class="rot-q">' + q[2] + '</text>'); });
    out.push('<text x="' + ((L + W - R) / 2) + '" y="' + (Hh - 8) + '" text-anchor="middle" class="fl-v">14-day RSI (3-day average)</text><text transform="translate(14,' + ((top + Hh - bot) / 2) + ') rotate(-90)" text-anchor="middle" class="fl-v">RSI change over 5 sessions</text>');
    ts.forEach(function (t) {
      var p = P[t];
      for (var i = 1; i < p.length; i++) { var f = i / (p.length - 1);
        out.push('<line x1="' + X(p[i - 1][0]).toFixed(1) + '" y1="' + Y(p[i - 1][1]).toFixed(1) + '" x2="' + X(p[i][0]).toFixed(1) + '" y2="' + Y(p[i][1]).toFixed(1) + '" stroke="' + D.colors[t] + '" stroke-width="' + (1.5 + 5 * f).toFixed(1) + '" stroke-opacity="' + (0.15 + 0.8 * f).toFixed(2) + '" stroke-linecap="round"/>'); }
    });
    var labs = ts.map(function (t) { var q = P[t][P[t].length - 1]; return {t: t, x: X(q[0]), y: Y(q[1]), ly: Y(q[1])}; }).sort(function (a, b) { return a.y - b.y; });
    for (var it = 0; it < 60; it++) { var mv = false; for (var i = 1; i < labs.length; i++) for (var j = 0; j < i; j++) if (Math.abs(labs[i].x - labs[j].x) < 190 && labs[i].ly - labs[j].ly < 19) { labs[i].ly = labs[j].ly + 19; mv = true; } if (!mv) break; }
    labs.forEach(function (b) {
      var t = b.t, rsi = H.sectors[t][e];
      out.push('<circle cx="' + b.x.toFixed(1) + '" cy="' + b.y.toFixed(1) + '" r="9" fill="' + D.colors[t] + '" class="rot-dot"><title>' + esc(D.names[t] + ': RSI ' + Math.round(rsi) + ', ' + (P[t][P[t].length - 1][1] >= 0 ? '+' : '') + Math.round(P[t][P[t].length - 1][1]) + ' over 5 sessions') + '</title></circle>');
      if (Math.abs(b.ly - b.y) > 4) out.push('<line x1="' + (b.x + 9).toFixed(1) + '" y1="' + b.y.toFixed(1) + '" x2="' + (b.x + 15).toFixed(1) + '" y2="' + b.ly.toFixed(1) + '" class="rot-lead"/>');
      var r6 = (H.r6s || {})[t] ? H.r6s[t][e] : null;
      out.push('<text x="' + (b.x + 16).toFixed(1) + '" y="' + (b.ly + 4).toFixed(1) + '" class="rot-l">' + esc(D.short[t]) + ' <tspan class="fl-v">' + Math.round(rsi) + '</tspan>' + (r6 == null ? '' : ' <tspan class="' + (r6 >= 0 ? 'r6tp' : 'r6tn') + '">' + (r6 >= 0 ? '+' : '') + Math.round(r6 * 100) + '%</tspan>') + '</text>');
    });
    out.push('</svg>');
    return out.join('');
  }
  function ridgeHover() {
    var svg = root.querySelector('svg.ridges'), tip = document.getElementById('rg-tip'), xl = document.getElementById('rg-x'), C = ridges.ctx;
    if (!svg || !C) return;
    function at(ev) {
      var r = svg.getBoundingClientRect(), x = (ev.clientX - r.left) / r.width * C.W, i = Math.round((x - C.L) / (C.W - C.L - C.R) * (C.n - 1));
      if (i < 0 || i >= C.n) { tip.hidden = true; xl.setAttribute('x1', -9); xl.setAttribute('x2', -9); return; }
      var d = C.s0 + i, xs = C.X(i); xl.setAttribute('x1', xs); xl.setAttribute('x2', xs);
      var vals = C.ts.map(function (t) { return [t, H.sectors[t][d]]; }).sort(function (a, b) { return b[1] - a[1]; });
      tip.innerHTML = '<b>' + fd(dates[d]) + '</b>' + vals.map(function (p) { return '<div><span style="color:' + rcol(p[1]) + '">●</span> ' + esc(D.short[p[0]]) + ' <b>' + Math.round(p[1]) + '</b></div>'; }).join('');
      tip.hidden = false; var px = xs / C.W * r.width; tip.style.left = (px > r.width * 0.6 ? px - tip.offsetWidth - 14 : px + 14) + 'px'; tip.style.top = '40px';
    }
    svg.addEventListener('mousemove', at); svg.addEventListener('touchstart', function (ev) { at(ev.touches[0]); }, {passive: true});
    svg.addEventListener('mouseleave', function () { tip.hidden = true; xl.setAttribute('x1', -9); xl.setAttribute('x2', -9); });
  }
  var AX = '<div class="ax"><span></span><span><i class="w" style="left:0;transform:none">0</i><i style="left:30%">30</i><i class="w" style="left:15%">oversold</i><i style="left:50%">50</i><i style="left:70%">70</i><i class="w" style="left:85%">overbought</i><i class="w" style="left:100%;transform:translateX(-100%)">100</i></span><span></span></div>';
  function rows(list) {
    return list.map(function (r) {
      var now = r.now, was = r.was, col = now < 30 ? 'var(--pos)' : now > 70 ? 'var(--neg)' : 'var(--accent)', lo = Math.min(now, was), hi = Math.max(now, was);
      var tip = esc(r.label + ': RSI ' + Math.round(now) + ', ' + Math.round(was) + ' ' + D.back + ' sessions before');
      var ch = Math.round(now) - Math.round(was);
      return '<div class="snm" title="' + tip + '">' + esc(r.label) + '</div><div class="trk" title="' + tip + '"><span class="mid"></span><span class="mv" style="left:' + lo + '%;width:' + (hi - lo) + '%"></span>' +
        '<span class="was" style="left:' + was + '%"></span><span class="now" style="left:' + now + '%;background:' + col + '"></span></div><div class="v mono">' + Math.round(now) + '<small> (' + (ch >= 0 ? '+' : '') + ch + ')</small>' +
        (r.r6 == null ? '' : '<span class="r6pill ' + (r.r6 >= 0 ? 'r6p' : 'r6n') + '" title="6-month return">' + (r.r6 >= 0 ? '+' : '') + Math.round(r.r6 * 100) + '%</span>') + '</div>';
    }).join('');
  }
  function at(series, e, r6) { var a = series[e], b = series[e - D.back]; return a == null || b == null ? null : {now: a, was: b, r6: r6 ? r6[e] : null}; }
  function draw() {
    var e = endIdx(), a = startIdx(e), n = e - a + 1, s = [], th = [];
    H = Object.assign({}, H, {sectors: ORIG.sectors, r6s: ORIG.r6s}); D.names = ORIG.names; D.short = ORIG.short; D.colors = ORIG.colors;
    Object.keys(ORIG.sectors).forEach(function (t) { var x = at(H.sectors[t], e, (H.r6s || {})[t]); if (x) { x.label = D.names[t] + ' (' + t + ')'; s.push(x); } });
    Object.keys(H.themes).forEach(function (g) { var x = at(H.themes[g], e, (H.r6t || {})[g]); if (x) { x.label = g + ' (' + H.n[g] + ')'; th.push(x); } });
    s.sort(function (a, b) { return b.now - a.now; }); th.sort(function (a, b) { return a.now - b.now; });
    var os = th.filter(function (r) { return r.now < 30; }).length, ob = th.filter(function (r) { return r.now > 70; }).length;
    var GL = 'S&amp;P 500 sectors', ONE = 'sector';
    if (grp.value === 'themes') {
      var r6 = H.r6t || {}, ok = Object.keys(H.themes).filter(function (g) { return r6[g] && r6[g][e] != null && H.themes[g][Math.max(0, a - 25)] != null; });
      ok.sort(function (x, y) { return r6[y][e] - r6[x][e]; });
      var pick = ok.slice(0, 6).concat(ok.slice(-6)), sub = {}, sr6 = {}, nm = {}, sh = {}, co = {};
      pick.forEach(function (g, k) { sub[g] = H.themes[g]; sr6[g] = r6[g]; nm[g] = g + ' (' + H.n[g] + ' stocks)'; sh[g] = g.length > 24 ? g.slice(0, 23) + '…' : g; co[g] = TPAL[k % TPAL.length]; });
      H = Object.assign({}, H, {sectors: sub, r6s: sr6}); D.names = nm; D.short = sh; D.colors = co;
      GL = 'Themes (the 6 best and 6 worst 6-month returns on ' + fd(dates[e]) + ')'; ONE = 'theme';
    }
    prepSM(); prepR3(); gaps.v = null; focus = null;
    var vw = view.value, chart = vw === 'vs' ? '<h4>' + GL + ' against each other: RSI vs the median ' + ONE + ', ' + n + ' sessions to ' + fd(dates[e]) + '</h4><div class="flowwrap rgwrap">' + vsOthers(e, Math.min(n, e + 1)) + '</div>' : vw === 'ranks' ? '<h4>' + GL + ': RSI rank, ' + n + ' sessions to ' + fd(dates[e]) + '</h4><div class="flowwrap">' + flow(e, Math.min(n, e + 1)) + '</div>'
      : '<h4>' + GL + ': RSI, ' + fd(dates[a]) + ' to ' + fd(dates[e]) + ' (' + n + ' sessions)</h4><div class="flowwrap rgwrap">' + ridges(e, Math.min(n, e + 1)) + '</div>';
    chart += '<h4 style="margin-top:14px">Rotation map: the last 10 sessions to ' + fd(dates[e]) + '</h4><p class="muted" style="font-size:.78rem;margin:0 0 4px">Each dot is a ' + ONE + ' tonight (or on the "to" date): across, its RSI; up, how fast it rose over 5 sessions. Next to each name: its RSI, then its 6-month return. The tail is its path over the last 10 sessions, fading into the past: a ' + ONE + ' sliding down and left is failing against the others.</p><div class="flowwrap">' + rotation(e) + '</div>';
    root.innerHTML = chart +
      '<h4 style="margin-top:12px">Sectors on ' + fd(dates[e]) + '</h4>' + AX + '<div class="grid">' + rows(s) + '</div>' +
      '<div class="cols"><div><h4>Lowest RSI themes</h4><div class="grid">' + rows(th.slice(0, 8)) + '</div></div><div><h4>Highest RSI themes</h4><div class="grid">' + rows(th.slice(-8).reverse()) + '</div></div></div>' +
      '<p class="muted" style="font-size:.78rem;margin:10px 0 0">' + os + ' of ' + th.length + ' themes oversold (under 30), ' + ob + ' overbought (over 70) on ' + fd(dates[e]) + '.</p>';
    if (vw === 'vs') vsHover(); else if (vw !== 'ranks') ridgeHover(); else rankFocus(e);
  }
  function rankFocus(e) {
    var svg = root.querySelector('svg.flow'); if (!svg) return;
    var order = Object.keys(SM).filter(function (t) { return SM[t][e] != null; }).sort(function (a, b) { return SM[b][e] - SM[a][e]; });
    if (!focus) focus = order.slice(0, 2).concat(order.slice(-2));
    function paint(tmp) {
      svg.querySelectorAll('[data-t]').forEach(function (el) { var on = focus.indexOf(el.getAttribute('data-t')) >= 0 || el.getAttribute('data-t') === tmp; el.classList.toggle('dim', !on); });
    }
    paint();
    svg.querySelectorAll('[data-t]').forEach(function (el) {
      var t = el.getAttribute('data-t');
      el.addEventListener('mouseenter', function () { paint(t); }); el.addEventListener('mouseleave', function () { paint(); });
      el.addEventListener('click', function () { var k = focus.indexOf(t); if (k >= 0) focus.splice(k, 1); else focus.push(t); paint(); });
    });
  }
  var view = document.getElementById('srsi-view'), grp = document.getElementById('srsi-grp');
  grp.addEventListener('change', draw);
  inp.addEventListener('change', draw); frm.addEventListener('change', draw); view.addEventListener('change', draw);
  document.querySelectorAll('.srsi-q [data-n]').forEach(function (b) { b.addEventListener('click', function () { var e = endIdx(); frm.value = dates[Math.max(0, e - +b.getAttribute('data-n') + 1)]; draw(); }); });
  document.getElementById('srsi-today').addEventListener('click', function () { inp.value = inp.max; frm.value = dates[Math.max(0, dates.length - 30)]; draw(); });
  draw();
})();"""


def sector_rsi_html(scan):
    """Scanner page, above the news: the 14-day RSI of the S&P 500 sectors (SPDR funds) as a flow chart of daily rank
    (last 30 sessions by default, any date in the last year from the picker), with each sector's and the lowest and
    highest industries' RSI on that date (mtl/sector_rsi.py; information only). '' when the scan has none."""
    D = scan.get('sectorRsi') or {}
    H = D.get('hist') or {}
    if not H.get('dates') or not H.get('sectors'):
        return ''
    data = dict(back=D.get('back', 5), hist=H, short=SRSI_SHORT, colors=SRSI_COLORS,
                names={t: n for t, n in __import__('mtl.sector_rsi', fromlist=['FUNDS']).FUNDS.items()})
    js = json.dumps(data, separators=(',', ':')).replace('</', '<\\/')
    return (f'  <p class="section-label">Sector and theme RSI <span class="hint">14-day RSI. Pick any range with From and to (last 30 sessions by default). '
            f'Heat ridges: each sector\'s RSI over the range, coloured by its level (green under 30, slate in the middle, amber rising, red over 70), highest on top. '
            f'The circle at the end of each line is its 6-month return (green up, red down). Below it the rotation map for the last 10 sessions to the "to" date. Vs other sectors: each sector\'s RSI (5-day average) minus the median sector\'s, '
            f'green above its line when it is stronger than the group, red below when weaker; on the right the gap tonight and how many sessions in a row '
            f'it has been on that side (red when weaker for 10+). Hover the ridges for every sector on a day. '
            f'Ranks: the sectors stacked by RSI (5-day average) each day, a ribbon rising or sinking as its rank changes; tonight\'s top 2 and bottom 2 are lit, click or hover any sector to light it. '
            f'Below: each sector and the lowest and highest themes on that date, the small dot {D.get("back", 5)} sessions earlier; under 30 '
            f'oversold, over 70 overbought. Themes are industries, an equal-weight index of their S&amp;P 500 members (count in brackets). '
            f'Information only, not a rule.</span></p>\n'
            f'  <div class="card srsi"><div class="srsi-ctl"><label>From <input type="date" id="srsi-from"></label> <label>to <input type="date" id="srsi-date"></label> '
            f'<span class="srsi-q"><button type="button" class="bt" data-n="30">30 days</button><button type="button" class="bt" data-n="60">60</button><button type="button" class="bt" data-n="90">90</button>'
            f'<button type="button" class="bt" data-n="250">1 year</button></span> '
            f'<label>show <select id="srsi-grp"><option value="sectors" selected>Sectors</option><option value="themes">Themes</option></select></label> '
            f'<label>view <select id="srsi-view"><option value="heat" selected>Heat ridges</option><option value="vs">Vs other sectors</option><option value="ranks">Ranks</option></select></label> '
            f'<button type="button" class="bt" id="srsi-today">Latest</button></div>'
            f'<div id="srsi"></div></div>\n'
            f'  <script type="application/json" id="srsi-data">{js}</script>\n  <script>{SRSI_JS}</script>\n')


CLOCK_CSS = """.mclock { max-width: 1100px; margin: 0 auto; }
.mclock-main { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.1fr); gap: 18px; align-items: center; }
@media (max-width: 760px) { .mclock-main { grid-template-columns: minmax(0, 1fr); } }
.mt-bar { display: flex; flex-wrap: wrap; gap: 6px 10px; justify-content: space-between; align-items: center; font-size: 0.78rem; color: var(--ink-2); margin-bottom: 4px; }
.mt-btn { display: flex; gap: 4px; flex-wrap: wrap; } .mclock .mt-btn .bt { font-size: 0.72rem; padding: 2px 7px; }
.mclock .mt-btn .bt.on { outline: 1.5px solid var(--ink); }
.mclock-trend .mt-l { fill: var(--ink-2); font-size: 11.5px; } .mclock-trend .mt-v { fill: var(--muted); font-size: 10px; }
.mclock-trend .mt-up { fill: #3fb950; font-weight: 600; } .mclock-trend .mt-dn { fill: #ef6a63; font-weight: 600; }
.mclock-trend .mt-hot { fill: #ff6b6b; font-weight: 700; } .mclock-trend .mt-cold { fill: #2fd17e; font-weight: 700; } .mclock-trend .mt-n { fill: var(--ink); font-weight: 600; }
.mclock-trend .mt-g { stroke: var(--hairline); stroke-dasharray: 2 4; }
.mclock-trend { position: relative; }
.mclock-trend .mt-hl { stroke: var(--ink); stroke-opacity: .55; stroke-width: 1; stroke-dasharray: 2 3; }
.mt-tip { position: absolute; pointer-events: none; z-index: 5; background: var(--surface-2); border: 1px solid var(--hairline); border-radius: 8px;
  padding: 6px 9px; font-size: 0.75rem; line-height: 1.45; color: var(--ink); white-space: nowrap; box-shadow: 0 4px 14px rgba(0,0,0,.35); }
.mt-tip .mt-tl { color: var(--muted); }
.mclock-trend .mt-rl { fill: none; stroke: color-mix(in srgb, var(--ink) 85%, transparent); stroke-width: 1.2; }
.mclock-trend .mt-b { stroke: var(--surface); stroke-width: 2; }
.mclock-trend .mt-pu { fill: #3fb950; fill-opacity: .45; } .mclock-trend .mt-pd { fill: #ef6a63; fill-opacity: .45; }
.mclock-trend .mt-tr { stroke: var(--ink); stroke-opacity: .55; stroke-width: 1; stroke-dasharray: 4 3; }
.mt-sep { font-size: 0.72rem; color: var(--muted); margin: 0 2px 0 8px; align-self: center; } .mclock-trend .mt-70 { stroke: var(--ink); stroke-opacity: .16; stroke-dasharray: 3 4; }
.mclock svg { width: 100%; height: auto; display: block; }
.mclock-ctl { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; justify-content: center; margin-bottom: 8px; font-size: 0.82rem; }
.mclock-ctl input { font: inherit; background: var(--surface-2); color: var(--ink); border: 1px solid var(--hairline); border-radius: 6px; padding: 3px 6px; }
.mclock-read { font-size: 0.86rem; line-height: 1.5; color: var(--ink-2); margin-top: 6px; }
.mclock-read b { color: var(--ink); }
.mclock-key { font-size: 0.75rem; color: var(--muted); margin-top: 6px; }
.mclock-tbl { width: 100%; border-collapse: collapse; font-size: 0.82rem; margin-top: 6px; }
.mclock-tbl th { color: var(--muted); font-weight: 600; font-size: 0.72rem; text-align: left; padding: 3px 6px; border-bottom: 1px solid var(--hairline); }
.mclock-r { display: block; font-size: 0.7rem; color: var(--muted); font-weight: 400; }
.mclock-r.far { color: var(--ink); font-weight: 700; }
.mclock-ext { color: var(--ink); }
.mclock-news { font-size: 0.82rem; color: var(--ink-2); margin: 4px 0 6px; }
.mclock-news .nw-up { color: #3fb950; font-weight: 600; } .mclock-news .nw-dn { color: #ef6a63; font-weight: 600; }
.mclock-news .nw-sig { color: var(--ink); font-weight: 600; }
.mclock-tbl td { padding: 4px 6px; border-bottom: 1px solid var(--hairline); white-space: nowrap; text-align: left; }
@media (max-width: 520px) { .mclock-tbl td, .mclock-tbl th { white-space: normal; padding: 4px 3px; } .mclock-tbl { font-size: 0.76rem; } }"""

CLOCK_JS = r"""(function () {
  var el = document.getElementById('mclock-data'); if (!el) return;
  var C = JSON.parse(el.textContent), N = C.dates.length, cur = N - 1;
  var COL = { SPY: '#5aa2ff', GLD: '#ffd166', TLT: '#c39bff', OIL: '#ff7b5c' };
  var PH = [[0, 90, 'rallying', '#c9a43d'], [90, 180, 'rolling over', '#cc6f3f'], [180, 270, 'falling', '#c0453f'], [270, 360, 'turning up', '#2f9e4f']];
  function ph(a) { a = ((a % 360) + 360) % 360; for (var i = 0; i < 4; i++) if (a >= PH[i][0] && a < PH[i][1]) return PH[i]; return PH[0]; }
  function P(cx, cy, r, a) { var t = a * Math.PI / 180; return [cx + r * Math.cos(t), cy - r * Math.sin(t)]; }
  function f(v) { return v.toFixed(1); }
  function mix(a, b, t) { var x = parseInt(a.slice(1), 16), y = parseInt(b.slice(1), 16), o = '#';
    for (var s = 16; s >= 0; s -= 8) { var c = Math.round(((x >> s) & 255) * (1 - t) + ((y >> s) & 255) * t); o += ('0' + c.toString(16)).slice(-2); } return o; }
  function moodCol(sinA) { var t = (sinA + 1) / 2; return t < 0.5 ? mix('#e5534b', '#c9a43d', t * 2) : mix('#c9a43d', '#3fb950', (t - 0.5) * 2); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  var md = { month: 'short', day: 'numeric', year: 'numeric' };
  function fd(d) { var p = d.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]).toLocaleDateString('en-US', md); }
  // how unusual each RSI is for that market on that time scale: its rank among all of that market's readings since 2000
  var SORT = {};
  C.assets.forEach(function (A) { ['dr', 'wr', 'mr'].forEach(function (k) {
    SORT[A.key + k] = (A[k] || []).filter(function (v) { return v != null; }).sort(function (a, b) { return a - b; }); }); });
  function rank(A, k) {
    var v = (A[k] || [])[cur], s = SORT[A.key + k]; if (v == null || !s || !s.length) return null;
    var lo = 0, hi = s.length; while (lo < hi) { var mid = (lo + hi) >> 1; if (s[mid] < v) lo = mid + 1; else hi = mid; }
    var lt = lo; hi = s.length; while (lo < hi) { var mid2 = (lo + hi) >> 1; if (s[mid2] <= v) lo = mid2 + 1; else hi = mid2; }
    return { rsi: v, p: 100 * (lt + lo) / 2 / s.length };
  }
  function len(r, R) { var e = r ? Math.min(1, Math.abs(r.p - 50) / 50) : 0.5; return 6 + (R - 10) * e; }   // middling RSI: short; extreme: to the ring
  function far(r) { return r && (r.p <= 10 || r.p >= 90); }
  // the trend tile beside the clock: the plan and the S&P 500 over the window ending on the clock's date, then each
  // sector's RSI as heat ridges (as in the Sector RSI card), with its price move over the window
  var TR = C.trend || null, TN = 30, TV = 'both', LEV = {}, RS = {};
  try { TN = +(localStorage.getItem('nibii-mclock-tn') || 30) || 30; TV = localStorage.getItem('nibii-mclock-tv') || 'both'; if (['rsi', 'px', 'both'].indexOf(TV) < 0) TV = 'both'; } catch (e) {}
  function chain(r) { var out = [], v = null; for (var i = 0; i < r.length; i++) { if (r[i] == null) { out.push(v); continue; } v = v == null ? 1 : v * (1 + r[i] / 1e4); out.push(v); } return out; }
  function rsiArr(c) {
    var out = c.map(function () { return null; }), f = c.findIndex(function (v) { return v != null; }), p = 14;
    if (f < 0 || c.length - f <= p) return out;
    var g = 0, l = 0;
    for (var i = f + 1; i <= f + p; i++) { var d = c[i] - c[i - 1]; g += Math.max(d, 0); l += Math.max(-d, 0); }
    g /= p; l /= p; out[f + p] = l ? 100 - 100 / (1 + g / l) : 100;
    for (var i = f + p + 1; i < c.length; i++) { var d = c[i] - c[i - 1]; g = (g * (p - 1) + Math.max(d, 0)) / p; l = (l * (p - 1) + Math.max(-d, 0)) / p; out[i] = l ? 100 - 100 / (1 + g / l) : 100; }
    return out;
  }
  if (TR) { Object.keys(TR.r || {}).forEach(function (k) { LEV[k] = chain(TR.r[k]); RS[k] = rsiArr(LEV[k]); }); if (TR.plan) LEV.plan = chain(TR.plan); }
  var TNAME = {}; ((TR && TR.names) || []).forEach(function (q) { TNAME[q[0]] = q[1]; });
  function rcol(v) {   // RSI to colour: green under 30, slate in the middle, amber rising, red over 70 (the Sector RSI card's scale)
    var st = [[20, [47, 191, 113]], [30, [47, 191, 113]], [45, [74, 96, 120]], [55, [96, 110, 132]], [65, [214, 162, 76]], [70, [229, 83, 75]], [90, [240, 70, 60]]];
    v = Math.max(20, Math.min(90, v));
    for (var i = 1; i < st.length; i++) if (v <= st[i][0]) { var a = st[i - 1], b = st[i], q = (v - a[0]) / (b[0] - a[0] || 1);
      return 'rgb(' + [0, 1, 2].map(function (k) { return Math.round(a[1][k] + (b[1][k] - a[1][k]) * q); }).join(',') + ')'; }
    return 'rgb(240,70,60)';
  }
  function pct(v) { return (v >= 0 ? '+' : '') + (Math.abs(v) < 0.1 ? v.toFixed(1) : Math.abs(v) < 10 ? v.toFixed(1) : Math.round(v)) + '%'; }
  var HK = [['Stocks', '--pc-stocks'], ['Gold', '--pc-gold'], ['Bonds', '--pc-bonds'], ['Cash', '--pc-cash'], ['Managed futures', '--pc-futures']];
  function heldAt(d, incl) {   // the plan's holdings through session d (bought at an earlier close); incl: after d's own close
    var H_ = (TR && TR.held) || [], got = null;
    for (var i = 0; i < H_.length; i++) { if (incl ? H_[i][0] > d : H_[i][0] >= d) break; got = H_[i]; }
    return got;
  }
  function heldMix(r) { return r ? HK.map(function (k, j) { return [k, r[j + 1]]; }).filter(function (q) { return q[1] > 0.004; }) : []; }
  function trendTile() {
    var box = document.getElementById('mclock-trend'); if (!box || !TR) return;
    var e = cur, n = Math.min(TN, e + 1), s0 = e - n + 1, W = 520, L = 92, R = 112;
    var X = function (i) { return L + (W - L - R) * (i - s0) / Math.max(1, n - 1); };
    var o = '<div class="mt-bar"><span>' + esc(fd(C.dates[s0])) + ' → ' + esc(fd(C.dates[e])) + ' · ' + n + ' sessions</span><span class="mt-btn">' +
      [30, 60, 90, 252].map(function (v) { return '<button type="button" class="bt' + (v === TN ? ' on' : '') + '" data-n="' + v + '">' + (v === 252 ? '1 year' : v + ' days') + '</button>'; }).join('') +
      '<span class="mt-sep">Sectors</span>' + [['rsi', 'RSI'], ['px', 'Price'], ['both', 'Both']].map(function (q) { return '<button type="button" class="bt' + (q[0] === TV ? ' on' : '') + '" data-v="' + q[0] + '">' + q[1] + '</button>'; }).join('') + '</span></div>';
    // the plan and the S&P 500, each from 0% at the window's start, with a dashed straight-line fit
    var top = 14, h = 78, lo = 0, hi = 0, LN = [['plan', 'Plan', 'var(--ink)', 2.4], ['SPY', 'S&P 500', '#5aa2ff', 1.5]].filter(function (q) { return LEV[q[0]] && LEV[q[0]][s0] != null && LEV[q[0]][e] != null; });
    LN.forEach(function (q) { for (var i = s0; i <= e; i++) { var v = LEV[q[0]][i]; if (v != null) { v = (v / LEV[q[0]][s0] - 1) * 100; lo = Math.min(lo, v); hi = Math.max(hi, v); } } });
    var pad = Math.max(0.5, (hi - lo) * 0.12); lo -= pad; hi += pad;
    var Y = function (v) { return top + h - (v - lo) / (hi - lo) * h; };
    var sv = '', seen = {}, dx = (W - L - R) / Math.max(1, n - 1);
    for (var i = s0, j0 = s0; i <= e; i++) {   // what the plan held, run by run: a light band behind the lines and a strip under them
      var hr = heldAt(C.dates[i], false);
      if (i < e && heldAt(C.dates[i + 1], false) === hr) continue;
      var y0 = top + h + 4, a0 = j0; j0 = i + 1;
      heldMix(hr).forEach(function (q) {
        var x0 = Math.max(L, X(a0) - dx / 2), x1 = Math.min(W - R, X(i) + dx / 2), hh = 7 * q[1]; seen[q[0][0]] = q[0][1];
        sv += '<rect x="' + x0.toFixed(1) + '" y="' + top + '" width="' + (x1 - x0 + 0.3).toFixed(1) + '" height="' + h + '" style="fill:var(' + q[0][1] + ')" fill-opacity="' + (0.13 * q[1]).toFixed(3) + '"/>' +
          '<rect x="' + x0.toFixed(1) + '" y="' + y0.toFixed(1) + '" width="' + (x1 - x0 + 0.3).toFixed(1) + '" height="' + hh.toFixed(1) + '" style="fill:var(' + q[0][1] + ')"/>';
        y0 += hh;
      });
    }
    var now = heldMix(heldAt(C.dates[e], true)), lg = Object.keys(seen).map(function (k) { return '<tspan style="fill:var(' + seen[k] + ')">■</tspan> ' + esc(k); }).join('  ');
    sv += '<text x="' + L + '" y="' + (top + h + 22) + '" class="mt-v">' + (lg ? 'Plan held: ' + lg : 'No holdings record for these dates') + '</text>' +
      (now.length ? '<text x="' + (W - R + 8) + '" y="' + (top + h + 11) + '" class="mt-v">' + (e === N - 1 ? 'Holding now' : 'After that close') + '</text><text x="' + (W - R + 8) + '" y="' + (top + h + 24) + '" class="mt-l">' +
        now.map(function (q) { return '<tspan style="fill:var(' + q[0][1] + ')">■</tspan> ' + esc(q[0][0] === 'Managed futures' ? 'Futures' : q[0][0]) + (q[1] < 0.995 ? ' ' + Math.round(q[1] * 100) + '%' : ''); }).join(' ') + '</text>' : '');
    sv += '<line x1="' + L + '" x2="' + (W - R) + '" y1="' + Y(0).toFixed(1) + '" y2="' + Y(0).toFixed(1) + '" class="mt-g"/><text x="' + (L - 6) + '" y="' + (Y(0) + 3.5).toFixed(1) + '" text-anchor="end" class="mt-v">0%</text>';
    var FIT = {};
    LN.forEach(function (q, j) {
      var p = '', sx = 0, sy = 0, sxx = 0, sxy = 0, m = 0;
      for (var i = s0; i <= e; i++) { var v = LEV[q[0]][i]; if (v == null) continue; v = (v / LEV[q[0]][s0] - 1) * 100;
        p += (p ? ' L' : 'M') + X(i).toFixed(1) + ',' + Y(v).toFixed(1); sx += i; sy += v; sxx += i * i; sxy += i * v; m++; }
      var b = m > 1 ? (m * sxy - sx * sy) / (m * sxx - sx * sx || 1) : 0, a = (sy - b * sx) / Math.max(1, m), last = (LEV[q[0]][e] / LEV[q[0]][s0] - 1) * 100;
      FIT[q[0]] = [a, b];
      sv += '<line x1="' + X(s0).toFixed(1) + '" x2="' + X(e).toFixed(1) + '" y1="' + Y(a + b * s0).toFixed(1) + '" y2="' + Y(a + b * e).toFixed(1) + '" stroke="' + q[2] + '" stroke-opacity=".55" stroke-width="1" stroke-dasharray="4 3"/>' +
        '<path d="' + p + '" fill="none" stroke="' + q[2] + '" stroke-width="' + q[3] + '" stroke-linejoin="round"/>' +
        '<text x="' + (W - R + 8) + '" y="' + (top + 14 + j * 22) + '" class="mt-l"><tspan fill="' + q[2] + '">' + (j ? '— ' : '━ ') + '</tspan>' + esc(q[1]) + ' <tspan class="' + (last >= 0 ? 'mt-up' : 'mt-dn') + '">' + pct(last) + '</tspan></text>';
    });
    if (!LN.length) sv += '<text x="' + ((L + W - R) / 2) + '" y="' + (top + h / 2) + '" text-anchor="middle" class="mt-v">no plan line for these dates</text>';
    // the sectors' RSI as heat ridges, highest RSI on top
    var HV = {GLD: '--pc-gold', TLT: '--pc-bonds', DBMF: '--pc-futures'};   // the havens: their own group under the sectors
    var ts = Object.keys(RS).filter(function (t) { return t !== 'SPY' && RS[t][s0] != null && RS[t][e] != null; }), MV = {};
    ts.forEach(function (t) { MV[t] = (LEV[t][e] / LEV[t][s0] - 1) * 100; });
    ts.sort(TV !== 'rsi' ? function (a, b) { return MV[b] - MV[a]; } : function (a, b) { return RS[b][e] - RS[a][e]; });
    var both = TV === 'both', Xfull = X, half = (W - L - R - 16) / 2, PXR = {};   // PXR: each price row's geometry and trend fit, for the hover
    var Xl = function (i) { return L + half * (i - s0) / Math.max(1, n - 1); }, Xr = function (i) { return L + half + 16 + half * (i - s0) / Math.max(1, n - 1); };
    var sec = ts.filter(function (t) { return !HV[t]; }), hav = ts.filter(function (t) { return HV[t]; });
    ts = sec.concat(hav);
    var gap = 0, rk = function (k) { return k; };   // one list: the havens are its last rows
    var t0 = top + h + 62, row = TV === 'rsi' ? 25 : 32, amp = 34, H = t0 + row * (ts.length + gap) + 22, defs = '';   // price rows: as tall as a ridge, room to swing both ways
    var nm = function (t, x, y) { return '<text x="' + x + '" y="' + y + '" text-anchor="end" class="mt-l"' + (HV[t] ? ' style="fill:var(' + HV[t] + ')"' : '') + '>' + esc(TNAME[t] || t) + '</text>'; };
    var base = function (k) { return t0 + row * rk(k) + 8; }, Yv = function (k, v) { return base(k) - (Math.max(10, Math.min(92, v)) - 10) / 82 * amp; };
    sv += '<text x="' + (L - 6) + '" y="' + (t0 - 29) + '" text-anchor="end" class="mt-v">' + (TV === 'px' ? 'Sector move' : TV === 'rsi' ? 'Sector RSI' : 'Sector') + '</text><text x="' + (W - R + 8) + '" y="' + (t0 - 29) + '" class="mt-v">' + (TV !== 'rsi' ? 'move · RSI' : 'RSI · move') + '</text>' +
      (both ? '<text x="' + Xl(s0) + '" y="' + (t0 - 29) + '" class="mt-v">RSI</text><text x="' + Xr(s0) + '" y="' + (t0 - 29) + '" class="mt-v">Price move, dashed = trend</text>' : '');
    if (TV !== 'rsi') {
      if (both) X = Xr;   // each sector's price move from the window's start, scaled to its own row (at least ±3%), with a dashed straight-line trend
      ts.forEach(function (t, k) {
        var big = 3;
        for (var i = s0; i <= e; i++) big = Math.max(big, Math.abs((LEV[t][i] / LEV[t][s0] - 1) * 100));
        var mid = base(k) - (row - 2) / 2, Yp = function (v) { return mid - v / big * (row - 2) / 2; }, pl = '', ab = 'M' + X(s0).toFixed(1) + ',' + mid, be = ab, sx = 0, sy = 0, sxx = 0, sxy = 0, m = 0;
        for (var i = s0; i <= e; i++) { var v = (LEV[t][i] / LEV[t][s0] - 1) * 100, yy = Yp(v), x = X(i).toFixed(1);
          pl += (i > s0 ? ' L' : 'M') + x + ',' + yy.toFixed(1); ab += ' L' + x + ',' + Math.min(yy, mid).toFixed(1); be += ' L' + x + ',' + Math.max(yy, mid).toFixed(1);
          sx += i; sy += v; sxx += i * i; sxy += i * v; m++; }
        ab += ' L' + X(e).toFixed(1) + ',' + mid + ' Z'; be += ' L' + X(e).toFixed(1) + ',' + mid + ' Z';
        var b_ = m > 1 ? (m * sxy - sx * sy) / (m * sxx - sx * sx || 1) : 0, a_ = (sy - b_ * sx) / Math.max(1, m), r = Math.round(RS[t][e]), mv = MV[t];
        PXR[t] = { mid: mid, big: big, a: a_, b: b_ };
        sv += '<line x1="' + X(s0).toFixed(1) + '" x2="' + X(e).toFixed(1) + '" y1="' + mid + '" y2="' + mid + '" class="mt-g"/>' +
          '<path d="' + ab + '" class="mt-pu"/><path d="' + be + '" class="mt-pd"/>' +
          '<line x1="' + X(s0).toFixed(1) + '" x2="' + X(e).toFixed(1) + '" y1="' + Yp(a_ + b_ * s0).toFixed(1) + '" y2="' + Yp(a_ + b_ * e).toFixed(1) + '" class="mt-tr"/>' +
          '<path d="' + pl + '" class="mt-rl"/>' +
          nm(t, L - 6, base(k) - 4) +
          '<text x="' + (W - R + 8) + '" y="' + (base(k) - 4) + '" class="mt-l"><tspan class="' + (mv >= 0 ? 'mt-up' : 'mt-dn') + '">' + pct(mv) + '</tspan> <tspan class="' + (r > 70 ? 'mt-hot' : r < 30 ? 'mt-cold' : 'mt-v') + '">RSI ' + r + '</tspan></text>';
      });
    }
    if (TV !== 'px') { if (both) X = Xl; ts.forEach(function (t, k) {
      defs += '<linearGradient id="mt-' + k + '" x1="' + X(s0).toFixed(1) + '" x2="' + X(e).toFixed(1) + '" y1="0" y2="0" gradientUnits="userSpaceOnUse">';
      var stp = Math.max(1, Math.floor(n / 80));
      for (var i = s0; i <= e; i += stp) defs += '<stop offset="' + ((i - s0) / Math.max(1, n - 1)).toFixed(4) + '" stop-color="' + rcol(RS[t][i]) + '"/>';
      defs += '<stop offset="1" stop-color="' + rcol(RS[t][e]) + '"/></linearGradient>';
      var p = '';
      for (var i = s0; i <= e; i++) p += (i > s0 ? ' L' : 'M') + X(i).toFixed(1) + ',' + Yv(k, RS[t][i]).toFixed(1);
      var b = base(k), r = Math.round(RS[t][e]), mv = (LEV[t][e] / LEV[t][s0] - 1) * 100;
      sv += '<path d="' + p + ' L' + X(e).toFixed(1) + ',' + b + ' L' + X(s0).toFixed(1) + ',' + b + ' Z" fill="url(#mt-' + k + ')"/>' +
        '<line x1="' + X(s0).toFixed(1) + '" x2="' + X(e).toFixed(1) + '" y1="' + Yv(k, 70).toFixed(1) + '" y2="' + Yv(k, 70).toFixed(1) + '" class="mt-70"/>' +
        '<path d="' + p + '" class="mt-rl"/><line x1="' + X(s0).toFixed(1) + '" x2="' + X(e).toFixed(1) + '" y1="' + b + '" y2="' + b + '" class="mt-b"/>' +
        (both ? '' : nm(t, L - 6, b - 4) +
        '<text x="' + (W - R + 8) + '" y="' + (b - 4) + '" class="mt-l"><tspan class="' + (r > 70 ? 'mt-hot' : r < 30 ? 'mt-cold' : 'mt-n') + '">' + r + '</tspan> <tspan class="' + (mv >= 0 ? 'mt-up' : 'mt-dn') + '">' + pct(mv) + '</tspan></text>');
    }); }
    X = Xfull;
    if (!ts.length) sv += '<text x="' + ((L + W - R) / 2) + '" y="' + (t0 + 20) + '" text-anchor="middle" class="mt-v">no sector data for these dates</text>';
    (both ? [[Xl, s0, 'start'], [Xl, e, 'end'], [Xr, s0, 'start'], [Xr, e, 'end']] : [[X, s0, 'start'], [X, Math.round(s0 + (n - 1) / 2), 'middle'], [X, e, 'end']]).forEach(function (q) {
      var dd = C.dates[q[1]], lab = both ? dd.slice(5).replace('-', '/') + (q[1] === s0 ? '/' + dd.slice(2, 4) : '') : fd(dd);
      sv += '<text x="' + q[0](q[1]).toFixed(1) + '" y="' + (H - 6) + '" text-anchor="' + q[2] + '" class="mt-v">' + esc(lab) + '</text>'; });
    trendTile.ctx = { s0: s0, e: e, n: n, X: X, Xl: Xl, Xr: Xr, both: both, L: L, W: W, R: R, top: top, h: h, Y: Y, LN: LN, FIT: FIT, ts: ts, row: row, t0: t0, H: H, base: base, Yv: Yv, PXR: PXR, tv: TV };
    box.innerHTML = o + '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Plan, S&amp;P 500 and sector RSI over the window"><defs>' + defs + '</defs>' + sv + '<g id="mt-hv"></g></svg><div class="mt-tip" id="mt-tip" hidden></div>';
  }
  var tbox = document.getElementById('mclock-trend');
  function hvHide() { var g = document.getElementById('mt-hv'), tip = document.getElementById('mt-tip'); if (g) g.innerHTML = ''; if (tip) tip.hidden = true; }
  function hvShow(ev) {   // the hover readout: the date under the pointer, the lines' and their trend lines' values, the holding, the row's sector
    var c = trendTile.ctx, svg = tbox && tbox.querySelector('svg'), tip = document.getElementById('mt-tip'), g = document.getElementById('mt-hv');
    if (!c || !svg || !tip || !g || !svg.getScreenCTM()) return;
    var pt = svg.createSVGPoint(); pt.x = ev.clientX; pt.y = ev.clientY; pt = pt.matrixTransform(svg.getScreenCTM().inverse());
    var span = c.W - c.L - c.R, inSec = pt.y > c.t0 - 30, x0 = c.L;
    if (c.both && inSec) { var hf = (span - 16) / 2; if (pt.x >= c.L + hf + 8) x0 = c.L + hf + 16; span = hf; }
    var fr = (pt.x - x0) / span;
    if (fr < -0.03 || fr > 1.03 || pt.y < c.top - 6 || pt.y > c.H) { hvHide(); return; }
    var i = c.s0 + Math.round(Math.max(0, Math.min(1, fr)) * (c.n - 1)), xp = c.X(i);
    var o = '<line x1="' + xp.toFixed(1) + '" x2="' + xp.toFixed(1) + '" y1="' + c.top + '" y2="' + (c.top + c.h) + '" class="mt-hl"/>';
    (c.both ? [c.Xl(i), c.Xr(i)] : [c.X(i)]).forEach(function (xx) {
      o += '<line x1="' + xx.toFixed(1) + '" x2="' + xx.toFixed(1) + '" y1="' + (c.t0 - 24) + '" y2="' + (c.H - 18) + '" class="mt-hl"/>'; });
    var rows = '<b>' + esc(fd(C.dates[i])) + '</b>';
    c.LN.forEach(function (q) {
      var lv = LEV[q[0]]; if (!lv || lv[i] == null || lv[c.s0] == null) return;
      var v = (lv[i] / lv[c.s0] - 1) * 100, f = c.FIT[q[0]], tv = f ? f[0] + f[1] * i : null;
      o += '<circle cx="' + xp.toFixed(1) + '" cy="' + c.Y(v).toFixed(1) + '" r="3.2" fill="' + q[2] + '" stroke="var(--surface)" stroke-width="1"/>';
      if (tv != null) o += '<circle cx="' + xp.toFixed(1) + '" cy="' + c.Y(tv).toFixed(1) + '" r="2.6" fill="none" stroke="' + q[2] + '" stroke-width="1.2"/>';
      rows += '<br><span style="color:' + q[2] + '">' + esc(q[1]) + '</span> ' + pct(v) + (tv != null ? ' <span class="mt-tl">· trend ' + pct(tv) + '</span>' : '');
    });
    var hm = heldMix(heldAt(C.dates[i], false));
    if (hm.length) rows += '<br><span class="mt-tl">Plan held:</span> ' + hm.map(function (q) { return esc(q[0][0]) + (q[1] < 0.995 ? ' ' + Math.round(q[1] * 100) + '%' : ''); }).join(', ');
    if (inSec && c.ts.length) {
      var k = Math.max(0, Math.min(c.ts.length - 1, Math.floor((pt.y - (c.t0 + 8 - c.row)) / c.row))), t = c.ts[k];
      if (RS[t] && RS[t][i] != null && LEV[t][c.s0]) {
        var mvi = (LEV[t][i] / LEV[t][c.s0] - 1) * 100, pr = c.PXR[t], xr = c.tv === 'rsi' ? c.X(i) : c.both ? c.Xl(i) : null, xq = c.tv === 'px' ? c.X(i) : c.both ? c.Xr(i) : null;
        if (xr != null) o += '<circle cx="' + xr.toFixed(1) + '" cy="' + c.Yv(k, RS[t][i]).toFixed(1) + '" r="3" fill="var(--ink)" stroke="var(--surface)" stroke-width="1"/>';
        var tvp = null;
        if (xq != null && pr) {
          var yp = function (v) { return pr.mid - v / pr.big * (c.row - 2) / 2; }; tvp = pr.a + pr.b * i;
          o += '<circle cx="' + xq.toFixed(1) + '" cy="' + yp(mvi).toFixed(1) + '" r="3" fill="var(--ink)" stroke="var(--surface)" stroke-width="1"/>' +
               '<circle cx="' + xq.toFixed(1) + '" cy="' + yp(tvp).toFixed(1) + '" r="2.5" fill="none" stroke="var(--ink)" stroke-width="1.1"/>';
        }
        rows += '<br><b>' + esc(TNAME[t] || t) + '</b>: RSI ' + Math.round(RS[t][i]) + ' · move ' + pct(mvi) + (tvp != null ? ' <span class="mt-tl">· trend ' + pct(tvp) + '</span>' : '');
      }
    }
    g.innerHTML = o; tip.innerHTML = rows; tip.hidden = false;
    var bx = tbox.getBoundingClientRect(), tw = tip.offsetWidth, th = tip.offsetHeight, lx = ev.clientX - bx.left + 14, ly = ev.clientY - bx.top + 14;
    if (lx + tw > bx.width) lx = Math.max(0, ev.clientX - bx.left - tw - 14);
    if (ly + th > bx.height) ly = Math.max(0, ev.clientY - bx.top - th - 14);
    tip.style.left = lx + 'px'; tip.style.top = ly + 'px';
  }
  if (tbox) { tbox.addEventListener('pointermove', hvShow); tbox.addEventListener('pointerdown', hvShow); tbox.addEventListener('pointerleave', hvHide); }
  if (tbox) tbox.addEventListener('click', function (ev) {
    var b = ev.target.closest ? ev.target.closest('button[data-n], button[data-v]') : null; if (!b) return;
    if (b.hasAttribute('data-n')) { TN = +b.getAttribute('data-n'); try { localStorage.setItem('nibii-mclock-tn', String(TN)); } catch (e) {} }
    else { TV = b.getAttribute('data-v'); try { localStorage.setItem('nibii-mclock-tv', TV); } catch (e) {} }
    trendTile();
  });
  function hand(cx, cy, a, L, w, col, back) {
    var t = P(cx, cy, L, a), b = P(cx, cy, back || 3, a + 180);
    return '<line x1="' + f(b[0]) + '" y1="' + f(b[1]) + '" x2="' + f(t[0]) + '" y2="' + f(t[1]) + '" stroke="#000" stroke-width="' + (w + 1.6) + '" stroke-linecap="round"/>' +
      '<line x1="' + f(b[0]) + '" y1="' + f(b[1]) + '" x2="' + f(t[0]) + '" y2="' + f(t[1]) + '" stroke="' + col + '" stroke-width="' + w + '" stroke-linecap="round"/>';
  }
  function draw() {
    var o = '<svg viewBox="-132 -132 264 264" role="img" aria-label="Market chronograph on ' + esc(C.dates[cur]) + '">';
    o += '<circle r="128" fill="#26272b"/><circle r="123" fill="#34353a"/><circle r="119" fill="#15171c" stroke="#b8a06a" stroke-width="1.6"/>';
    for (var i = 0; i < 60; i++) {
      var a = 90 - i * 6, big = i % 5 === 0, p0 = P(0, 0, big ? 99 : 104, a), p1 = P(0, 0, 112, a);
      o += '<line x1="' + f(p0[0]) + '" y1="' + f(p0[1]) + '" x2="' + f(p1[0]) + '" y2="' + f(p1[1]) + '" stroke="' + moodCol(Math.sin(a * Math.PI / 180)) + '" stroke-width="' + (big ? 2.6 : 1.2) + '"/>';
    }
    o += '<text x="0" y="-86" text-anchor="middle" fill="#5fd38a" font-size="9" font-weight="700" font-family="Georgia,serif">GOOD</text>';
    o += '<text x="0" y="92" text-anchor="middle" fill="#ff6b6b" font-size="9" font-weight="700" font-family="Georgia,serif">FEAR</text>';
    o += '<text transform="translate(93,0) rotate(90)" text-anchor="middle" fill="#8b8f96" font-size="5.5" font-family="Georgia,serif">improving</text>';
    o += '<text transform="translate(-93,0) rotate(-90)" text-anchor="middle" fill="#8b8f96" font-size="5.5" font-family="Georgia,serif">worsening</text>';
    o += '<text x="0" y="-64" text-anchor="middle" fill="#b8a06a" font-size="6.5" font-weight="700" font-family="Georgia,serif" letter-spacing="0.6">MARKET CHRONOGRAPH</text>';
    o += '<text x="0" y="-56" text-anchor="middle" fill="#aaa" font-size="5.5" font-family="Georgia,serif">' + esc(fd(C.dates[cur])) + '</text>';
    var ma = C.mang[cur];
    if (ma != null) {   // the mood hand, under the small dials
      var tp = P(0, 0, 96, ma), l1 = P(0, 0, 3.6, ma + 90), tl = P(0, 0, 15, ma + 180), l2 = P(0, 0, 3.6, ma - 90);
      o += '<polygon points="' + [l1, tp, l2, tl].map(function (q) { return f(q[0]) + ',' + f(q[1]); }).join(' ') + '" fill="#f1ede2" fill-opacity="0.88" stroke="#000" stroke-width="0.8"/>';
      o += '<circle r="5" fill="#b8a06a"/><circle r="2" fill="#111"/>';
    }
    var spots = [[-44, -22], [44, -22], [-44, 40], [44, 40]];
    C.assets.forEach(function (A, k) {
      var cx = spots[k][0], cy = spots[k][1], R = 24, col = COL[A.key] || '#ccc';
      o += '<circle cx="' + cx + '" cy="' + cy + '" r="' + (R + 1) + '" fill="#15171c"/>';
      PH.forEach(function (q) {
        var a0 = P(cx, cy, R - 3.3, q[0]), a1 = P(cx, cy, R - 3.3, q[1] - 0.01);
        o += '<path d="M' + f(a0[0]) + ' ' + f(a0[1]) + ' A' + (R - 3.3) + ' ' + (R - 3.3) + ' 0 0 0 ' + f(a1[0]) + ' ' + f(a1[1]) + '" fill="none" stroke="' + q[3] + '" stroke-width="6.6"/>';
      });
      o += '<circle cx="' + cx + '" cy="' + cy + '" r="' + (R - 6.6) + '" fill="#0f1014"/><circle cx="' + cx + '" cy="' + cy + '" r="' + R + '" fill="none" stroke="#b8a06a" stroke-width="0.9"/>';
      for (var j = 0; j < 12; j++) { var u = P(cx, cy, R - 9, j * 30), v = P(cx, cy, R - 7.6, j * 30); o += '<line x1="' + f(u[0]) + '" y1="' + f(u[1]) + '" x2="' + f(v[0]) + '" y2="' + f(v[1]) + '" stroke="#555" stroke-width="0.6"/>'; }
      var d = A.d[cur], w = A.w[cur], m = A.m[cur], rd = rank(A, 'dr'), rw = rank(A, 'wr'), rm = rank(A, 'mr'), glow = '';
      [[m, rm, 0.8, '#ff5a5a'], [w, rw, 1.9, '#e6e1d3'], [d, rd, 3.2, col]].forEach(function (h) {
        if (h[0] == null) return;
        var L = len(h[1], R); o += hand(cx, cy, h[0], L, h[2], h[3]);
        if (far(h[1])) { var tp = P(cx, cy, L, h[0]);
          glow += '<circle cx="' + f(tp[0]) + '" cy="' + f(tp[1]) + '" r="4.2" fill="' + h[3] + '" fill-opacity="0.3"/><circle cx="' + f(tp[0]) + '" cy="' + f(tp[1]) + '" r="2" fill="' + h[3] + '" stroke="#fff" stroke-width="0.6"/>'; }
      });
      o += glow;
      o += '<circle cx="' + cx + '" cy="' + cy + '" r="2" fill="#b8a06a"/>';
      o += '<text x="' + cx + '" y="' + (cy + R + 7.5) + '" text-anchor="middle" fill="#eee" font-size="6.2" font-weight="700" font-family="Georgia,serif" stroke="#15171c" stroke-width="2.4" paint-order="stroke">' + esc(A.name.toUpperCase()) + '</text>';
    });
    // major news in the last 21 sessions: policy support (QE, cuts, rescues) vs shocks (war, crashes, hikes...)
    var lo = C.dates[Math.max(0, cur - 20)], hi = C.dates[cur];
    var NW = (C.news || []).filter(function (e) { return e[0] >= lo && e[0] <= hi; });
    var nUp = NW.filter(function (e) { return e[1] > 0; }).length, nDn = NW.length - nUp;
    o += '<text x="0" y="80" text-anchor="middle" font-size="5.6" font-weight="700" font-family="Georgia,serif" stroke="#15171c" stroke-width="2.2" paint-order="stroke">' +
      '<tspan fill="#8b8f96">NEWS </tspan>' + (NW.length ? '<tspan fill="#5fd38a">▲' + nUp + ' support</tspan><tspan fill="#8b8f96"> · </tspan><tspan fill="#ff6b6b">▼' + nDn + ' shock' + (nDn === 1 ? '' : 's') + '</tspan>' : '<tspan fill="#8b8f96">quiet</tspan>') + '</text>';
    o += '</svg>';
    document.getElementById('mclock-svg').innerHTML = o;
    var s = C.mood[cur], ds = C.dmood[cur], spy = C.assets.filter(function (A) { return A.key === 'SPY'; })[0];
    var mood = s == null ? '–' : s > 0.25 ? 'good' : s < -0.25 ? 'fearful' : 'neutral';
    var up = function (a) { return a != null && (ph(a)[2] === 'turning up' || ph(a)[2] === 'rallying'); };
    var line = '';
    if (spy && spy.d[cur] != null && spy.w[cur] != null) {
      var D_ = up(spy.d[cur]), W_ = up(spy.w[cur]);
      line = 'Stocks: daily <b>' + ph(spy.d[cur])[2] + '</b>, weekly <b>' + ph(spy.w[cur])[2] + '</b>' + (spy.m[cur] != null ? ', monthly <b>' + ph(spy.m[cur])[2] + '</b>' : '') +
        ' → ' + (D_ && W_ ? 'up on both scales' : D_ ? 'a bounce inside a bigger pullback' : W_ ? 'a dip inside a bigger uptrend' : 'a pullback on both scales') + '.';
    }
    var ext = [];
    C.assets.forEach(function (A) { [['dr', 'daily'], ['wr', 'weekly'], ['mr', 'monthly']].forEach(function (k) {
      var r = rank(A, k[0]); if (far(r)) ext.push(A.name + ' ' + k[1] + ' RSI ' + r.rsi + ' (' + (r.p <= 10 ? 'lowest ' + Math.max(1, Math.round(r.p)) : 'highest ' + Math.max(1, Math.round(100 - r.p))) + '% of its history)'); }); });
    var fear = C.assets.filter(function (A) { return A.key === 'GLD' || A.key === 'TLT'; }).some(function (A) { return up(A.d[cur]) || up(A.w[cur]); });
    document.getElementById('mclock-read').innerHTML = (s == null ? '' : 'Mood: <b style="color:' + moodCol(Math.max(-1, Math.min(1, s / 1.5))) + '">' + mood + ' (' + (s >= 0 ? '+' : '') + s.toFixed(2) + ')</b>, ' + (ds > 0 ? 'improving ▲' : 'worsening ▼') + '. ') + line +
      ' Fear trade (gold, long bonds): <b>' + (fear ? 'active' : 'fading') + '</b>.' +
      (ext.length ? ' <span class="mclock-ext">At an extreme: ' + ext.map(esc).join('; ') + '.</span>' : ' No hand at an extreme.');
    var falling = spy && spy.w[cur] != null && !up(spy.w[cur]);
    document.getElementById('mclock-news').innerHTML = (NW.length ? '<b>News, last month:</b> ' + NW.slice().reverse().map(function (e) {
        return '<span class="' + (e[1] > 0 ? 'nw-up' : 'nw-dn') + '">' + (e[1] > 0 ? '▲ ' : '▼ ') + esc(e[2]) + '</span> (' + esc(fd(e[0])) + ': ' + esc(e[3]) + ')'; }).join('; ') + '.'
      : '<b>News, last month:</b> no major support or shock events.') +
      (nUp && falling ? ' <span class="nw-sig">Policy support arriving while stocks’ weekly hand is falling: since 2000 the S&amp;P 500 was higher 3 months later in 25 of 32 such spells (avg +5.8%, vs +2.4% on any day); '
        + 'the misses were the 2001 and 2008 bear markets, where support came early and stocks kept falling.</span>'
      : nUp ? ' Support with stocks already rising: avg +3.6% over the next 3 months since 2000 (vs +2.4%).'
      : nDn ? ' Shocks alone have not moved the odds much: the S&amp;P 500 was higher 3 months later about 70% of the time, as on any day.' : '');
    var bright = { rallying: '#e0b84a', 'rolling over': '#f08a4b', falling: '#ef6a63', 'turning up': '#3fb950' };
    function cell(a, r) { if (a == null) return '<td>–</td>'; var q = ph(a)[2];
      var x = !r ? '' : '<span class="mclock-r' + (far(r) ? ' far' : '') + '">RSI ' + r.rsi + (r.p <= 10 ? ' · low ' + Math.max(1, Math.round(r.p)) + '%' : r.p >= 90 ? ' · high ' + Math.max(1, Math.round(100 - r.p)) + '%' : '') + '</span>';
      return '<td><span style="color:' + bright[q] + ';font-weight:600">' + q + '</span>' + x + '</td>'; }
    document.getElementById('mclock-tbl').innerHTML = '<thead><tr><th></th><th>daily</th><th>weekly</th><th>monthly</th></tr></thead><tbody>' +
      C.assets.map(function (A) { return '<tr><td><span style="color:' + (COL[A.key] || '#ccc') + '">●</span> ' + esc(A.name) + '</td>' + cell(A.d[cur], rank(A, 'dr')) + cell(A.w[cur], rank(A, 'wr')) + cell(A.m[cur], rank(A, 'mr')) + '</tr>'; }).join('') + '</tbody>';
    var inp = document.getElementById('mclock-date'); inp.value = C.dates[cur];
    trendTile();
  }
  var inp = document.getElementById('mclock-date');
  inp.min = C.dates[0]; inp.max = C.dates[N - 1];
  inp.addEventListener('change', function () { var v = inp.value, i = N - 1; while (i > 0 && C.dates[i] > v) i--; cur = i; draw(); });
  document.getElementById('mclock-prev').onclick = function () { if (cur > 0) { cur--; draw(); } };
  document.getElementById('mclock-next').onclick = function () { if (cur < N - 1) { cur++; draw(); } };
  document.getElementById('mclock-last').onclick = function () { cur = N - 1; draw(); };
  draw();
})();"""


def clock_html(scan):
    """Scanner page, just above the market events: the market chronograph (mtl/marketclock.py; information only).
    '' when the scan has none."""
    C = scan.get('marketClock') or {}
    if not C.get('dates') or len(C.get('assets') or []) < 4:
        return ''
    if C.get('trend') and 'plan' not in C['trend']:   # the plan's own value line for the trend tile (mtl/plan_history.py)
        try:
            sys.path.insert(0, ROOT)
            from mtl import plan_history as ph, marketclock as mc
            paper = (((scan.get('plan') or {}).get('paper') or {}).get('curve')) or []
            pv = ph.values(ph._load(ph.TRACK), ph._load(ph.LEDGER), paper)
            if pv:
                C = dict(C, trend=dict(C['trend'], plan=mc.bps(pv, C['dates'])))
        except Exception as e:   # noqa: BLE001 - information only: the tile shows the S&P 500 without it
            print(f'  clock plan line skipped: {e}', file=sys.stderr)
    if C.get('trend') and 'held' not in C['trend']:   # what the plan held (from the close of each date), for the tile's shading
        try:
            sys.path.insert(0, ROOT)
            from mtl import plan_history as ph
            first = C['dates'][0]
            tl = [[f, *[round(x, 3) for x in sh]] for f, sh in ph.load()]
            C = dict(C, trend=dict(C['trend'], held=[r for i, r in enumerate(tl) if i + 1 == len(tl) or tl[i + 1][0] > first]))
        except Exception as e:   # noqa: BLE001 - information only: the tile draws without the shading
            print(f'  clock holdings skipped: {e}', file=sys.stderr)
    if 'news' not in C:   # the major events (mtl/events.py) that read as policy support or a shock, for the news line
        try:
            sys.path.insert(0, ROOT)
            from mtl import events as ev, marketclock as mc
            C = dict(C, news=mc.news(ev.load()['events']))
        except (OSError, ValueError, KeyError, ImportError):
            pass
    js = json.dumps(C, separators=(',', ':')).replace('</', '<\\/')
    return ('  <p class="section-label">Market chronograph <span class="hint">where stocks, gold, long bonds and crude oil sit in their cycle, '
            'on three time scales, and the market’s mood · information only</span></p>\n'
            '  <div class="card mclock"><div class="mclock-ctl"><button type="button" class="bt" id="mclock-prev" aria-label="Previous session">◀</button>'
            '<input type="date" id="mclock-date" aria-label="Date"><button type="button" class="bt" id="mclock-next" aria-label="Next session">▶</button>'
            '<button type="button" class="bt" id="mclock-last">Latest</button></div>'
            '<div class="mclock-main"><div id="mclock-svg"></div><div class="mclock-trend" id="mclock-trend"></div></div>'
            '<p class="mclock-read" id="mclock-read"></p><p class="mclock-news" id="mclock-news"></p><table class="mclock-tbl" id="mclock-tbl"></table>'
            '<p class="mclock-key">The big hand is the market’s mood: up = good sentiment (stocks and oil rising while gold and bonds fall), down = fear '
            '(the reverse); right = improving, left = worsening. Each small dial is one market: thick coloured hand = daily, silver hand = weekly, '
            'thin red hand = monthly. A hand’s length shows how stretched its RSI is against that market’s own history since 2000: '
            'short = an ordinary reading, reaching the coloured ring = near its highest or lowest; a glowing tip = in its top or bottom 10%. Hands travel clockwise round the same cycle: turning up (green) → rallying (yellow) → rolling over (orange) → '
            'falling (red). Cycle = the 14-day RSI’s level and its recent change on that time scale. Any session back to Aug 2000 can be picked '
            '(gold futures stand in for the gold fund before Nov 2004, a long-term Treasury fund for the bond fund before Jul 2002; '
            'gold’s and crude’s monthly hands start late 2001). NEWS counts the major events of the last month that read as policy '
            'support (QE, Fed cuts, rescues, trade relief) or a shock (war, crashes, bank failures, Fed hikes, oil and debt shocks), '
            'from the market events list. The tile beside the clock: the plan and the S&amp;P 500 over the chosen window ending on the clock’s '
            'date (dashed = straight-line trend), shaded by what the plan held (the strip under them; “holding now” = after the latest close), then each sector’s RSI as heat ridges (green under 30, slate in the middle, amber rising, '
            'red over 70), highest on top, with its price move over the window; Price switches the sectors to their price moves from the '
            'window’s start (green above it, red below, each row on its own scale, dashed = straight-line trend), biggest gain on top; Both shows the two side by side. Hover over (or touch) the tile for the date, each line’s and its trend line’s value, what the plan held and the row’s sector. The last rows (in their plan-held colours): gold (gold futures before the fund), '
            'long bonds (a long-term Treasury fund before TLT) and managed futures (DBMF, from May 2019).</p></div>\n'
            f'  <script type="application/json" id="mclock-data">{js}</script>\n  <script>{CLOCK_JS}</script>\n')


NFW_CSS = """.nfw table { width: 100%; border-collapse: collapse; font-size: 0.8rem; }
.nfw th { text-align: right; color: var(--muted); font-weight: 600; font-size: 0.72rem; border-bottom: 1px solid var(--hairline);
  padding: 4px; text-transform: none; letter-spacing: 0; white-space: normal; }
.nfw td { text-align: right; border-bottom: 1px solid var(--hairline); padding: 5px 4px; white-space: nowrap; }
.nfw th:first-child, .nfw td:first-child { text-align: left; white-space: normal; }
.nfw td small { display: block; color: var(--muted); font-size: 0.72rem; }
.nfw .v-ok { color: var(--pos); font-weight: 600; } .nfw .v-no { color: var(--neg); font-weight: 600; }
.nfw .nfw-last { margin: 0 0 8px; font-size: 0.85rem; color: var(--ink-2); }
.nfw .nfw-note { color: var(--muted); font-size: 0.78rem; line-height: 1.45; margin: 8px 0 0; }
.nfw table.nfw-log td:nth-child(2), .nfw table.nfw-log td:nth-child(3) { white-space: normal; text-align: left; }
.nfw table.nfw-log td:nth-child(2) { color: var(--muted); } .nfw table.nfw-log th:nth-child(2), .nfw table.nfw-log th:nth-child(3) { text-align: left; }
.nfw table.nfw-log td:first-child { white-space: nowrap; }
@media (max-width: 560px) {
  .nfw table, .nfw tbody { display: block; } .nfw thead { display: none; }
  .nfw tr { display: grid; grid-template-columns: repeat(4, 1fr); gap: 2px 10px; padding: 8px 0; border-bottom: 1px solid var(--hairline); }
  .nfw td { border: 0; padding: 0; text-align: left !important; }
  .nfw td:first-child { grid-column: 1 / -1; margin-bottom: 3px; }
  .nfw td[data-l]::before { content: attr(data-l); display: block; color: var(--muted); font-size: 0.68rem; }
  .nfw table.nfw-log tr { grid-template-columns: 2fr 1fr 1fr; }
  .nfw table.nfw-log td:first-child { margin: 0; font-weight: 600; }
  .nfw table.nfw-log td:nth-child(2) { grid-column: 1 / -1; margin-bottom: 3px; }
}"""


FORWARD_PATH = os.path.join(ROOT, 'docs', 'forward.html')
NFW_NAMES = {'SPY': 'S&P 500', 'QQQ': 'Nasdaq-100', 'GLD': 'gold', 'TLT': 'long Treasuries'}


def _nfw_load(path=None):
    try:
        with open(path or NEWS_FWD_PATH) as fh:
            D = json.load(fh)
    except (OSError, ValueError):
        return None
    return D if (D.get('summary') or {}).get('rows') else None


def _nfw_when(h):
    return 'next day' if h == 1 else 'over the next week' if h == 5 else f'over the next {h} days'


def _nfw_said(c):
    """One call in plain words: 'long Treasuries up next day'."""
    a = NFW_NAMES.get(c['asset'], c['asset'])
    return (f"{a} to move more than usual {_nfw_when(c['h'])}" if c['call'] == 'big' else
            f"{a} {'up' if c['call'] > 0 else 'down'} {_nfw_when(c['h'])}")


def _nfw_last(D):
    days = D.get('days') or []
    if not days:
        return ''
    d0 = days[-1]
    said = {}
    for c in (c for c in D.get('calls', []) if c['d'] == d0['d']):
        said[_nfw_said(c)] = said.get(_nfw_said(c), 0) + 1
    dt = date.fromisoformat(d0['d']).strftime('%a %b %-d')
    what = ('; '.join(html.escape(k) + (f' ({n} guesses)' if n > 1 else '') for k, n in said.items()) if said
            else 'none of the guesses fired')
    return f'<p class="nfw-last"><b>Latest calls</b> ({dt}, from {d0["n"]} news items): {what}.</p>'


def news_forward_html(path=None):
    """Scanner page: the news forward test in brief (data/news_forward.json, mtl/news_forward.py): the latest
    night's calls and the tally so far, with the full scoreboard on docs/forward.html. '' without the file."""
    D = _nfw_load(path)
    if not D:
        return ''
    rows = D['summary']['rows']
    n = sum(r['n'] for r in rows)
    hits = sum(r['hits'] for r in rows)
    held = [r['text'] for r in rows if r['verdict'] == 'holding up']
    ready = sum(1 for r in rows if r['verdict'] != 'too few')
    if held:
        tally = f'Holding up so far: {html.escape("; ".join(held))}.'
    elif n:
        tally = (f'{n} calls scored so far, {hits} right ({round(hits / n * 100)}%). '
                 + (f'{ready} of {len(rows)} guesses have enough calls to judge; none is holding up.' if ready else
                    f'No guess has the {D.get("minN", 20)} scored calls it needs to be judged yet.'))
    else:
        tally = f'No calls scored yet; each guess needs {D.get("minN", 20)} before it can be judged.'
    return ('<section id="news-forward"><p class="section-label">News forward test <span class="hint">fixed guesses '
            'about what follows the news, scored only afterwards · <a href="forward.html">all forward tests →</a></span></p>\n'
            f'  <div class="card nfw">{_nfw_last(D)}<p class="nfw-note">{tally} Information only; the plan does not '
            'trade on it.</p></div></section>\n')


def news_forward_full(path=None, log_rows=200):
    """docs/forward.html's body: the latest calls, the scoreboard (each guess's record, hit rate, p and verdict),
    every call newest first, and where the guesses came from. '' without the file."""
    D = _nfw_load(path)
    if not D:
        return ''
    S = D['summary']
    rows = S['rows']
    pct = lambda x: '–' if x is None else '0.0%' if round(x * 100, 2) == 0 else f"{x * 100:+.2f}%".replace('-', '−')
    body = []
    for r in rows:
        v = r['verdict']
        cls = ' class="v-ok"' if v == 'holding up' else ' class="v-no"' if v.startswith('the reverse') else ''
        rate = '–' if r['rate'] is None else f"{round(r['rate'] * 100)}%"
        body.append(f'<tr><td>{html.escape(r["text"])}</td><td data-l="Right">{r["hits"]}/{r["n"]}<small>{r["calls"] - r["n"]} waiting</small></td>'
                    f'<td data-l="Hit rate">{rate}<small>p {r["p"]:.2f}</small></td><td data-l="Avg move">{pct(r.get("avg"))}</td>'
                    f'<td data-l="Verdict"{cls}>{html.escape(v)}</td></tr>')
    started = date.fromisoformat(D.get('started', '2026-10-31')).strftime('%b %-d, %Y')
    note = (f'<p class="nfw-note">Each guess was fixed on {started} and is written down each night before the next open, '
            f'then scored on the sessions that follow; nothing is filled in afterwards. Right: calls where the market moved '
            f'the called way (for the busy-day guess: moved more than its typical day), out of those scored. p: the chance '
            f'of a record this far from half by coin flips. A guess counts as holding up only after {D.get("minN", 20)} '
            f'scored calls with p under {S.get("bar", 0.005):.3f} (0.05 split over {len(rows)} guesses, so one lucky pass '
            'doesn\'t count). Information only; the plan does not trade on it.</p>')
    board = ('<section id="scoreboard"><p class="section-label">Scoreboard</p>\n'
             f'  <div class="card nfw">{_nfw_last(D)}<div class="tablebox" style="border:0;background:none"><table><thead><tr>'
             '<th>Guess</th><th>Right</th><th>Hit rate</th><th>Avg move the called way</th><th>Verdict</th></tr></thead><tbody>'
             + ''.join(body) + f'</tbody></table></div>{note}</div></section>\n')
    text = {g['id']: g['text'] for g in D.get('guesses', [])}
    calls = sorted(D.get('calls', []), key=lambda c: (c['d'], c['id']), reverse=True)[:log_rows]
    log = []
    for c in calls:
        dt = date.fromisoformat(c['d']).strftime('%b %-d')
        if 'hit' in c:
            res = f'{pct(c["res"])}'
            ok = '<span class="pos">✓</span>' if c['hit'] else '<span class="neg">✗</span>'
        else:
            res, ok = '–', '<span class="muted">waiting</span>'
        log.append(f'<tr><td>{dt}</td><td>{html.escape(text.get(c["id"], c["id"]))}</td><td data-l="Call">{html.escape(_nfw_said(c))}</td>'
                   f'<td data-l="Move">{res}</td><td data-l="Right?">{ok}</td></tr>')
    calls_html = ('<section id="calls"><p class="section-label">Every call <span class="hint">newest first · the move is '
                  'from that day\'s close to the close the call is scored on</span></p>\n'
                  '  <div class="card nfw"><div class="tablebox" style="border:0;background:none"><table class="nfw-log"><thead><tr>'
                  '<th>Day</th><th>Guess</th><th>Call</th><th>Move</th><th>Right?</th></tr></thead><tbody>'
                  + ''.join(log) + '</tbody></table></div></div></section>\n') if log else ''
    why = ('<section id="why"><p class="section-label">Where the guesses came from</p>\n'
           '  <div class="card nfw"><p class="nfw-note" style="margin:0">Before this test, the news log (Aug 5 – Oct 30, 2026, '
           '62 trading days) was checked against the S&amp;P 500, the Nasdaq-100, gold and long Treasuries: the day of the news, '
           'the opening gap and the next 1–5 days. Of 102 checks, 8 passed where about 5 would pass by luck. The strongest '
           '(upbeat news days followed by lower bonds and gold the next day) went the other way over the 20 years before, '
           'and a striking one in the major-events list since 2000 (bonds giving back their jump the day after a news-driven '
           'sell-off) disappeared when the events were picked by something visible on the day rather than with hindsight. '
           'News written after the fact can\'t be tested by looking back, so the most promising ideas were fixed as these ten '
           'guesses and are now scored only on what comes next.</p></div></section>\n')
    return board + calls_html + why


REV_FWD_PATH = os.path.join(ROOT, 'data', 'revisions_forward.json')


def revisions_forward_html(path=None):
    """docs/forward.html: the analyst-revisions forward test (data/revisions_forward.json, mtl/revisions_forward.py):
    each guess's record and every Friday's call. '' without the file."""
    try:
        with open(path or REV_FWD_PATH) as fh:
            D = json.load(fh)
    except (OSError, ValueError):
        return ''
    S = D.get('summary') or {}
    rows = S.get('rows') or []
    if not rows:
        return ''
    pct = lambda x: '–' if x is None else '0.0%' if round(x * 100, 2) == 0 else f"{x * 100:+.2f}%".replace('-', '−')
    body = []
    for r in rows:
        v = r['verdict']
        cls = ' class="v-ok"' if v == 'holding up' else ' class="v-no"' if v.startswith('the reverse') else ''
        rate = '–' if r['rate'] is None else f"{round(r['rate'] * 100)}%"
        body.append(f'<tr><td>{html.escape(r["text"])}</td><td data-l="Right">{r["hits"]}/{r["n"]}<small>{r["calls"] - r["n"]} waiting</small></td>'
                    f'<td data-l="Hit rate">{rate}<small>p {r["p"]:.2f}</small></td><td data-l="Avg edge">{pct(r.get("avg"))}</td>'
                    f'<td data-l="Verdict"{cls}>{html.escape(v)}</td></tr>')
    short = {'top25': 'Top 25: bigger rises vs the rest', 'top10': 'Top 10: bigger rises vs the rest', 'cut': 'Estimates cut vs the S&P 500'}
    log = []
    for w in reversed(D.get('weeks') or []):
        dt = date.fromisoformat(w['d']).strftime('%b %-d')
        for gid, c in w['calls'].items():
            if not c:
                continue
            if 'hit' in c:
                res = f"{pct(c['a'])} vs {pct(c['b'])}"
                ok = '<span class="pos">✓</span>' if c['hit'] else '<span class="neg">✗</span>'
            else:
                res, ok = '–', '<span class="muted">waiting</span>'
            grp = f"{c['n_a']} stocks" if gid == 'cut' else f"{c['n_a']} vs {c['n_b']} stocks"
            log.append(f'<tr><td>{dt}</td><td>{html.escape(short.get(gid, gid))}</td><td data-l="Groups">{grp}</td>'
                       f'<td data-l="4 weeks">{res}</td><td data-l="Right?">{ok}</td></tr>')
    note = (f'<p class="nfw-note">Every signal Friday the scanner saves analysts\' estimate changes for the 25 strongest '
            f'stocks, at the time, so each Friday is a guess made before the outcome. Each guess is scored once per Friday, '
            f'{D.get("h", 20)} sessions (about 4 weeks) after that Friday\'s close, equal weight within each group. Avg edge: '
            f'how much the group called to do better did better, on average. A guess counts as holding up only after '
            f'{D.get("minN", 20)} scored Fridays with p under {S.get("bar", 0.0167):.3f} (0.05 split over {len(rows)} guesses). '
            'Estimate changes and price strength are fairly separate reasons, which is why this is worth checking. '
            'Information only; the plan does not trade on it.</p>')
    return ('<section id="revisions"><p class="section-label">Analyst estimate revisions <span class="hint">do the strongest '
            'stocks with the biggest rises in earnings estimates beat the others?</span></p>\n'
            '  <div class="card nfw"><div class="tablebox" style="border:0;background:none"><table><thead><tr><th>Guess</th>'
            '<th>Right</th><th>Hit rate</th><th>Avg edge</th><th>Verdict</th></tr></thead><tbody>' + ''.join(body)
            + '</tbody></table></div>' + (f'<div class="tablebox" style="border:0;background:none;margin-top:12px"><table class="nfw-log">'
            '<thead><tr><th>Friday</th><th>Guess</th><th>Groups</th><th>4 weeks</th><th>Right?</th></tr></thead><tbody>'
            + ''.join(log) + '</tbody></table></div>' if log else '') + f'{note}</div></section>\n')


RATES_FWD_PATH = os.path.join(ROOT, 'data', 'rates_forward.json')


def rates_forward_html(path=None):
    """docs/forward.html: the rates model forward test (data/rates_forward.json, mtl/rates_forward.py): each month's
    pick against the plan-style rule and SPY, and the running totals. '' without the file."""
    try:
        with open(path or RATES_FWD_PATH) as fh:
            D = json.load(fh)
    except (OSError, ValueError):
        return ''
    ms = D.get('months') or []
    if not ms:
        return ''
    S = D.get('summary') or {}
    nm = {'SPY': 'S&P 500', 'GLD': 'gold', 'TLT': 'long Treasuries', 'CASH': 'cash'}
    pct = lambda x: '–' if x is None else '0.0%' if round(x * 100, 1) == 0 else f"{x * 100:+.1f}%".replace('-', '−')
    rows = []
    for m in reversed(ms):
        mon = date.fromisoformat(m['d']) + timedelta(days=5)
        lab = mon.strftime('%B %Y')
        if 'model' in m:
            won = m['pick'] != m.get('rule') and m['model'] > (m.get('ruleRet') or 0)
            lost = m['pick'] != m.get('rule') and not won
            mark = '<span class="pos">✓</span>' if won else '<span class="neg">✗</span>' if lost else '<span class="muted">same pick</span>'
            res = (f'<td data-l="Model">{pct(m["model"])}</td><td data-l="Rule">{pct(m.get("ruleRet"))}</td>'
                   f'<td data-l="S&amp;P 500">{pct(m.get("spy"))}</td><td data-l="Model ahead?">{mark}</td>')
        else:
            res = '<td data-l="Model">–</td><td data-l="Rule">–</td><td data-l="S&amp;P 500">–</td><td data-l="Model ahead?"><span class="muted">waiting</span></td>'
        rows.append(f'<tr><td>{lab}</td><td data-l="Model picks">{html.escape(nm.get(m["pick"], m["pick"]))}</td>'
                    f'<td data-l="Rule picks">{html.escape(nm.get(m.get("rule"), m.get("rule") or "–"))}</td>{res}</tr>')
    tot = (f'Scored months: {S.get("n", 0)}. Since the start the model made {pct(S.get("model"))}, the rule {pct(S.get("rule"))} and '
           f'the S&amp;P 500 {pct(S.get("spy"))}; in the {S.get("differ", 0)} months their picks differed, the model came out ahead '
           f'{S.get("beat", 0)} times. Verdict: {html.escape(S.get("verdict", "too few"))}'
           + (f' (judged after {D.get("minN", 24)} scored months).' if S.get('verdict') == 'too few' else '.')) if S.get('n') else \
        'No month scored yet: each pick is scored at the next month-end.'
    note = ('<p class="nfw-note">Each month-end, a model of the 10-year Treasury yield (its level, its 3-month change and the gap to '
            'the 3-month yield), trained only on earlier months, picks the S&amp;P 500, gold, long Treasuries or cash for the next '
            'month; the rule is SPY while it is above its 150-day average, else the stronger of gold and bonds over 3 months. '
            'Logged before the next open and scored a month later. It came from a search of 3,303 combinations of market data '
            'where the 10-year yield stood out, but that was found by looking at the same years, so only months to come count. '
            'Information only; the plan does not trade on it.</p>')
    return ('<section id="rates"><p class="section-label">Rates model <span class="hint">does the 10-year yield know where to '
            'be next month?</span></p>\n  <div class="card nfw"><p class="nfw-last">' + tot + '</p>'
            '<div class="tablebox" style="border:0;background:none"><table class="nfw-log"><thead><tr><th>Month</th><th>Model picks</th>'
            '<th>Rule picks</th><th>Model</th><th>Rule</th><th>S&amp;P 500</th><th>Model ahead?</th></tr></thead><tbody>'
            + ''.join(rows) + '</tbody></table></div>' + note + '</div></section>\n')


def forward_page(path=None, rev_path=None, rates_path=None):
    """docs/forward.html: the forward tests: the news guesses (scoreboard, every call, where they came from) and the
    analyst-revisions guesses."""
    news = news_forward_full(path) or '<p class="note">No news calls written yet: the first are written after the next close.</p>'
    rev = revisions_forward_html(rev_path)
    rev += rates_forward_html(rates_path)
    body = news.replace('<p class="section-label">Scoreboard</p>', '<p class="section-label">News: scoreboard</p>', 1) \
        .replace('<p class="section-label">Every call ', '<p class="section-label">News: every call ', 1)
    if rev:
        body = body.replace('<section id="why">', rev + '<section id="why">', 1) if '<section id="why">' in body else body + rev
    return side_page('Forward Tests', 'Forward tests',
                     'Fixed guesses about what comes next, written down before the outcome and scored only afterwards: what '
                     'follows the news, whether rising earnings estimates help pick the stronger stocks, and whether the 10-year yield knows '
                     'where to be next month. Information only: '
                     'the plan does not trade on anything here.', body, NFW_CSS)


CROWD_HIST_PATH = os.path.join(ROOT, 'data', 'crowding_history.json')
CWH_CSS = """.cwh td, .cwh th { white-space: normal; vertical-align: top; font-size: 0.8rem; }
.cwh td small { display: block; color: var(--muted); font-size: 0.72rem; }
.cwh td.now { background: var(--surface-2); }
.cwh .sig { font-weight: 600; } .cwh .sig.pos { color: var(--pos); } .cwh .sig.neg { color: var(--neg); }
.cw { min-width: 0; } .cw td, .cw th { vertical-align: middle; }
.cw .cw-cell { width: 58%; }
.cw-bar { position: relative; display: block; height: 10px; border-radius: 5px; background: var(--hairline); margin: 2px 0 4px; }
.cw-zone { position: absolute; top: 0; bottom: 0; width: 10%; opacity: .35; }
.cw-zone.l { left: 0; border-radius: 5px 0 0 5px; background: var(--accent); } .cw-zone.r { right: 0; border-radius: 0 5px 5px 0; background: var(--neg); }
.cw-dot { position: absolute; top: -3px; width: 6px; height: 16px; margin-left: -3px; border-radius: 3px; }
.cw-read { font-size: 0.78rem; } .cw-lab { color: var(--muted); } .cw-mv { color: var(--muted); font-size: 0.72rem; }
.cw-ends { display: flex; justify-content: space-between; gap: 10px; font-weight: 600; font-size: 0.64rem; }
.cw .cw-bar { margin-right: 4px; }
.plain { margin: 0 0 10px; padding: 10px 12px; border-radius: 10px; background: var(--surface-2); border-left: 3px solid var(--accent); font-size: 0.9rem; line-height: 1.5; }
.cw-meant { margin: 8px 0 0; padding-left: 18px; font-size: 0.84rem; line-height: 1.45; } .cw-meant li { margin: 4px 0; }
details.cw-more { margin-top: 10px; } details.cw-more summary { cursor: pointer; font-weight: 600; font-size: 0.86rem; }"""
CWH_READS = (('long', 'While crowded long'), ('short', 'While crowded short'))


def crowding_history_html(G=None, path=None):
    """Under the crowding gauge, folded away: what followed each market's crowded spells since 2000
    (data/crowding_history.json, mtl/crowding_history.py) at 3 months: how many spells beat the market's normal 3-month
    move, and the typical move against the normal one. Today's crowded markets are shaded. '' without the file."""
    try:
        with open(path or CROWD_HIST_PATH) as fh:
            D = json.load(fh)
    except (OSError, ValueError):
        return ''
    M = D.get('markets') or {}
    if not M:
        return ''
    now = {r['name']: r.get('flag') for r in (G or {}).get('rows', [])}
    sg = lambda x: '–' if x is None else '0.0%' if round(x * 100, 1) == 0 else f"{x * 100:+.1f}%".replace('-', '−')
    passed, cells_n = [], 0

    def cell(name, key, read, normal):
        nonlocal cells_n
        c = read.get('3')
        if not c:
            return '<td>–</td>'
        cells_n += 1
        sig = c['p'] < 0.05
        if sig:
            passed.append(f"{name} {dict(CWH_READS)[key].lower()}")
        cls = ' pos' if c['beat'] * 2 > c['n'] else ' neg' if c['beat'] * 2 < c['n'] else ''
        beat = f'<span class="sig{cls}">{c["beat"]} of {c["n"]}{" ✓" if sig else ""}</span>'
        shade = ' class="now"' if now.get(name) == key else ''
        return f'<td{shade}>{beat} beat normal<small>typical {sg(c["typ"])} (normal {sg(normal)})</small></td>'

    rows = []
    for name, m in M.items():
        nm = (m.get('normal') or {}).get('3')
        rows.append(f'<tr><td class="l">{html.escape(name)}</td>' + ''.join(cell(name, k, m.get(k) or {}, nm) for k, _ in CWH_READS) + '</tr>')
    head = ''.join(f'<th class="l">{lab}</th>' for _, lab in CWH_READS)
    passing = ('Unlikely to be luck: ' + '; '.join(passed) + '.') if passed else 'None is clearly more than luck.'
    return (f'<details class="cw-more"><summary>Market by market: what followed crowded spells since {D.get("since", "2000")[:4]}</summary>'
            '<p class="note">Each crowded spell counted once (weeks less than 9 weeks apart are one spell). Each cell: how many '
            'spells were followed by a better 3 months than the market\'s normal 3 months, and the typical 3-month move. '
            'Shaded: where a market stands now.</p>'
            f'<div class="tablebox"><table class="cwh"><thead><tr><th class="l">Market</th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
            f'<p class="note">✓ = unlikely to be luck (sign test). With {cells_n} figures here, about {max(1, round(cells_n * 0.05))} could pass '
            f'by luck alone. {passing} Spells ending after a long run added little (too few cases). Context, not a timing signal.</p></details>')


def widenet_html(scan):
    """The "Wide net" watch (information only, mtl/widenet.py): the strongest of about 40 assets the plan never holds,
    scored like the plan scores stocks, with a flag for a fresh breakout after a base. '' when the scan has none."""
    W = ((scan.get('plan') or {}).get('auto') or {}).get('wideNet')
    if not W or not W.get('rows'):
        return ''

    def flags(r):
        return ((' <span class="tag buy">Breakout after a base</span>' if r.get('breakout') else '')
                + (' <span class="tag">Near 52w high</span>' if r.get('nearHigh') and not r.get('breakout') else ''))
    rows = ''.join(
        f'<tr><td class="num">{i}</td><td class="l"><b>{_e(r["t"])}</b> <span class="muted">{_e(r["name"])}</span>{flags(r)}</td>'
        f'<td class="num {_tone(r["score"])}">{_p(r["score"], 0)}</td>'
        f'<td class="num">{"yes" if r.get("beats") else "no"}</td>'
        f'<td class="num hide-sm {_tone(r.get("r1m"))}">{_p(r.get("r1m"), 1)}</td>'
        f'<td class="num">{_p(r.get("offHigh"), 1)}</td></tr>'
        for i, r in enumerate(W['rows'], 1))
    shown = {r['t'] for r in W['rows']}
    extra = [r for r in W.get('breakouts') or [] if r['t'] not in shown]
    brk = ('<p class="note"><b>Also breaking out after a base:</b> '
           + ' · '.join(f'{_e(r["t"])} ({_e(r["name"])}, {_p(r["score"], 0)})' for r in extra) + '</p>') if extra else ''
    return ('<section id="widenet"><p class="section-label">Wide net <span class="hint">information only · the strongest of '
            f'{W.get("n", 0)} assets the plan never holds · close of {_e(W.get("asOf"))}</span></p>'
            '<div class="tablebox"><table><thead><tr><th>#</th><th class="l">Asset</th>'
            '<th title="Gain from 6 months ago to 1 month ago, the score the plan uses for stocks">6m score</th>'
            f'<th title="Score above SPY\'s ({_p(W.get("spyScore"), 0)}) and above zero">Beats SPY</th>'
            '<th class="hide-sm">Last month</th><th>Off 52w high</th>'
            f'</tr></thead><tbody>{rows}</tbody></table></div>' + brk +
            '<p class="note">Metals, energy, farm goods, sector and theme funds, country funds, currencies, real estate and bitcoin '
            '(IBIT), ranked the way the plan ranks stocks. <b>Breakout after a base</b> = its first new 52-week closing high after '
            'at least 3 months without one, in the last week: the kind of start big runs share. The plan never buys these. '
            'As a "wild card" fifth slot (20% in the strongest each week) it made 42.3% a year from 2000 against 44.4% for the plan, '
            'with a smaller worst drop (−27% against −32%); the best version only beat it on risk thanks to bitcoin in 2017. '
            'So this is a list to look at, not a trade.</p></section>\n')


def issues_html(scan, entries=None, today=None, show=ISSUES_SHOW):
    """The "Issues (last 2 weeks)" card at the bottom of the page: the newest `show` issues, each cut to two lines,
    so the card's height has a fixed ceiling; the full list is on docs/issues.html."""
    rows = issue_rows(scan, entries, today)
    src = '<a href="https://github.com/danreed001-droid/NIBII/issues" target="_blank" rel="noopener">GitHub issues</a>'
    if rows:
        items = ''.join(f'<li><div class="clamp"><span class="when">{_e(d_)}</span>{_e(t_)}</div></li>' for d_, t_ in rows[:show])
        more = (f'<p class="more"><a href="issues.html">+ {len(rows) - show} more · see all →</a></p>'
                if len(rows) > show else '')
        body = f'<ul>{items}</ul>{more}'
    else:
        body = '<p class="note"><span class="ok">✓ No issues in the last 2 weeks.</span> Every nightly run finished and its data checked out.</p>'
    return ('<section id="issues"><p class="section-label">Issues <span class="hint">last 2 weeks · '
            '<a href="issues.html">issues page →</a></span></p>'
            '<div class="card issues-card">' + body +
            f'<p class="note">Data problems and failed runs were also sent to you as {src} when they happened. Data problems '
            'are listed by the close they were found on, a failed run by the day it ran; older ones drop off after 14 days.</p>'
            '</div></section>\n')


def issues_page(scan, entries=None, today=None):
    """docs/issues.html: every issue from the last 2 weeks, in full (the scanner page shows the newest few)."""
    rows = issue_rows(scan, entries, today)
    items = ''.join(f'<li><span class="when">{_e(d_)}</span>{_e(t_)}</li>' for d_, t_ in rows) or \
        '<li><span class="ok">✓ No issues in the last 2 weeks.</span></li>'
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex"><title>Scanner Issues</title>
<style>
:root {{ --bg: #fbfaf7; --ink: #1d1c1a; --muted: #6f6d67; --line: #e1e0d9; --pos: #0a8f0a; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg: #161615; --ink: #ecebe6; --muted: #98968f; --line: #2c2c2a; --pos: #3fbf5f; }} }}
:root[data-theme="dark"] {{ --bg: #161615; --ink: #ecebe6; --muted: #98968f; --line: #2c2c2a; --pos: #3fbf5f; }}
body {{ margin: 0; background: var(--bg); color: var(--ink); font: 15px/1.5 -apple-system, system-ui, "Segoe UI", sans-serif; }}
.wrap {{ max-width: 760px; margin: 0 auto; padding: 18px 16px 48px; }}
.nav a {{ color: var(--muted); text-decoration: none; font-size: 0.85rem; }}
h1 {{ font-size: 1.6rem; margin: 10px 0 6px; }} p.note {{ color: var(--muted); font-size: 0.86rem; }}
ul {{ list-style: none; padding: 0; margin: 12px 0 0; }}
li {{ padding: 9px 0; border-top: 1px solid var(--line); font-size: 0.9rem; }} li:first-child {{ border-top: 0; }}
.when {{ color: var(--muted); font-size: 0.78rem; margin-right: 8px; white-space: nowrap; }} .ok {{ color: var(--pos); font-weight: 600; }}
</style></head><body><div class="wrap">
<div class="nav"><a href="scanner.html">← Top 5 Strongest</a></div>
<h1>Issues, last 2 weeks</h1>
<p class="note">{f"{len(rows)} issue{'' if len(rows) == 1 else 's'}, newest first: d" if rows else 'D'}ata problems are listed by the close they were
found on, a failed run by the day it ran. Older ones drop off after 14 days.</p>
<ul>{items}</ul>
</div></body></html>
'''


STRESS_PATH = os.path.join(ROOT, 'docs', 'stress.html')
DOM_CSS = '''.dom { font-size: 0.86rem; }
.dom p { margin: 0; }
.dom .dom-now b { font-weight: 600; }
.dom .dom-chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 8px 0 10px; }
.dom .chip { font-size: 0.76rem; background: var(--surface-2); color: var(--muted); border: 1px solid transparent; border-radius: 6px; padding: 2px 7px; white-space: nowrap; }
.dom .chip.on { color: var(--ink); border-color: var(--neg); }
.dom .chip small { opacity: 0.75; }
.dom .sub { color: var(--muted); font-size: 0.78rem; line-height: 1.45; margin-top: 10px; }
.dom table { width: 100%; border-collapse: collapse; font-size: 0.8rem; margin-top: 4px; }
.dom th { text-align: right; color: var(--muted); font-weight: 600; font-size: 0.72rem; border-bottom: 1px solid var(--hairline); padding: 3px 4px; }
.dom td { text-align: right; border-bottom: 1px solid var(--hairline); padding: 4px; }
.dom th:first-child, .dom td:first-child { text-align: left; }
.dom tr.now td { font-weight: 600; color: var(--ink); background: var(--surface-2); }
.dom .m { border-top: 1px solid var(--hairline); padding: 7px 0; }
.dom .m .when { font-weight: 600; margin-right: 6px; }
.dom .m .what, .dom .m .next { color: var(--muted); font-size: 0.78rem; line-height: 1.45; }
.dom .m .next b { font-weight: 600; color: var(--ink); } .dom .m .next b.neg { color: var(--neg); } .dom .m .next b.pos { color: var(--pos); }
.dom .note { color: var(--muted); font-size: 0.78rem; line-height: 1.45; border-top: 1px solid var(--hairline); padding-top: 8px; margin-top: 2px; }
.dom th { text-transform: none; letter-spacing: 0; white-space: normal; }
.dom table.exp td { white-space: normal; } .dom table.exp td:first-child { width: 34%; }
@media (max-width: 520px) { .dom table.exp { font-size: 0.74rem; } .dom table.exp td, .dom table.exp th { padding: 4px 3px; } }'''
STRESS_CSS = '''.stress { display: grid; gap: 10px; margin-bottom: 18px; }
.stress .st-row { display: grid; grid-template-columns: 7.5rem minmax(0, 1fr); gap: 10px; padding-top: 10px; border-top: 1px solid var(--hairline); }
.stress .st-row:first-of-type { border-top: 0; padding-top: 0; }
.stress .st-k { font-size: 0.72rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); padding-top: 2px; }
.stress .st-v { font-size: 0.9rem; color: var(--ink-2); min-width: 0; }
.stress .st-v b { color: var(--ink); }
.stress .st-sign { display: inline-block; margin: 2px 8px 2px 0; }
.stress .st-sign i { font-style: normal; font-weight: 700; margin-right: 4px; }
.stress .on { color: var(--neg); } .stress .off { color: var(--muted); }
.stress .st-note { font-size: 0.76rem; color: var(--muted); margin: 0; }
.stress svg { display: block; margin-top: 6px; max-width: 100%; }
@media (max-width: 520px) { .stress .st-row { grid-template-columns: 1fr; gap: 4px; } }'''


def crowding_charts(scan):
    """The price-and-crowding chart under the crowding table: one market at a time, 3 years of weekly reports."""
    G = ((scan.get('plan') or {}).get('auto') or {}).get('crowding')
    if not G or not any(len(r.get('hist') or []) > 1 and len(r['hist'][0]) > 3 for r in G['rows']):
        return ''
    data = [dict(name=r['name'], hist=[h[:4] for h in r['hist']]) for r in G['rows'] if r.get('hist')]
    return ('<div class="card cc"><div class="cc-tabs" id="cc-tabs" role="group" aria-label="Market"></div>'
            '<div class="cc-chart" id="cc-chart"></div>'
            '<p class="note">Top: the price at each Tuesday report (log scale). Bottom: where speculators sat in their own 3-year range '
            '(100% = most crowded long). Red weeks: crowded long, blue: crowded short. Hover or tap for the week.</p></div>'
            '<script type="application/json" id="cc-data">' + json.dumps(data, separators=(',', ':')).replace('</', '<\\/') + '</script>'
            + CC_JS)


CC_JS = r"""<script>
(function () {
  var D = JSON.parse(document.getElementById('cc-data').textContent), cur = 0, NS = 'http://www.w3.org/2000/svg';
  var tabs = document.getElementById('cc-tabs'), box = document.getElementById('cc-chart'), tip = document.getElementById('cc-tip');
  function el(t, a, p, x) { var n = document.createElementNS(NS, t); for (var k in a) n.setAttribute(k, a[k]); if (x != null) n.textContent = x; if (p) p.appendChild(n); return n; }
  function pc(x) { return (x >= 0 ? '+' : '−') + Math.abs(x * 100).toFixed(0) + '%'; }
  function fp(v) { return v >= 100 ? Math.round(v).toLocaleString('en-US') : v >= 10 ? v.toFixed(1) : v.toFixed(2); }
  D.forEach(function (m, i) { var b = document.createElement('button'); b.type = 'button'; b.textContent = m.name; b.setAttribute('aria-pressed', i === 0);
    b.onclick = function () { cur = i; Array.prototype.forEach.call(tabs.children, function (c, j) { c.setAttribute('aria-pressed', j === i); }); draw(); }; tabs.appendChild(b); });
  function draw() {
    var W = D[cur].hist.filter(function (h) { return h[3] != null; }); box.innerHTML = '';
    if (W.length < 2) { box.textContent = 'No prices for this market tonight.'; return; }
    var Wd = Math.max(300, box.clientWidth || 900), L = 52, R = 10, T1 = 8, H1 = 190, gap = 18, H2 = 80, B = 22, H = T1 + H1 + gap + H2 + B, n = W.length;
    var svg = el('svg', { viewBox: '0 0 ' + Wd + ' ' + H, role: 'img', 'aria-label': D[cur].name + ' price and speculator crowding' }, box);
    var x = function (i) { return L + i / (n - 1) * (Wd - L - R); };
    var ps = W.map(function (w) { return w[3]; }), lo = Math.log(Math.min.apply(null, ps)), hi = Math.log(Math.max.apply(null, ps)), pad = (hi - lo) * 0.06 || 0.01;
    var yP = function (v) { return T1 + (hi + pad - Math.log(v)) / (hi - lo + 2 * pad) * H1; }, T2 = T1 + H1 + gap, yC = function (v) { return T2 + (1 - v) * H2; };
    var bw = (Wd - L - R) / (n - 1);
    W.forEach(function (w, i) { if (w[1] >= 0.9 || w[1] <= 0.1) el('rect', { x: x(i) - bw / 2, y: T1, width: bw + 0.5, height: H1, fill: w[1] >= 0.9 ? 'var(--cc-long)' : 'var(--cc-short)' }, svg); });
    [0, 0.25, 0.5, 0.75, 1].forEach(function (f) { var v = Math.exp(lo - pad + f * (hi - lo + 2 * pad)); el('line', { x1: L, x2: Wd - R, y1: yP(v), y2: yP(v), stroke: 'var(--grid)' }, svg); el('text', { x: L - 6, y: yP(v) + 4, 'text-anchor': 'end', 'font-size': 10, fill: 'var(--muted)' }, svg, fp(v)); });
    var d = ''; W.forEach(function (w, i) { d += (i ? 'L' : 'M') + x(i).toFixed(1) + ',' + yP(w[3]).toFixed(1); });
    el('path', { d: d, fill: 'none', stroke: 'var(--ink)', 'stroke-width': 1.4 }, svg);
    el('rect', { x: L, y: yC(1), width: Wd - L - R, height: yC(0.9) - yC(1), fill: 'var(--cc-long)' }, svg);
    el('rect', { x: L, y: yC(0.1), width: Wd - L - R, height: yC(0) - yC(0.1), fill: 'var(--cc-short)' }, svg);
    [0, 0.5, 1].forEach(function (v) { el('text', { x: L - 6, y: yC(v) + 4, 'text-anchor': 'end', 'font-size': 10, fill: 'var(--muted)' }, svg, Math.round(v * 100) + '%'); });
    var c = ''; W.forEach(function (w, i) { c += (i ? 'L' : 'M') + x(i).toFixed(1) + ',' + yC(w[1]).toFixed(1); });
    el('path', { d: c, fill: 'none', stroke: 'var(--accent)', 'stroke-width': 1.4 }, svg);
    var ly = null; W.forEach(function (w, i) { var y = w[0].slice(0, 4); if (y !== ly) { if (ly !== null) { el('line', { x1: x(i), x2: x(i), y1: T1, y2: T2 + H2, stroke: 'var(--grid)' }, svg); el('text', { x: x(i), y: H - 6, 'text-anchor': 'middle', 'font-size': 10, fill: 'var(--muted)' }, svg, y); } ly = y; } });
    var cr = el('line', { y1: T1, y2: T2 + H2, stroke: 'var(--muted)', 'stroke-dasharray': '3 3', visibility: 'hidden' }, svg);
    var hit = el('rect', { x: L, y: T1, width: Wd - L - R, height: T2 + H2 - T1, fill: 'transparent' }, svg);
    function show(e) { var b = svg.getBoundingClientRect(), px = (e.clientX - b.left) / b.width * Wd, i = Math.max(0, Math.min(n - 1, Math.round((px - L) / (Wd - L - R) * (n - 1)))), w = W[i];
      cr.setAttribute('x1', x(i)); cr.setAttribute('x2', x(i)); cr.setAttribute('visibility', 'visible');
      tip.innerHTML = '<b>' + w[0] + '</b><br>Price ' + fp(w[3]) + '<br>Speculators ' + pc(w[2]) + ' net long<br>' + Math.round(w[1] * 100) + '% of the 3-year range' + (w[1] >= 0.9 ? ' · crowded long' : w[1] <= 0.1 ? ' · crowded short' : '');
      tip.hidden = false; var tw = tip.offsetWidth, tx = e.clientX + 12; if (tx + tw > innerWidth - 8) tx = e.clientX - tw - 12; tip.style.left = Math.max(8, tx) + 'px'; tip.style.top = (e.clientY + 12) + 'px'; }
    hit.addEventListener('mousemove', show); hit.addEventListener('click', show);
    hit.addEventListener('mouseleave', function () { cr.setAttribute('visibility', 'hidden'); tip.hidden = true; });
  }
  draw();
  var rw = box.clientWidth; addEventListener('resize', function () { if (box.clientWidth !== rw) { rw = box.clientWidth; draw(); } });
})();
</script>"""


def side_page(title, h1, intro, body, css=''):
    """A page beside the scanner (docs/stress.html, docs/forward.html): the shared look and links, then `body`."""
    links = [('scanner.html', '← Top 5 Strongest'), ('stress.html', 'Stress'), ('forward.html', 'Forward tests'), ('events.html', 'Events')]
    here = {'Market Stress': 'stress.html', 'Forward Tests': 'forward.html'}.get(title)
    nav = ' · '.join(f'<a href="{u}">{t}</a>' for u, t in links if u != here)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="robots" content="noindex"><title>{title}</title>
<style>
:root {{ --bg: #f4f3ef; --surface: #fdfdfc; --surface-2: #f0efea; --ink: #0b0c0e; --ink-2: #52514e; --muted: #6f6d67; --hairline: #e1e0d9; --grid: #e7e6e0;
  --accent: #2a78d6; --pos: #0a8f0a; --neg: #c43232; --cc-long: rgba(196,50,50,.14); --cc-short: rgba(42,120,214,.14); }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg: #0d0d0d; --surface: #17181a; --surface-2: #1f2023; --ink: #ffffff; --ink-2: #c3c2b7;
  --muted: #8b8a85; --hairline: #2c2c2a; --grid: #26262a; --accent: #3987e5; --pos: #3fbf5f; --neg: #e5605a; --cc-long: rgba(229,96,90,.17); --cc-short: rgba(57,135,229,.18); color-scheme: dark; }} }}
:root[data-theme="dark"] {{ --bg: #0d0d0d; --surface: #17181a; --surface-2: #1f2023; --ink: #ffffff; --ink-2: #c3c2b7; --muted: #8b8a85; --hairline: #2c2c2a; --grid: #26262a;
  --accent: #3987e5; --pos: #3fbf5f; --neg: #e5605a; --cc-long: rgba(229,96,90,.17); --cc-short: rgba(57,135,229,.18); color-scheme: dark; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--bg); color: var(--ink); font: 15px/1.5 -apple-system, system-ui, "Segoe UI", sans-serif; }}
.wrap {{ max-width: 920px; margin: 0 auto; padding-block: 18px 48px; padding-left: max(16px, env(safe-area-inset-left, 0px)); padding-right: max(16px, env(safe-area-inset-right, 0px)); display: grid; gap: 22px; }}
.wrap > *, section {{ min-width: 0; }}
.nav a {{ color: var(--muted); text-decoration: none; font-size: 0.85rem; }}
h1 {{ font-size: 1.6rem; margin: 6px 0 0; }}
.section-label {{ font-size: 0.78rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; margin: 0 0 8px; }}
.hint {{ font-weight: 400; text-transform: none; letter-spacing: 0; color: var(--muted); margin-left: 6px; }}
.card {{ background: var(--surface); border: 1px solid var(--hairline); border-radius: 10px; padding: 14px; }}
.note {{ color: var(--muted); font-size: 0.82rem; margin: 8px 0 0; }} .muted {{ color: var(--muted); }}
.pos {{ color: var(--pos); }} .neg {{ color: var(--neg); }}
.tablebox {{ overflow-x: auto; background: var(--surface); border: 1px solid var(--hairline); border-radius: 10px; }}
table {{ border-collapse: collapse; width: 100%; font-size: 0.88rem; }}
th, td {{ padding: 8px 10px; border-bottom: 1px solid var(--hairline); text-align: right; white-space: nowrap; }}
th {{ font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.05em; color: var(--muted); font-weight: 600; }}
th.l, td.l {{ text-align: left; }} td.num {{ font-variant-numeric: tabular-nums; }}
.tag {{ display: inline-block; font-size: 0.7rem; font-weight: 600; padding: 1px 8px; border-radius: 999px; border: 1px solid currentColor; margin-top: 3px; }}
.tag.sell {{ color: var(--neg); }} .tag.buy {{ color: var(--accent); }}
.cc {{ margin-top: 10px; }} .cc-tabs {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }}
.cc-tabs button {{ font: inherit; font-size: 0.8rem; background: transparent; color: var(--ink-2); border: 1px solid var(--hairline); border-radius: 999px; padding: 4px 11px; cursor: pointer; }}
.cc-tabs button[aria-pressed="true"] {{ background: var(--ink); color: var(--bg); border-color: var(--ink); }}
.cc-tabs button:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 2px; }}
.cc-chart svg {{ display: block; width: 100%; height: auto; }}
#cc-tip {{ position: fixed; pointer-events: none; background: var(--surface); color: var(--ink); border: 1px solid var(--hairline); border-radius: 6px; padding: 7px 9px; font-size: 0.8rem; box-shadow: 0 4px 14px rgba(0,0,0,.2); z-index: 5; }}
@media (max-width: 600px) {{ .hide-sm {{ display: none; }} }}
{STRESS_CSS}
{DOM_CSS}
{CWH_CSS}
{css}
</style></head><body><div class="wrap">
<div class="nav">{nav}</div>
<h1>{h1}</h1>
<p class="note" style="margin:0">{intro}</p>
{body}
</div></body></html>
"""




def stress_page(scan):
    """docs/stress.html: the market stress card, the dominoes card and the speculator crowding gauge with its charts (information only)."""
    body = stress_html(scan) + dominoes_html(scan.get('asOf')) + crowding_html(scan).replace('</section>', crowding_charts(scan) + '</section>', 1)
    if not body:
        body = '<p class="note">Tonight\'s scan has no market stress or crowding readings.</p>'
    return side_page('Market Stress', 'Market stress', 'Context for the market, refreshed with each nightly scan. Information only: the plan does not trade on anything here.', body + '\n<div id="cc-tip" hidden></div>')


def main():
    if not os.path.exists(DATA_PATH):
        sys.exit(f"{DATA_PATH} not found - run: python scripts/momentum_scan.py")
    with open(DATA_PATH) as f:
        scan = json.load(f)
    page = render(scan)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, 'w') as f:
        f.write(page)
    with open(ISSUES_PATH, 'w') as f:
        f.write(issues_page(with_track_record(scan)))   # the same rows the scanner page's card lists
    with open(STRESS_PATH, 'w') as f:
        f.write(stress_page(scan))
    with open(FORWARD_PATH, 'w') as f:
        f.write(forward_page())
    print(f"wrote {OUT_PATH}, {ISSUES_PATH}, {STRESS_PATH} and {FORWARD_PATH}")


if __name__ == '__main__':
    main()
