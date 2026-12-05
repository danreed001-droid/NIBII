"""The safety net under the issue-form intakes. Each intake runs when an issue is opened; when GitHub drops that
event (it happens), the submission would sit unread. Hourly, this finds the owner's open submissions that no intake
has answered (no bot comment) after SETTLE minutes and starts the matching intake for them by hand. A run that
fails comments on the issue, so each submission is retried once at most.

It also closes the automatic alert issues (opened by the bot) older than STALE_DAYS, as the scanner page's issues
list drops them after the same 14 days; an alert that still applies is opened again under that day's title.

    python scripts/intake_sweep.py             # in a workflow: needs GH_TOKEN, GITHUB_REPOSITORY(_OWNER)
    python scripts/intake_sweep.py --dry-run   # say what it would do
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone

SETTLE = 30          # minutes: an intake normally answers within a few
STALE_DAYS = 14
BOT = 'github-actions[bot]'


def which(issue):
    """The intake workflow file for an issue, or None."""
    title, body = (issue.get('title') or '').strip(), issue.get('body') or ''
    if title.lower().startswith('calls'):
        return 'calls-intake.yml'
    if '### What happened' in body and '### Add or remove' in body:
        return 'event-from-issue.yml'
    if '### Tickers' in body and '### Direction' in body:
        return 'news-from-issue.yml'
    return None


def when(s):
    return datetime.fromisoformat(s.replace('Z', '+00:00'))


def plan(issues, comments_of, owner, now):
    """([(number, workflow)] to start, [number] to close)."""
    start, close = [], []
    for iss in issues:
        if 'pull_request' in iss or iss.get('state') != 'open':
            continue
        login = (iss.get('user') or {}).get('login')
        age = now - when(iss['created_at'])
        if login == owner:
            wf = which(iss)
            if not wf or age < timedelta(minutes=SETTLE):
                continue
            if iss.get('comments') and any((c.get('user') or {}).get('login') == BOT for c in comments_of(iss['number'])):
                continue
            start.append((iss['number'], wf))
        elif login == BOT and age > timedelta(days=STALE_DAYS):
            close.append(iss['number'])
    return start, close


def gh(*args):
    return subprocess.run(['gh', *args], capture_output=True, text=True, check=True).stdout


def main(argv):
    dry = '--dry-run' in argv
    repo, owner = os.environ['GITHUB_REPOSITORY'], os.environ.get('GITHUB_REPOSITORY_OWNER') or os.environ['GITHUB_REPOSITORY'].split('/')[0]
    issues = json.loads(gh('api', '--paginate', '--slurp', f'repos/{repo}/issues?state=open&per_page=100'))
    issues = [i for page in issues for i in page] if issues and isinstance(issues[0], list) else issues

    def comments_of(n):
        return json.loads(gh('api', f'repos/{repo}/issues/{n}/comments?per_page=100'))

    start, close = plan(issues, comments_of, owner, datetime.now(timezone.utc))
    bad = 0
    for n, wf in start:
        print(f'#{n}: no answer from {wf} yet; starting it')
        if not dry:
            try:
                gh('workflow', 'run', wf, '--repo', repo, '--ref', 'main', '-f', f'issue={n}')
            except subprocess.CalledProcessError as e:
                print(f'  could not start it: {e.stderr.strip()[:200]}')
                bad += 1
    for n in close:
        print(f'#{n}: automatic alert older than {STALE_DAYS} days; closing')
        if not dry:
            try:
                gh('issue', 'comment', str(n), '--repo', repo, '--body',
                   f'Closed automatically after {STALE_DAYS} days (the scanner page\'s issues list drops it at the same '
                   'time). If it still applies, the next check opens a new one.')
                gh('issue', 'close', str(n), '--repo', repo, '--reason', 'completed')
            except subprocess.CalledProcessError as e:
                print(f'  could not close it: {e.stderr.strip()[:200]}')
    if not start and not close:
        print('nothing waiting')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
