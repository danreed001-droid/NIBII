import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import intake_sweep as sw  # noqa: E402

NOW = datetime(2026, 12, 5, 12, 0, tzinfo=timezone.utc)


def iss(n, login='o', title='x', body='', created='2026-12-05T10:00:00Z', comments=0, **kw):
    d = {'number': n, 'user': {'login': login}, 'title': title, 'body': body, 'created_at': created,
         'comments': comments, 'state': 'open'}
    d.update(kw)
    return d


def test_which():
    assert sw.which({'title': 'calls moves 2026-12-01'}) == 'calls-intake.yml'
    assert sw.which({'title': 'e', 'body': '### What happened\n.\n### Add or remove\n'}) == 'event-from-issue.yml'
    assert sw.which({'title': 'n', 'body': '### Tickers\nSPY\n### Direction\nup'}) == 'news-from-issue.yml'
    assert sw.which({'title': 'question', 'body': 'hi'}) is None


def test_plan_starts_unanswered_and_skips_answered_new_and_others():
    issues = [iss(1, title='calls a'),                                   # unanswered: start
              iss(2, title='calls b', comments=1),                       # bot answered: skip
              iss(3, title='calls c', created='2026-12-05T11:50:00Z'),   # too new: skip
              iss(4, login='stranger', title='calls d'),                 # not the owner: skip
              iss(5, title='hello'),                                     # not a form: skip
              iss(6, title='calls e', comments=1),                       # only a human comment: start
              iss(7, title='calls f', pull_request={})]                  # a PR: skip
    comments = {2: [{'user': {'login': sw.BOT}}], 6: [{'user': {'login': 'o'}}]}
    start, close = sw.plan(issues, lambda n: comments[n], 'o', NOW)
    assert start == [(1, 'calls-intake.yml'), (6, 'calls-intake.yml')] and close == []


def test_plan_closes_old_bot_alerts_only():
    issues = [iss(10, login=sw.BOT, title='Warning', created='2026-11-17T23:00:00Z'),
              iss(11, login=sw.BOT, title='Trade Mon', created='2026-12-04T23:00:00Z'),
              iss(12, title='note to self', created='2026-10-01T00:00:00Z')]
    assert sw.plan(issues, lambda n: [], 'o', NOW) == ([], [10])
