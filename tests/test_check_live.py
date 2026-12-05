import os
import sys
import urllib.error

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import check_live as cl  # noqa: E402

NOW = 1_800_000_000


def run(live, when=NOW - 7200, files=('a.html',)):
    def get(url):
        v = live[url.split('?')[0].rsplit('/', 1)[1]]
        if isinstance(v, Exception):
            raise v
        return v
    return cl.check(files, now=NOW, get=get, when=lambda p: when, read=lambda f: b'mine')


def test_same_is_ok():
    assert run({'a.html': b'mine'}) == ([], [])


def test_older_copy_is_stale():
    stale, _ = run({'a.html': b'old'})
    assert stale and stale[0][0] == 'a.html'


def test_recent_commit_is_skipped():
    assert run({'a.html': b'old'}, when=NOW - 60) == ([], [])


def test_http_error_is_stale_and_network_error_is_not():
    stale, unreach = run({'a.html': urllib.error.HTTPError('u', 404, 'nf', None, None)})
    assert stale and not unreach
    stale, unreach = run({'a.html': OSError('dns')})
    assert not stale and unreach


def test_cache_busting_query():
    seen = []
    cl.check(('a.html',), now=NOW, get=lambda u: seen.append(u) or b'mine', when=lambda p: 0, read=lambda f: b'mine')
    assert seen == [cl.SITE + 'a.html?live-check=%d' % NOW]
