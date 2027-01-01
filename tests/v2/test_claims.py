import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import uuid
from dataclasses import asdict, replace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/workflow'))

from claims import ClaimStore, NativeTask, Registration
from core import Conflict, Invalid
from records import Assignment, delegate


REPOSITORY = 'Example/Project'


def git(root, *args, data=None):
    return subprocess.run(['git', '-C', str(root), *args], input=data, check=True,
                          capture_output=True).stdout.decode().strip()


def assignment_data(assignment):
    return dict(asdict(assignment), grants=sorted(assignment.grants))


def wait_for(paths):
    deadline = time.monotonic() + 15
    while not all(path.exists() for path in paths):
        if time.monotonic() > deadline:
            raise RuntimeError('Claim contention barrier timed out')
        time.sleep(0.01)


def contend(payload):
    """Independent session process. Cross the barrier after reading the expected ref."""
    binding = Registration(**payload['registration'])
    assignment = Assignment(**dict(payload['assignment'], grants=frozenset(payload['assignment']['grants'])))
    barrier = Path(payload['barrier'])

    if payload.get('interrupt_publisher'):
        class InterruptedParent(subprocess.Popen):
            def __init__(self, args, *extra, **kwargs):
                super().__init__(args, *extra, **kwargs)
                if 'update-ref' in args:
                    os._exit(73)  # Git still holds an outstanding publication.

        subprocess.Popen = InterruptedParent

    class BarrierStore(ClaimStore):
        def _write(self, claim, old_oid):
            if payload.get('interrupt_publisher'):
                return super()._write(claim, old_oid)
            if payload.get('crash_after_commit'):
                if super()._write(claim, old_oid):
                    os._exit(73)  # Ref committed, caller never received the response.
                raise AssertionError('Expected a successful first acquisition')
            barrier.with_name('ready-' + payload['index']).touch()
            wait_for([barrier])
            return super()._write(claim, old_oid)

    store = BarrierStore(binding, host_id=binding.host_id,
                         live_assignment={assignment.session: assignment}.get)
    try:
        transition = store.acquire(assignment.session)
    except Conflict:
        print('blocked')
        return
    if transition.changed:
        store.require_writer(assignment.session, transition.claim.generation)
        with (Path(assignment.worktree) / 'actual-write').open('x') as sentinel:
            sentinel.write(assignment.session)
        print('started')
    else:
        print('replayed')


class ClaimTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve()
        self.repo = self.home / 'repo'
        self.repo.mkdir()
        git(self.repo, 'init', '-b', 'main')
        git(self.repo, 'config', 'user.email', 'same-account@example.com')
        git(self.repo, 'config', 'user.name', 'Same GitHub Account')
        cfg = json.loads((ROOT / '.workflow/config.json').read_text())
        cfg['repository'] = REPOSITORY
        (self.repo / '.workflow').mkdir()
        (self.repo / '.workflow/config.json').write_text(json.dumps(cfg))
        (self.repo / 'tracked').write_text('base')
        git(self.repo, 'add', '.')
        git(self.repo, 'commit', '-m', 'Initial fixture')
        self.first = self.worktree('first')
        self.second = self.worktree('second')
        self.assignments = {}
        self.a = self.bind('session-a', 'lead', self.first, 'edit', 'delegate')
        self.b = self.bind('session-b', 'lead', self.second, 'edit')
        self.coordinator = self.bind('coordinator', 'coordinator', self.repo, 'dispatch', 'transfer')
        self.registration = Registration(REPOSITORY, 'trusted-host', self.repo / '.git', uuid.uuid4().hex)
        self.store = self.open_store()
        self.store.provision()

    def worktree(self, branch):
        path = self.home / branch
        git(self.repo, 'worktree', 'add', '-b', branch, str(path))
        return path

    def bind(self, session, role, path, *grants, issue=35):
        assignment = Assignment(session, role, REPOSITORY, issue, git(path, 'branch', '--show-current'),
                                str(path), git(path, 'rev-parse', 'HEAD'), frozenset(grants))
        self.assignments[session] = assignment
        return assignment

    def open_store(self):
        return ClaimStore(self.registration, host_id=self.registration.host_id,
                          live_assignment=self.assignments.get)

    def race(self, first, second):
        barrier = self.home / 'start'
        registration = dict(asdict(self.registration), common_dir=str(self.registration.common_dir))
        children = []
        try:
            for index, assignment in enumerate((first, second)):
                payload = dict(registration=registration, assignment=assignment_data(assignment),
                               barrier=str(barrier), index=str(index))
                children.append(subprocess.Popen(
                    [sys.executable, __file__, json.dumps(payload)], text=True,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE))
            deadline = time.monotonic() + 15
            while not all((self.home / ('ready-' + str(index))).exists() for index in range(2)):
                if time.monotonic() > deadline or any(child.poll() is not None for child in children):
                    self.fail('Independent claimants did not reach the barrier')
                time.sleep(0.01)
            barrier.touch()
            results = []
            for child in children:
                stdout, stderr = child.communicate(timeout=15)
                self.assertEqual(child.returncode, 0, stderr)
                results.append(stdout.strip())
            return results
        finally:
            for child in children:
                if child.poll() is None:
                    child.kill()
                child.communicate()

    def test_independent_sessions_with_same_git_account_race_on_linked_worktrees(self):
        results = self.race(self.a, replace(self.b, repository=REPOSITORY.lower()))
        self.assertCountEqual(results, ['started', 'blocked'])
        winner = (self.a, self.b)[results.index('started')]
        paths = list(self.home.glob('*/actual-write'))
        self.assertEqual(paths, [Path(winner.worktree) / 'actual-write'])
        self.assertEqual(paths[0].read_text(), winner.session)
        current = self.open_store().inspect(self.coordinator.session)
        self.assertEqual(current.owner, winner.session)

    def test_duplicate_launch_request_cannot_start_twice(self):
        self.assertCountEqual(self.race(self.a, self.a), ['started', 'replayed'])
        self.assertEqual(list(self.home.glob('*/actual-write')), [self.first / 'actual-write'])

    def test_independent_issues_can_write_concurrently(self):
        self.assertEqual(self.race(self.a, replace(self.b, issue=36)), ['started', 'started'])
        self.assertEqual(len(list(self.home.glob('*/actual-write'))), 2)

    def test_different_issues_cannot_claim_the_same_checkout_concurrently(self):
        other = replace(self.a, session=self.b.session, issue=36)
        results = self.race(self.a, other)
        self.assertCountEqual(results, ['started', 'blocked'])
        self.assertEqual((self.first / 'actual-write').read_text(),
                         (self.a, other)[results.index('started')].session)

    def test_issue_pinned_stores_can_use_one_lead_for_separate_worktrees(self):
        other = replace(self.b, session=self.a.session, issue=36)
        incoming = replace(self.b, issue=self.a.issue)
        registry = {(assignment.session, assignment.issue): assignment
                    for assignment in (self.a, other, incoming, self.coordinator)}
        first = ClaimStore(self.registration, host_id=self.registration.host_id, issue=self.a.issue,
                           live_assignment=lambda session: registry.get((session, self.a.issue)))
        second = ClaimStore(self.registration, host_id=self.registration.host_id, issue=other.issue,
                            live_assignment=lambda session: registry.get((session, other.issue)))
        claim = first.acquire(self.a.session).claim
        other_claim = second.acquire(self.a.session).claim
        self.assertEqual((claim.issue, other_claim.issue), (self.a.issue, other.issue))
        self.assertNotEqual(claim.generation, other_claim.generation)
        with self.assertRaises(Conflict):
            first.transfer(self.coordinator.session, incoming.session, claim.generation,
                           stopped=True, preserved=True)
        self.assertEqual(first.require_writer(self.a.session, claim.generation), claim)
        self.assertEqual(second.require_writer(self.a.session, other_claim.generation), other_claim)

        registry[(self.a.session, self.a.issue)] = other
        with self.assertRaises(Invalid):
            first.acquire(self.a.session)

    def test_native_edit_requires_exact_live_parent_launch_and_file_scope(self):
        lead = self.bind(self.a.session, 'lead', self.first, 'edit', 'delegate', 'test')
        claim = self.store.acquire(lead.session).claim
        attempt = uuid.uuid4().hex
        task = NativeTask(lead, claim.generation, 'native-child', attempt, 'edit',
                          frozenset({'tracked', 'new-file'}))
        request = dict(handle=task.handle, attempt=attempt, action='edit',
                       paths=frozenset({'tracked'}))
        self.assertEqual(self.store.require_native(task, **request), claim)
        for override in (
            dict(handle='other-child'),
            dict(attempt=uuid.uuid4().hex),
            dict(action='test'),
            dict(paths=frozenset()),
            dict(paths=frozenset({'tracked', 'outside-scope'})),
        ):
            with self.subTest(override=override), self.assertRaises(Invalid):
                self.store.require_native(task, **(request | override))
        with self.assertRaises(Invalid):
            self.store.require_native(replace(task, handle=self.a.session),
                                      **(request | dict(handle=self.a.session)))
        with self.assertRaises(Invalid):
            paths = frozenset({'../tracked'})
            self.store.require_native(replace(task, files=paths), **(request | dict(paths=paths)))
        os.link(self.second / 'tracked', self.first / 'alias')
        (self.first / 'redirect').symlink_to(self.second / 'tracked')
        git(self.first, 'init', '-q', 'nested')
        for name in ('.workflow', 'alias', 'redirect', 'nested/new-file'):
            paths = frozenset({name})
            with self.subTest(name=name), self.assertRaises(Invalid):
                self.store.require_native(replace(task, files=paths), **(request | dict(paths=paths)))
        with self.assertRaises(Invalid):
            self.store.acquire(task.handle)
        with self.assertRaises(Invalid):
            self.store.release(task.handle, claim.generation, stopped=True, preserved=True)

        changed_parent = replace(lead, grants=lead.grants - {'test'})
        self.assignments[lead.session] = changed_parent
        with self.assertRaises((Invalid, Conflict)):
            self.store.require_native(task, **request)
        self.assignments[lead.session] = lead

        other = replace(self.b, session=lead.session, issue=36, grants=lead.grants)
        other_store = ClaimStore(self.registration, host_id=self.registration.host_id, issue=other.issue,
                                 live_assignment={other.session: other}.get)
        other_claim = other_store.acquire(other.session).claim
        with self.assertRaises((Invalid, Conflict)):
            other_store.require_native(replace(task, generation=other_claim.generation), **request)

        released = self.store.release(lead.session, claim.generation, stopped=True, preserved=True)
        new_claim = self.store.acquire(lead.session, expected=released.generation).claim
        with self.assertRaises((Invalid, Conflict)):
            self.store.require_native(task, **request)
        self.assertEqual(self.store.require_writer(lead.session, new_claim.generation), new_claim)

    def test_native_test_review_and_challenge_are_bounded_by_lead_grants(self):
        grants = frozenset({'edit', 'test', 'delegate', 'escalate', 'evidence'})
        lead = self.bind(self.a.session, 'lead', self.first, *grants)
        claim = self.store.acquire(lead.session).claim
        for action, needed in (('test', {'test', 'delegate'}), ('review', {'delegate'}),
                               ('challenge', {'escalate'})):
            task = NativeTask(lead, claim.generation, 'native-' + action, uuid.uuid4().hex,
                              action, frozenset())
            request = dict(handle=task.handle, attempt=task.attempt, action=action)
            if action in ('review', 'challenge'):
                request.update(fresh=True, report_only=True)
                for flag in ('fresh', 'report_only'):
                    with self.subTest(action=action, missing=flag), self.assertRaises(Invalid):
                        self.store.require_native(task, **(request | {flag: False}))
            self.assertEqual(self.store.require_native(task, **request), claim)
            for grant in needed:
                restricted = replace(lead, grants=grants - {grant})
                self.assignments[lead.session] = restricted
                with self.subTest(action=action, missing=grant), self.assertRaises(Invalid):
                    self.store.require_native(replace(task, parent=restricted), **request)
            self.assignments[lead.session] = lead

        for action in ('evidence', 'release', 'transfer'):
            with self.subTest(action=action), self.assertRaises(Invalid):
                attempt = uuid.uuid4().hex
                task = NativeTask(lead, claim.generation, 'native-child', attempt, action, frozenset())
                self.store.require_native(task, handle=task.handle, attempt=attempt, action=action)
        self.assertEqual(self.store.require_writer(lead.session, claim.generation), claim)

    def test_restart_recovers_same_claim_and_release_prevents_stale_replay(self):
        acquired = self.store.acquire(self.a.session)
        self.assertTrue(acquired.changed)
        restarted = self.open_store()
        replay = restarted.acquire(self.a.session)
        self.assertFalse(replay.changed)
        self.assertEqual(replay.claim, acquired.claim)
        stopped = dict(stopped=True, preserved=True)
        released = restarted.release(self.a.session, acquired.claim.generation, **stopped)
        self.assertEqual(released.state, 'released')
        self.assertEqual(restarted.inspect(self.coordinator.session), released)
        with self.assertRaises(Conflict):
            restarted.acquire(self.a.session)
        reacquired = restarted.acquire(self.a.session, expected=released.generation)
        self.assertTrue(reacquired.changed)
        self.assertNotEqual(reacquired.claim.generation, acquired.claim.generation)
        self.assertFalse(restarted.acquire(self.a.session, expected=released.generation).changed)
        with self.assertRaises(Conflict):
            restarted.release(self.a.session, acquired.claim.generation, **stopped)

    def test_outstanding_git_publication_keeps_checkout_reserved_after_caller_crash(self):
        import fcntl

        payload = dict(registration=dict(asdict(self.registration), common_dir=str(self.registration.common_dir)),
                       assignment=assignment_data(self.a), barrier=str(self.home / 'unused'),
                       interrupt_publisher=True)
        # Keep the real Git child waiting on its own ref until after its parent exits.
        git(self.store.path, 'config', 'core.filesRefLockTimeout', '10000')
        ref = self.store.path / self.store._ref(self.a.issue)
        ref.parent.mkdir(parents=True, exist_ok=True)
        blocker = ref.with_suffix('.lock')
        blocker.touch()
        try:
            result = subprocess.run([sys.executable, __file__, json.dumps(payload)], timeout=15)
            self.assertEqual(result.returncode, 73)
            self.assertFalse(ref.exists())
            directory = os.open(self.store.path, os.O_RDONLY | os.O_DIRECTORY)
            try:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
            finally:
                os.close(directory)
        finally:
            blocker.unlink()
        wait_for([ref])
        self.assertEqual(self.store.inspect(self.coordinator.session).owner, self.a.session)
        self.assignments[self.b.session] = replace(self.a, session=self.b.session, issue=36)
        with self.assertRaisesRegex(Conflict, 'dedicated'):
            self.store.acquire(self.b.session)

    def test_process_crash_after_atomic_acquire_does_not_enable_second_launch(self):
        payload = dict(registration=dict(asdict(self.registration), common_dir=str(self.registration.common_dir)),
                       assignment=assignment_data(self.a), barrier=str(self.home / 'unused'),
                       crash_after_commit=True)
        result = subprocess.run([sys.executable, __file__, json.dumps(payload)], timeout=15)
        self.assertEqual(result.returncode, 73)
        recovered = self.open_store()
        active = recovered.inspect(self.coordinator.session)
        self.assertEqual(active.owner, self.a.session)
        self.assertFalse(recovered.acquire(self.a.session).changed)
        with self.assertRaises(Conflict):
            recovered.acquire(self.b.session)
        with self.assertRaises(Invalid):
            recovered.transfer(self.coordinator.session, self.b.session, active.generation,
                               stopped=False, preserved=True)
        self.assertEqual(recovered.inspect(self.coordinator.session), active)

    def test_takeover_requires_exact_generation_and_explicit_stop_and_preservation(self):
        original = self.store.acquire(self.a.session).claim
        (self.first / 'tracked').write_text('uncommitted edit')
        (self.first / 'untracked').write_text('uncommitted file')
        git(self.first, 'add', 'tracked')
        before = git(self.first, 'status', '--porcelain')
        index = git(self.first, 'diff', '--cached')
        with self.assertRaises(Invalid):
            self.store.transfer(self.coordinator.session, self.b.session, original.generation,
                                stopped=False, preserved=True)
        with self.assertRaises(Invalid):
            self.store.transfer(self.coordinator.session, self.b.session, original.generation,
                                stopped=True, preserved=False)
        with self.assertRaises(Conflict):
            self.store.transfer(self.coordinator.session, self.b.session, uuid.uuid4().hex,
                                stopped=True, preserved=True)
        del self.assignments[self.a.session]
        new = self.store.transfer(self.coordinator.session, self.b.session, original.generation,
                                  stopped=True, preserved=True)
        self.assertTrue(new.changed)
        self.assertNotEqual(original.generation, new.claim.generation)
        replay = self.open_store().transfer(self.coordinator.session, self.b.session, original.generation,
                                            stopped=True, preserved=True)
        self.assertFalse(replay.changed)
        self.assertEqual(replay.claim, new.claim)
        with self.assertRaises(Conflict):
            self.store.acquire(self.b.session, expected=original.generation)
        self.assertEqual(self.store.require_writer(self.b.session, new.claim.generation), new.claim)
        self.assertEqual(git(self.first, 'status', '--porcelain'), before)
        self.assertEqual(git(self.first, 'diff', '--cached'), index)
        self.assertEqual((self.first / 'untracked').read_text(), 'uncommitted file')
        self.assignments[self.a.session] = self.a
        with self.assertRaises(Conflict):
            self.store.release(self.a.session, original.generation, stopped=True, preserved=True)
        with self.assertRaises(Conflict):
            self.store.require_writer(self.a.session, original.generation)

    def test_revision_change_requires_fresh_assignment_and_explicit_refresh(self):
        claim = self.store.acquire(self.a.session).claim
        git(self.first, 'commit', '--allow-empty', '-m', 'advance target')
        with self.assertRaises(Invalid):
            self.store.refresh(self.a.session, claim.generation)
        refreshed = self.bind(self.a.session, self.a.role, self.first, *self.a.grants)
        with self.assertRaises(Conflict):
            self.store.require_writer(self.a.session, claim.generation)
        current = self.store.refresh(self.a.session, claim.generation).claim
        with self.assertRaises(Conflict):
            self.store.transfer(self.coordinator.session, self.a.session, claim.generation,
                                stopped=True, preserved=True)
        self.assertEqual(current.revision, refreshed.revision)
        self.assertNotEqual(current.generation, claim.generation)
        self.assertEqual(self.store.require_writer(self.a.session, current.generation), current)
        with self.assertRaises(Conflict):
            self.store.release(self.a.session, claim.generation, stopped=True, preserved=True)

    def test_worker_needs_live_parent_exact_generation_and_bounded_assignment(self):
        claim = self.store.acquire(self.a.session).claim
        grants = frozenset({'edit'})
        worker = delegate(self.a, session='worker', grants=grants)
        self.assignments[worker.session] = worker
        with self.assertRaises(Invalid):
            self.store.acquire(worker.session)
        self.assertEqual(self.store.require_worker(self.a.session, worker.session, claim.generation,
                                                  grants=grants), claim)
        with self.assertRaises(Invalid):
            self.store.require_worker(self.a.session, worker.session, claim.generation,
                                      grants=frozenset({'test'}))
        self.store.release(self.a.session, claim.generation, stopped=True, preserved=True)
        with self.assertRaises(Conflict):
            self.store.require_worker(self.a.session, worker.session, claim.generation, grants=grants)

    def test_test_only_worker_needs_exact_live_delegation_and_generation(self):
        lead = self.bind(self.a.session, 'lead', self.first, 'edit', 'delegate', 'test')
        claim = self.store.acquire(lead.session).claim
        grants = frozenset({'test'})
        worker = delegate(lead, session='worker', grants=grants)
        self.assignments[worker.session] = worker
        self.assertEqual(self.store.require_worker(lead.session, worker.session, claim.generation,
                                                  grants=grants), claim)

        for requested in (frozenset(), frozenset({'evidence'}), frozenset({'edit'}), grants | {'edit'}):
            with self.subTest(requested=requested), self.assertRaises(Invalid):
                self.store.require_worker(lead.session, worker.session, claim.generation, grants=requested)
        with self.assertRaises(Invalid):
            self.store.require_writer(worker.session, claim.generation)
        with self.assertRaises(Conflict):
            self.store.require_worker(lead.session, worker.session, uuid.uuid4().hex, grants=grants)

        for assignment in (replace(worker, issue=worker.issue + 1),
                           replace(worker, grants=grants | {'edit'})):
            with self.subTest(assignment=assignment), self.assertRaises(Invalid):
                self.assignments[worker.session] = assignment
                self.store.require_worker(lead.session, worker.session, claim.generation, grants=grants)
        self.assignments[worker.session] = worker

        for revoked in ('delegate', 'test'):
            with self.subTest(revoked=revoked), self.assertRaises(Invalid):
                self.assignments[lead.session] = replace(lead, grants=lead.grants - {revoked})
                self.store.require_worker(lead.session, worker.session, claim.generation, grants=grants)
        self.assignments[lead.session] = lead

        self.store.release(lead.session, claim.generation, stopped=True, preserved=True)
        with self.assertRaises(Conflict):
            self.store.require_worker(lead.session, worker.session, claim.generation, grants=grants)

    def test_worker_cannot_mix_claim_and_delegation_from_different_issues(self):
        claim = self.store.acquire(self.a.session).claim
        self.assignments[self.b.session] = replace(self.b, issue=36)
        self.store.acquire(self.b.session)
        moved = replace(self.a, issue=36)
        grants = frozenset({'edit'})
        self.assignments['worker'] = delegate(moved, session='worker', grants=grants)

        def lookup(session):
            assignment = self.assignments[session]
            if session == self.a.session:
                self.assignments[session] = moved
            return assignment

        self.store.live_assignment = lookup
        with self.assertRaises(Invalid):
            self.store.require_worker(self.a.session, 'worker', claim.generation, grants=grants)

    def test_read_only_escalation_lifecycle_does_not_mutate_holder(self):
        claim = self.store.acquire(self.a.session).claim
        path = self.worktree('challenge')
        reviewer = self.bind('reviewer', 'escalation-reviewer', path, 'challenge', 'edit', 'transfer')
        self.assertEqual(self.store.review(reviewer.session), reviewer)
        self.assertEqual(git(path, 'show', f'{reviewer.revision}:tracked'), 'base')
        for operation in (
            lambda: self.store.acquire(reviewer.session),
            lambda: self.store.require_writer(reviewer.session, claim.generation),
            lambda: self.store.refresh(reviewer.session, claim.generation),
            lambda: self.store.release(reviewer.session, claim.generation, stopped=True, preserved=True),
            lambda: self.store.transfer(reviewer.session, self.b.session, claim.generation,
                                        stopped=True, preserved=True),
        ):
            with self.assertRaises(Invalid):
                operation()
        self.assertEqual(self.store.inspect(self.coordinator.session), claim)
        # Host expires the authorization because the bounded attempt timed out.
        del self.assignments[reviewer.session]
        with self.assertRaises(Invalid):
            self.store.review(reviewer.session)
        self.assertEqual(self.store.inspect(self.coordinator.session), claim)
        # A finished read-only run is likewise just a host event.
        self.assignments[reviewer.session] = reviewer
        self.store.review(reviewer.session)
        self.assertEqual(git(path, 'status', '--porcelain'), '')
        del self.assignments[reviewer.session]
        self.assertEqual(self.store.require_writer(self.a.session, claim.generation), claim)

    def test_fail_closed_on_unknown_host_clone_target_and_authority(self):
        with self.assertRaises(Invalid):
            ClaimStore(None, host_id='trusted-host', live_assignment=self.assignments.get)
        with self.assertRaises(Invalid):
            ClaimStore(self.registration, host_id='other-host', live_assignment=self.assignments.get)
        rebound = ClaimStore(replace(self.registration, host_id='other-host'), host_id='other-host',
                             live_assignment=self.assignments.get)
        with self.assertRaises(Conflict):
            rebound.acquire(self.a.session)
        clone = self.home / 'clone'
        git(self.home, 'clone', str(self.repo), str(clone))
        other = self.bind('other', 'lead', clone, 'edit')
        with self.assertRaisesRegex(Invalid, 'registered common directory'):
            self.store.acquire(other.session)
        self.assertFalse((clone / '.git/workflow-claims.git').exists())
        alias = ClaimStore(replace(self.registration, repository='different/project'),
                           host_id=self.registration.host_id,
                           live_assignment=self.assignments.get)
        cfg = clone / '.workflow/config.json'
        cfg.write_text(cfg.read_text().replace(REPOSITORY, 'different/project'))
        alias_session = replace(self.a, repository='different/project')
        self.assignments[self.a.session] = alias_session
        worktree_cfg = self.first / '.workflow/config.json'
        worktree_cfg.write_text(cfg.read_text())
        with self.assertRaisesRegex(Conflict, 'does not match'):
            alias.acquire(alias_session.session)
        worktree_cfg.write_text((self.repo / '.workflow/config.json').read_text())
        self.assignments[self.a.session] = replace(self.a, branch=self.b.branch)
        with self.assertRaises(Invalid):
            self.store.acquire(self.a.session)
        self.assignments[self.a.session] = self.a
        cfg = self.first / '.workflow/config.json'
        cfg.write_text(cfg.read_text().replace(REPOSITORY, 'different/project'))
        with self.assertRaisesRegex(Invalid, 'checkout configuration'):
            self.store.acquire(self.a.session)
        cfg.write_text((self.repo / '.workflow/config.json').read_text())
        self.store.path.rename(self.home / 'displaced-authority')
        with self.assertRaisesRegex(Conflict, 'missing or relocated'):
            self.store.acquire(self.a.session)
        self.assertFalse(self.store.path.exists())

    def test_damaged_active_object_cannot_replay_a_released_record(self):
        def blob():
            oid = git(self.store.path, 'show-ref').split()[0]
            return self.store.path / 'objects' / oid[:2] / oid[2:]

        claim = self.store.acquire(self.a.session).claim
        released = self.store.release(self.a.session, claim.generation, stopped=True, preserved=True)
        stale_bytes = blob().read_bytes()
        self.store.acquire(self.a.session, expected=released.generation)
        active = blob()
        active.chmod(0o600)
        active.write_bytes(stale_bytes)
        with self.assertRaises(Conflict):
            self.store.inspect(self.coordinator.session)
        with self.assertRaises(Conflict):
            self.store.acquire(self.b.session, expected=released.generation)

    def test_corrupt_records_and_symbolic_refs_never_authorize_launch(self):
        ref = 'refs/claims/' + REPOSITORY.lower().encode('ascii').hex() + '/35'
        oid = git(self.store.path, 'hash-object', '-w', '--stdin', data=b'{}')
        git(self.store.path, 'update-ref', ref, oid)
        with self.assertRaisesRegex(Conflict, 'Corrupt or ambiguous'):
            self.store.acquire(self.a.session)
        git(self.store.path, 'symbolic-ref', ref, 'refs/claims/missing')
        with self.assertRaisesRegex(Conflict, 'direct object'):
            self.store.acquire(self.a.session)

    def test_private_claims_do_not_appear_in_mirrored_consumer(self):
        claim = self.store.acquire(self.a.session).claim
        mirror = self.home / 'mirror.git'
        git(self.home, 'clone', '--mirror', str(self.repo), str(mirror))
        self.assertNotIn('refs/claims', git(mirror, 'show-ref'))
        oid = git(self.store.path, 'show-ref').split()[0]
        result = subprocess.run(['git', '-C', str(mirror), 'cat-file', '-e', oid], capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.store.require_writer(self.a.session, claim.generation), claim)


if __name__ == '__main__':
    contend(json.loads(sys.argv[1]))
