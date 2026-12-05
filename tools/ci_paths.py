#!/usr/bin/env python3
"""Select full verification unless a complete Git diff is documentation-only."""
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

SHA = re.compile(r'[0-9a-f]{40}\Z')
ROOT = Path(__file__).resolve().parents[1]


def documentation_path(name):
    """Use a narrow allowlist; unrecognized files always need full checks."""
    path = PurePosixPath(name)
    if not name or path.is_absolute() or '..' in path.parts or any(ord(c) < 32 for c in name):
        return False
    if name in {'README.md', 'NOTICE.md', 'tests/README.md', 'verification/README.md', 'benchmarks/README.md'}:
        return True
    if name.startswith('docs/') and path.suffix == '.md':
        return True
    if name.startswith(('docs/evidence/', 'benchmarks/raw/')) and path.suffix in {'.txt', '.json', '.sha256'}:
        return True
    if name.startswith('benchmarks/analysis/') and path.suffix in {'.csv', '.json', '.md'}:
        return True
    return name in {'benchmarks/results.csv', 'benchmarks/performance.png', 'benchmarks/performance.svg'}


def git(repo, *args):
    result = subprocess.run(['git', '-C', str(repo), *args], check=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return result.stdout


def needs_verification(event_name, event, head, repo=ROOT):
    """Return (run_full_checks, reason); uncertainty keeps full verification."""
    if event_name == 'workflow_dispatch':
        return True, 'Manual dispatch always runs full verification'
    if event_name not in {'push', 'pull_request'}:
        return True, 'Unknown event: full verification'
    try:
        if not isinstance(event, dict) or not isinstance(head, str) or not SHA.fullmatch(head):
            return True, 'Missing or invalid event/head identity'
        if git(repo, 'rev-parse', 'HEAD').decode().strip() != head:
            return True, 'Checkout does not match the event head'
        base = event.get('before') if event_name == 'push' else event.get('pull_request', {}).get('base', {}).get('sha')
        if not isinstance(base, str) or not SHA.fullmatch(base) or base == '0' * 40:
            return True, 'Missing or new-branch base: full verification'
        if event_name == 'push' and event.get('after') != head:
            return True, 'Push head identity differs from checkout'
        # A complete local diff avoids API pagination and path-count limits.
        # Disable rename detection so both old and new names are inspected.
        raw = git(repo, 'diff', '--no-ext-diff', '--no-renames', '--name-only', '-z', base, head, '--')
        if not raw or not raw.endswith(b'\0'):
            return True, 'Empty or incomplete diff: full verification'
        paths = [p.decode('utf-8') for p in raw[:-1].split(b'\0')]
        if all(documentation_path(p) for p in paths):
            return False, f'Documentation/evidence only ({len(paths)} changed paths)'
        return True, 'Code, configuration, or an unrecognized path changed'
    except (OSError, ValueError, TypeError, AttributeError, subprocess.SubprocessError):
        return True, 'Cannot establish a complete diff: full verification'


def main():
    try:
        event = json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    except (KeyError, OSError, ValueError):
        event = None
    run, reason = needs_verification(os.environ.get('GITHUB_EVENT_NAME', ''), event,
                                     os.environ.get('GITHUB_SHA', ''))
    value = 'true' if run else 'false'
    print('Full verification:', value)
    print('Reason:', reason)
    output = os.environ.get('GITHUB_OUTPUT')
    if output:
        with open(output, 'a', encoding='utf-8') as handle:
            handle.write('verify=' + value + '\n')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
