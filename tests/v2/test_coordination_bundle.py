"""Preserve the installation boundary when coordination assets first appear."""
import hashlib
import json
import unittest

import test_setup
from test_setup import commit, run
from core import git


GUIDES = {'docs/workflow/' + name + '.md' for name in ('claims', 'reconciliation', 'agent-handoff')}
MODULES = {'.agents/tools/workflow/' + name + '.py' for name in ('claims', 'reconcile', 'handoff')}


class CoordinationBundleTests(unittest.TestCase):
    setUp = test_setup.SetupTests.setUp

    def pin(self, version):
        bundle = self.source / '.workflow/bundle.json'
        spec = json.loads(bundle.read_text())
        spec['bundle_version'] = version
        if version == '2.2.0':
            for name in GUIDES | MODULES:
                src = name.removeprefix('.agents/')
                (self.source / src).write_text('# Coordination fixture\n')
                spec['assets'][src] = name
        bundle.write_text(json.dumps(spec))
        return ['setup', '--source', self.source, '--revision', commit(self.source),
                '--target', self.target, '--repository', 'fixture/consumer']

    def snapshot(self):
        return ({str(p.relative_to(self.target)): p.read_bytes() for p in self.target.rglob('*')
                 if p.is_file() and '.git' not in p.parts}, (self.target / '.git/index').read_bytes())

    def test_old_pin_cannot_claim_customer_assets_or_grant_uninstall(self):
        run(*self.pin('2.1.0'), '--apply')
        commit(self.target)
        run('check', '--repo', self.target)
        pin = self.target / '.workflow/install-manifest.json'
        original = pin.read_bytes()
        update = self.pin('2.2.0')
        for name in ('docs/workflow/claims.md', '.agents/tools/workflow/claims.py'):
            with self.subTest(name=name):
                user = self.target / name
                user.write_text('Preserve this local file.\n')
                before = self.snapshot()
                run(*update, '--apply', expect=1)
                self.assertEqual(self.snapshot(), before)
                m = json.loads(original)
                m['files'][name] = hashlib.sha256(user.read_bytes()).hexdigest()
                pin.write_text(json.dumps(m))
                before = self.snapshot()
                run(*update, '--apply', expect=2)
                run('setup', '--target', self.target, '--uninstall', '--apply', expect=2)
                self.assertEqual(self.snapshot(), before)
                pin.write_bytes(original)
                user.unlink()
        run(*update, '--apply')
        commit(self.target)
        run('check', '--repo', self.target)

    def test_missing_asset_and_same_pin_index_downgrade_are_rejected(self):
        setup = self.pin('2.2.0')
        run(*setup, '--apply')
        commit(self.target)
        pin = self.target / '.workflow/install-manifest.json'
        original = pin.read_bytes()
        for name in GUIDES | MODULES:
            with self.subTest(name=name):
                m = json.loads(original)
                del m['files'][name]
                pin.write_text(json.dumps(m))
                before = self.snapshot()
                self.assertIn('bundle.incomplete', json.dumps(run('check', '--repo', self.target, expect=1)))
                run('bootstrap', '--repo', self.target, '--apply', expect=1)
                self.assertEqual(self.snapshot(), before)
        m = json.loads(original)
        m['bundle_version'] = '2.1.0'
        for name in GUIDES | MODULES:
            del m['files'][name]
        pin.write_text(json.dumps(m))
        git(self.target, 'add', '.workflow/install-manifest.json')
        pin.write_bytes(original)
        before = self.snapshot()
        for command in ('check', 'doctor', 'bootstrap'):
            self.assertIn('same source revision', json.dumps(run(command, '--repo', self.target, expect=1)))
        run(*setup, '--apply', expect=1)
        self.assertEqual(self.snapshot(), before)

    def test_explicit_bootstrap_checks_guides_against_the_actual_source(self):
        run(*self.pin('2.2.0'), '--apply')
        name = 'docs/workflow/claims.md'
        guide = self.target / name
        guide.write_text('Locally replaced instructions.\n')
        pin = self.target / '.workflow/install-manifest.json'
        m = json.loads(pin.read_text())
        m['files'][name] = hashlib.sha256(guide.read_bytes()).hexdigest()
        pin.write_text(json.dumps(m))
        commit(self.target)
        before = self.snapshot()
        report = run('bootstrap', '--repo', self.target, '--source', self.source, '--apply', expect=1)
        self.assertIn('Pinned coordination guide', json.dumps(report))
        self.assertEqual(self.snapshot(), before)
