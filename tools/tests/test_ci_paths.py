"""Test documentation routing and Git edge cases without Nix or a board."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('ci_paths', ROOT / 'tools/ci_paths.py')
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)


class PathPolicyTests(unittest.TestCase):
    def test_documentation_and_evidence(self):
        for path in ('README.md', 'NOTICE.md', 'tests/README.md', 'verification/README.md',
                     'docs/README.md', 'docs/security.md', 'docs/evidence/a/report.json',
                     'benchmarks/raw/run-1.txt', 'benchmarks/analysis/summary.csv',
                     'benchmarks/performance.png', 'benchmarks/performance.svg'):
            with self.subTest(path=path):
                self.assertTrue(ci.documentation_path(path))

    def test_code_and_unknown_paths_require_checks(self):
        for path in ('src/chacha20.jazz', 'Makefile', 'toolchain.json', '.gitignore',
                     '.github/workflows/ci.yml', 'tools/ci_paths.py', 'tools/tests/test_ci_paths.py',
                     'verification/configs/crypto_stream_0_1025.json', 'tests/firmware/main.c',
                     'tests/firmware/Makefile', 'tests/test_extended.py', 'benchmarks/plot_results.py',
                     'docs/tool.py', 'docs/evidence/tool.py', 'new-dependency.lock', 'LICENSE',
                     '../README.md', '/README.md', 'docs/file\nname.md', ''):
            with self.subTest(path=path):
                self.assertFalse(ci.documentation_path(path))


class GitRoutingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.repo = Path(self.temp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'CI fixture')
        self.git('config', 'user.email', 'fixture@example.invalid')
        self.write('README.md', 'before\n')
        self.write('src/fixture.jazz', 'code\n')
        self.base = self.commit()

    def git(self, *args):
        return ci.git(self.repo, *args).decode().strip()

    def write(self, name, text):
        p = self.repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def commit(self):
        self.git('add', '-A')
        self.git('commit', '-qm', 'fixture')
        return self.git('rev-parse', 'HEAD')

    def decide(self, base=None, head=None, event_name='push'):
        base = self.base if base is None else base
        head = self.git('rev-parse', 'HEAD') if head is None else head
        event = {'before': base, 'after': head} if event_name == 'push' else {'pull_request': {'base': {'sha': base}}}
        return ci.needs_verification(event_name, event, head, self.repo)[0]

    def test_docs_only_push(self):
        self.write('README.md', 'after\n'); self.commit()
        self.assertFalse(self.decide())

    def test_code_push(self):
        self.write('src/fixture.jazz', 'changed\n'); self.commit()
        self.assertTrue(self.decide())

    def test_mixed_push(self):
        self.write('README.md', 'after\n'); self.write('src/fixture.jazz', 'changed\n'); self.commit()
        self.assertTrue(self.decide())

    def test_code_deleted(self):
        (self.repo / 'src/fixture.jazz').unlink(); self.commit()
        self.assertTrue(self.decide())

    def test_code_renamed_into_documentation(self):
        shutil.move(self.repo / 'src/fixture.jazz', self.repo / 'renamed.md')
        self.commit()
        self.assertTrue(self.decide())

    def test_documentation_deleted(self):
        (self.repo / 'README.md').unlink(); self.commit()
        self.assertFalse(self.decide())

    def test_entire_multi_commit_push(self):
        self.write('src/fixture.jazz', 'changed\n'); self.commit()
        self.write('README.md', 'after\n'); self.commit()
        self.assertTrue(self.decide())

    def test_more_than_300_paths(self):
        for i in range(305):
            self.write(f'docs/evidence/{i:04d}.txt', 'fixture\n')
        self.write('src/fixture.jazz', 'changed\n'); self.commit()
        self.assertTrue(self.decide())

    def test_pull_request_merge_checkout(self):
        self.git('checkout', '-qb', 'fixture-pr')
        self.write('README.md', 'PR documentation\n'); branch_head = self.commit()
        self.git('checkout', '-q', '--detach', self.base)
        self.git('merge', '--no-ff', '-qm', 'synthetic merge', branch_head)
        self.assertFalse(self.decide(event_name='pull_request'))

    def test_missing_base(self):
        self.assertTrue(self.decide(base='f' * 40))

    def test_new_branch(self):
        self.assertTrue(self.decide(base='0' * 40))

    def test_invalid_base(self):
        self.assertTrue(self.decide(base='--help'))

    def test_empty_diff(self):
        self.assertTrue(self.decide())

    def test_mismatched_head(self):
        self.assertTrue(self.decide(head='f' * 40))

    def test_manual_dispatch(self):
        self.assertTrue(ci.needs_verification('workflow_dispatch', None, '', self.repo)[0])

    def test_missing_event(self):
        self.assertTrue(ci.needs_verification('push', None, '', self.repo)[0])

    def test_wrong_event_types(self):
        self.assertTrue(ci.needs_verification('pull_request', {'pull_request': None}, self.base, self.repo)[0])

    def test_output_false(self):
        self.write('README.md', 'after\n'); head = self.commit()
        event = self.repo / 'event.json'
        output = self.repo / 'output'
        event.write_text(json.dumps({'before': self.base, 'after': head}))
        with patch.object(ci, 'ROOT', self.repo), patch.dict(os.environ, {
            'GITHUB_EVENT_NAME': 'push', 'GITHUB_SHA': head,
            'GITHUB_EVENT_PATH': str(event), 'GITHUB_OUTPUT': str(output)}):
            # needs_verification's default repo is bound at definition, so provide
            # the fixture explicitly while exercising the main output writer.
            original = ci.needs_verification
            with patch.object(ci, 'needs_verification', side_effect=lambda n,e,h: original(n,e,h,self.repo)):
                self.assertEqual(ci.main(), 0)
        self.assertEqual(output.read_text(), 'verify=false\n')


if __name__ == '__main__':
    unittest.main()
