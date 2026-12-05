import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import load_issue as li  # noqa: E402


def env(tmp_path, **kw):
    e = {'ISSUE_NUMBER': '7', 'GITHUB_REPOSITORY': 'o/r', 'GITHUB_REPOSITORY_OWNER': 'o',
         'GITHUB_ENV': str(tmp_path / 'env')}
    e.update(kw)
    return e


def body_of(tmp_path):
    lines = (tmp_path / 'env').read_text().split('\n')
    d = lines[0].split('<<')[1]
    return '\n'.join(lines[1:lines.index(d)])


def test_opened_event_uses_event_body(tmp_path):
    e = env(tmp_path, GITHUB_EVENT_NAME='issues', EVENT_BODY='```json\n{"a": 1}\n```\nEOF')
    assert li.main(e, read=lambda *a: 1 / 0) == 0
    assert body_of(tmp_path) == '```json\n{"a": 1}\n```\nEOF'


def test_dispatch_reads_owner_issue(tmp_path):
    e = env(tmp_path, GITHUB_EVENT_NAME='workflow_dispatch')
    assert li.main(e, read=lambda n, r: {'user': {'login': 'o'}, 'body': 'calls x'}) == 0
    assert body_of(tmp_path) == 'calls x'


def test_dispatch_refuses_others(tmp_path):
    e = env(tmp_path, GITHUB_EVENT_NAME='workflow_dispatch')
    assert li.main(e, read=lambda n, r: {'user': {'login': 'someone'}, 'body': 'x'}) == 1
    assert not (tmp_path / 'env').exists()
    assert li.main(e, read=lambda n, r: {'user': {'login': 'o'}, 'pull_request': {}, 'body': 'x'}) == 1


def test_bad_number(tmp_path):
    assert li.main(env(tmp_path, ISSUE_NUMBER='', GITHUB_EVENT_NAME='workflow_dispatch')) == 1
