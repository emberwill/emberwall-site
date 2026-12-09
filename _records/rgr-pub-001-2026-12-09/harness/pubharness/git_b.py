"""Qualification branch CAS, local bare or explicitly named private HTTPS repo."""
import os
import base64
import re
import subprocess
from pathlib import Path
from .core import ROOT, Hold, file_hash, writable


class QualificationGit:
    def __init__(self, directory, origin, branch, *, operator=None, allow_live=False, private_repo=None, runner=None):
        self.directory = writable(directory)
        self.origin, self.branch = str(origin), branch
        self.runner = runner or subprocess.run
        if not re.fullmatch(r'rgr-qualification/[A-Za-z0-9_-]+', branch):
            raise Hold('Only a fresh rgr-qualification branch is allowed; never main/Run 0')
        if self.origin.startswith('https:'):
            if operator != 'Will' or not allow_live or private_repo != self.origin or not re.fullmatch(r'https://github\.com/[A-Za-z0-9_-]+/[A-Za-z0-9_.-]+\.git', self.origin):
                raise Hold('Will must explicitly identify the dedicated private test repo')
        else:
            p = Path(origin).resolve()
            if not p.is_relative_to((ROOT / 'work').resolve()) or not (p / 'HEAD').is_file():
                raise Hold('Local origin must be a bare repo inside harness/work')
            self.origin = p.as_posix()

    def command(self, *args):
        env = {k: v for k, v in os.environ.items() if k in ('SystemRoot', 'WINDIR', 'COMSPEC', 'PATH', 'PATHEXT', 'TEMP', 'TMP')}
        env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_TERMINAL_PROMPT='0',
                   GIT_CONFIG_COUNT='0')
        if self.origin.startswith('https:'):
            if 'GIT_PUSH_TOKEN' not in os.environ:
                raise Hold('Named repository credential is missing')
            # Process-only, exact-origin-scoped HTTP header. No credential helper,
            # stdout password exchange, command-line secret or persistent config.
            header = 'Authorization: Basic ' + base64.b64encode(('x-access-token:' + os.environ['GIT_PUSH_TOKEN']).encode()).decode()
            env.update(GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='http.' + self.origin + '.extraHeader', GIT_CONFIG_VALUE_0=header)
        result = self.runner(['git', '-c', 'credential.helper=', '-c', 'core.hooksPath=' + os.devnull,
                              '-C', str(self.directory), *args], capture_output=True, env=env, timeout=120)
        if result.returncode:
            raise Hold('Git qualification failed; raw output suppressed')
        return result.stdout.decode().strip()

    def current(self):
        raw = self.command('ls-remote', '--heads', self.origin, 'refs/heads/' + self.branch)
        if not raw:
            return None
        lines = raw.splitlines()
        if len(lines) != 1 or not re.fullmatch(r'[0-9a-f]{40,64}\s+refs/heads/' + re.escape(self.branch), raw):
            raise Hold('Unknown/ambiguous git ref observation')
        return raw.split()[0]

    def push(self, expected, commit):
        if not re.fullmatch(r'[0-9a-f]{40,64}', commit) or (expected is not None and not re.fullmatch(r'[0-9a-f]{40,64}', expected)):
            raise Hold('Exact git object IDs required')
        current = self.current()
        if current == commit:
            return {'state': 'merged', 'commit': commit, 'branch': self.branch, 'idempotent': True}
        if current != expected:
            raise Hold('C07 qualification ref drift')
        if expected:
            self.command('merge-base', '--is-ancestor', expected, commit)
        # Empty expected value means atomically create only if absent.
        self.command('push', '--force-with-lease=refs/heads/' + self.branch + ':' + (expected or ''),
                     self.origin, commit + ':refs/heads/' + self.branch)
        if self.current() != commit:
            raise Hold('Git acknowledgement uncertain; reconcile exact branch before retry')
        return {'state': 'merged', 'commit': commit, 'branch': self.branch, 'method': 'ancestry-and-CAS'}
