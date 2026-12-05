"""First step of the issue-form intakes (Calls intake, Market event from issue form, News event from issue form):
puts the submitted issue's body in $ISSUE_BODY for the steps after it.

Opened issue: the event's own copy of the body (EVENT_BODY). Started by hand or by the intake sweep
(scripts/intake_sweep.py, when GitHub dropped the opened event): the issue is read from the API, and only the
repository owner's issues are accepted, the same rule the opened-event runs apply.

    ISSUE_NUMBER=12 python scripts/load_issue.py      # in a workflow; needs GH_TOKEN for the API read
"""
import json
import os
import subprocess
import sys
import uuid


def env_block(name, value):
    """A $GITHUB_ENV entry that survives any text in `value`."""
    d = 'EOF_' + uuid.uuid4().hex
    return f'{name}<<{d}\n{value}\n{d}\n'


def read_issue(number, repo):
    out = subprocess.run(['gh', 'api', f'repos/{repo}/issues/{number}'], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def main(environ=os.environ, read=read_issue):
    number = environ.get('ISSUE_NUMBER', '').strip()
    if not number.isdigit():
        print(f'no issue number ({number!r})')
        return 1
    if environ.get('GITHUB_EVENT_NAME') == 'issues':
        body = environ.get('EVENT_BODY', '')
    else:
        iss = read(number, environ['GITHUB_REPOSITORY'])
        owner = environ.get('GITHUB_REPOSITORY_OWNER', '')
        if (iss.get('user') or {}).get('login') != owner:
            print(f'issue #{number} is not from the repository owner; not read')
            return 1
        if 'pull_request' in iss:
            print(f'#{number} is a pull request, not an issue')
            return 1
        body = iss.get('body') or ''
    with open(environ['GITHUB_ENV'], 'a') as fh:
        fh.write(env_block('ISSUE_BODY', body))
    print(f'issue #{number}: {len(body)} characters')
    return 0


if __name__ == '__main__':
    sys.exit(main())
