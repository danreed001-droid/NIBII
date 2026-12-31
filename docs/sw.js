// Top 5 Strongest as an installed app: the latest page when the connection is good, the last one seen when it is slow,
// stalled or gone (a stalled download never fails by itself, so the saved page is shown after SLOW ms and the page is told).
const CACHE = 'top5-v2', DATA = 'top5-data-v1', SLOW = 4000, SLOW_DATA = 8000, GIVE_UP = 180000, KEEP = 40;
const SHELL = ['scanner.html', 'manifest.webmanifest', 'img/app-192.png', 'img/app-512.png'];
const PRICES = /\/(ohlc|spy_history|qqq_history)\.json$|\/(daily|weekly)\/[^/]+\.json$/;   // price files only: nothing the page writes back is ever kept here

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k !== CACHE && k !== DATA).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

const wait = (ms) => new Promise((ok) => setTimeout(ok, ms));
// the whole file, saved before it is handed on: a download that stops half way is never saved or shown
function whole(req, cache, key) {
  const ac = new AbortController(), t = setTimeout(() => ac.abort(), GIVE_UP);
  return fetch(req, { signal: ac.signal }).then(async (res) => {
    if (res.ok) { const c = await caches.open(cache); await c.put(key, res.clone()); }
    return res;
  }).finally(() => clearTimeout(t));
}
async function trim() {   // the charts of the last KEEP tickers looked at
  const c = await caches.open(DATA), keys = (await c.keys()).filter((r) => /\/(daily|weekly)\//.test(r.url));
  await Promise.all(keys.slice(0, Math.max(0, keys.length - KEEP)).map((r) => c.delete(r)));
}
async function tell(id, what) { const c = id && await self.clients.get(id); if (c) c.postMessage({ page: what }); }

async function page(e, url) {
  const req = new Request(e.request.url, { cache: 'no-cache', credentials: 'same-origin' });   // checked with the server every time (GitHub Pages lets browsers keep pages 10 minutes otherwise)
  const c = await caches.open(CACHE), saved = await c.match(url.pathname);
  if (!saved) {   // nothing to fall back on: show it as it arrives
    try { const res = await fetch(req); if (res.ok) e.waitUntil(c.put(url.pathname, res.clone()).catch(() => {})); return res; }
    catch (x) { return (await c.match(new URL('scanner.html', self.registration.scope).pathname)) || Response.error(); }
  }
  const fresh = whole(req, CACHE, url.pathname), id = e.resultingClientId;
  const first = await Promise.race([fresh.catch(() => null), wait(SLOW).then(() => 'slow')]);
  if (first && first !== 'slow') return first;
  e.waitUntil((async () => {
    await wait(300); await tell(id, first ? 'saved' : 'failed'); if (!first) return;
    let ok = false; try { ok = (await fresh).ok; } catch (x) {}
    await tell(id, ok ? 'fresh' : 'failed');
  })());
  return saved;
}

async function prices(e, url) {
  const c = await caches.open(DATA), saved = await c.match(url.pathname);
  if (!saved) {   // the page has its own time limit for this
    const res = await fetch(e.request); if (res.ok) e.waitUntil(c.put(url.pathname, res.clone()).then(trim).catch(() => {})); return res;
  }
  const fresh = whole(e.request, DATA, url.pathname); e.waitUntil(fresh.then(trim, () => {}));
  const first = await Promise.race([fresh.catch(() => null), wait(SLOW_DATA).then(() => null)]);
  return first && first.ok ? first : saved;
}

self.addEventListener('fetch', (e) => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin) return;
  if (req.mode === 'navigate') { const p = page(e, url); e.respondWith(p); e.waitUntil(p.catch(() => {})); return; }
  if (PRICES.test(url.pathname)) { const p = prices(e, url); e.respondWith(p); e.waitUntil(p.catch(() => {})); return; }
  if (!SHELL.some((p) => url.pathname.endsWith('/' + p))) return;      // everything else goes straight to the network
  e.respondWith(fetch(req).then((res) => {
    if (res.ok && req.cache !== 'no-store') { const copy = res.clone(); e.waitUntil(caches.open(CACHE).then((c) => c.put(url.pathname, copy)).catch(() => {})); }
    return res;
  }).catch(() => caches.match(url.pathname).then((hit) => hit || Response.error())));
});
