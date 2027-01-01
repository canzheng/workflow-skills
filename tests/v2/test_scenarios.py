import hashlib
import importlib.util
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest
from test_setup import ROOT, init, commit, run


class ScenarioTests(unittest.TestCase):
    def test_real_pinned_bundle_installs_and_executes_its_own_checker(self):
        sha = subprocess.check_output(['git', '-C', str(ROOT), 'rev-parse', 'HEAD'], text=True).strip()
        with tempfile.TemporaryDirectory() as td:
            target = pathlib.Path(td) / 'real consumer'
            init(target)
            (target / 'AGENTS.md').write_text('Unrelated rule: preserve customer data.\n')
            commit(target)
            run('setup', '--source', ROOT, '--revision', sha, '--target', target, '--repository', 'fixture/real-consumer', '--apply')
            self.assertEqual(run('setup', '--source', ROOT, '--revision', sha, '--target', target, '--repository', 'fixture/real-consumer', '--apply')['changes'], [])
            installed = target / '.agents/tools/workflow/workflow.py'
            r = subprocess.run(['python3', str(installed), 'check', '--repo', str(target), '--json'], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            skills = {p.parent.name for p in (target / '.agents/skills').glob('*/SKILL.md')}
            self.assertEqual(skills, {'workflow-design-to-backlog', 'workflow-deliver-issue', 'workflow-risk-review'})
            self.assertFalse((target / 'skills/_workflow').exists())
            self.assertIn('preserve customer data', (target / 'AGENTS.md').read_text())
            run('doctor', '--repo', target)

    def test_real_pinned_upgrade_preserves_consumer_review_policy(self):
        # Source verification uses full history, including the pre-coordination bundle.
        previous = '4b89693ec5493e02a6c319add6edbdfb904eddb0'
        current = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        with tempfile.TemporaryDirectory() as td:
            source = pathlib.Path(td) / 'source'
            target = pathlib.Path(td) / 'consumer'
            subprocess.run(['git', 'clone', '-q', '--no-hardlinks', '--no-checkout', ROOT, source], check=True)
            init(target)
            profile = '## Project review profile\n\nRequire a domain maintainer for changes to billing rules.\n'
            agents = target / 'AGENTS.md'
            agents.write_text(profile)
            commit(target)

            def cli(path, *args):
                result = subprocess.run([sys.executable, path, *args, '--json'], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return json.loads(result.stdout)

            setup = source / 'tools/workflow/workflow.py'
            setup_args = ('setup', '--source', source, '--target', target,
                          '--repository', 'fixture/pinned-upgrade', '--apply', '--revision')
            subprocess.run(['git', 'checkout', '-q', '--detach', previous], cwd=source, check=True)
            cli(setup, *setup_args, previous)
            contract_name = 'docs/workflow/contract.md'
            contract = target / contract_name
            heading = '## Coordinated delivery'
            self.assertNotIn(heading, contract.read_text().splitlines())
            manifest_path = target / '.workflow/install-manifest.json'
            before = json.loads(manifest_path.read_text())
            self.assertEqual(before['source_revision'], previous)
            config_path = target / '.workflow/config.json'
            config = json.loads(config_path.read_text())
            config['author_local_review'] = 'required'
            config['verification']['local'] = [
                ['python3', '-c', 'from pathlib import Path; assert Path("AGENTS.md").is_file()']
            ]
            config_path.write_text(json.dumps(config, indent=2) + '\n')
            policy = config_path.read_bytes()
            commit(target)

            subprocess.run(['git', 'checkout', '-q', '--detach', current], cwd=source, check=True)
            upgrade = cli(setup, *setup_args, current)
            self.assertIn(contract_name, upgrade['changes'])
            self.assertIn(heading, contract.read_text().splitlines())
            self.assertEqual(contract.read_bytes(), (source / contract_name).read_bytes())
            self.assertEqual(config_path.read_bytes(), policy)
            self.assertTrue(agents.read_text().startswith(profile))
            after = json.loads(manifest_path.read_text())
            self.assertEqual(after['source_revision'], current)
            self.assertEqual(before['schema_version'], 5)
            self.assertEqual(after['schema_version'], before['schema_version'])
            self.assertEqual(after['source_url'], before['source_url'])
            self.assertNotEqual(after['files'][contract_name], before['files'][contract_name])
            self.assertEqual(after['files'][contract_name], hashlib.sha256(contract.read_bytes()).hexdigest())

            commit(target)
            runtime = target / '.agents/tools/workflow/workflow.py'
            report = cli(runtime, 'check', '--repo', target, '--run-local')
            self.assertIn('verification.passed', [finding['code'] for finding in report['findings']])
            skills = ['.agents/skills/' + name + '/SKILL.md' for name in
                      ('workflow-design-to-backlog', 'workflow-deliver-issue', 'workflow-risk-review')]
            ignored = subprocess.check_output(['git', 'check-ignore', *skills], cwd=target, text=True)
            self.assertEqual(ignored.splitlines(), skills)
            self.assertEqual(subprocess.check_output(['git', 'ls-files', '--', *skills], cwd=target), b'')
            self.assertEqual(cli(setup, *setup_args, current)['changes'], [])
            self.assertEqual(subprocess.check_output(['git', 'status', '--porcelain'], cwd=target), b'')

    def test_cross_module_cli_consumes_total_and_configuration(self):
        cli = ROOT / 'tests/v2/scenarios/delivery/after/receipt.py'
        r = subprocess.run(['python3', str(cli)], input=json.dumps(dict(lines=[[199, 2], [299, 1]], shipping_cents=50, currency='EUR')), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), 'EUR 7.47')
        r = subprocess.run(['python3', str(cli)], input=json.dumps(dict(lines=[[199, 0]], currency='EUR')), capture_output=True, text=True)
        self.assertEqual(r.returncode, 1)
        self.assertIn('Invalid line items', r.stderr)

    def test_actual_no_impact_bug_restoration_and_documented_feature_example(self):
        spec = importlib.util.spec_from_file_location('repaired', ROOT / 'tests/v2/scenarios/delivery/repaired/cart.py')
        repaired = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(repaired)
        self.assertEqual(repaired.total([(199, 2), (299, 1)]), 697)
        # Existing documentation remains accurate for this bounded repair.
        existing = (ROOT / 'tests/v2/scenarios/delivery/before/README.md').read_text()
        self.assertIn('price multiplied by positive quantity', existing)
        from test_delivery import load_cart
        after = load_cart('after')
        docs = (ROOT / 'tests/v2/scenarios/delivery/after/README.md').read_text()
        self.assertIn('default 0', docs)
        self.assertEqual(after.total([(199, 2), (299, 1)], 50), 747)
        self.assertIn('747 cents', docs)
