"""Does the live site (GitHub Pages) serve what main holds? A failed or stuck Pages deploy leaves the pages people
read stale while every run still looks green, so the watchdog compares each published file with the repo's copy.

    python scripts/check_live.py           # exits 1 when a page on the site differs from main's copy

A file committed in the last GRACE minutes is skipped (its deploy may still be running). The site is read with a
cache-busting query so a CDN copy doesn't count. A page the site can't serve at all counts as stale; a network
failure reaching the site at all is reported but exits 0 (it says nothing about the deploy)."""
import hashlib
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = 'https://danreed001-droid.github.io/NIBII/'
FILES = ('index.html', 'scanner.html', 'events.html', 'forward.html', 'issues.html', 'stress.html',
         'my_calls.json', 'ohlc.json')
GRACE = 40 * 60   # seconds


def committed_at(path):
    """Unix time of the last commit that touched `path` (0 when git can't say)."""
    r = subprocess.run(['git', 'log', '-1', '--format=%ct', '--', path], cwd=ROOT, capture_output=True, text=True)
    try:
        return int(r.stdout.strip())
    except ValueError:
        return 0


def fetch(url, timeout=60):
    req = urllib.request.Request(url, headers={'Cache-Control': 'no-cache', 'User-Agent': 'nibii-live-check'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def check(files=FILES, now=None, get=fetch, when=committed_at, read=None):
    """(stale, unreachable): lists of (file, why)."""
    now = now or time.time()
    read = read or (lambda f: open(os.path.join(ROOT, 'docs', f), 'rb').read())
    stale, unreachable = [], []
    for f in files:
        try:
            mine = read(f)
        except OSError:
            continue
        age = now - when(os.path.join('docs', f))
        if age < GRACE:
            print(f'skip {f}: committed {int(age // 60)} min ago, its deploy may still be running')
            continue
        try:
            live = get(f'{SITE}{f}?live-check={int(now)}')
        except urllib.error.HTTPError as e:
            stale.append((f, f'the site answers {e.code}'))
            continue
        except Exception as e:   # noqa: BLE001 - DNS, timeout: the site itself unreachable from here
            unreachable.append((f, str(e)[:120]))
            continue
        if sha(live) != sha(mine):
            stale.append((f, f'the site serves an older copy (committed {int(age // 3600)} h ago)'))
        else:
            print(f'ok   {f}')
    return stale, unreachable


def main():
    stale, unreachable = check()
    for f, why in unreachable:
        print(f'could not reach {f}: {why}')
    for f, why in stale:
        print(f'STALE {f}: {why}')
    return 1 if stale else 0


if __name__ == '__main__':
    sys.exit(main())
