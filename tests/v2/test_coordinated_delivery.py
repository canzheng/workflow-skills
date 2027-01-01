"""Exercise coordinated delivery through a pinned consumer installation."""
import json
from dataclasses import replace
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from uuid import uuid4


class CoordinatedDeliveryTests(unittest.TestCase):
    def test_pinned_consumer_replays_advisories_and_reconciles_live_evidence(self):
        from test_setup import ROOT, commit, init, run

        with tempfile.TemporaryDirectory() as directory:
            base = pathlib.Path(directory).resolve()
            source = base / 'source'
            target = base / 'consumer'
            init(source)
            init(target)
            bundle = '.workflow/bundle.json'
            manifest = json.loads((ROOT / bundle).read_text())
            for path in (bundle, *manifest['assets']):
                destination = source / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / path, destination)
            revision = commit(source)
            run('setup', '--source', source, '--revision', revision, '--target', target,
                '--repository', 'fixture/consumer', '--apply')
            (target / 'handoff.py').write_text('raise RuntimeError("project shadow module")')
            commit(target)
            run('check', '--repo', target)
            command = [sys.executable, '-I', '-B', str(pathlib.Path(__file__).resolve()),
                       str(target), uuid4().hex]

            def invoke(*args):
                result = subprocess.run(command + list(args), cwd=target, capture_output=True,
                                        text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                return result.stdout.strip()

            # A separate installation keeps the earlier independent-session
            # scenario and its operational claim authority intact.
            manual = base / 'manual'
            init(manual)
            run('setup', '--source', source, '--revision', revision, '--target', manual,
                '--repository', 'fixture/consumer', '--apply')
            commit(manual)
            subprocess.run([sys.executable, '-I', '-B', str(pathlib.Path(__file__).resolve()),
                            str(manual), uuid4().hex, 'manual'], cwd=manual, check=True, timeout=30)
            run('check', '--repo', manual)
            generation = invoke()
            self.assertTrue(generation)
            invoke(generation)
            guide = (target / 'docs/workflow/agent-handoff.md').read_text()
            sample = re.search(r'```python\n(.*?)\n```', guide, re.S).group(1)
            subprocess.run([sys.executable, '-I', '-B', '-'], cwd=target, input=sample,
                           text=True, check=True)
            subprocess.run([sys.executable, '.agents/tools/workflow/workflow.py', 'check',
                            '--repo', '.'], cwd=target, check=True, capture_output=True)
            self.assertEqual(run('bootstrap', '--repo', target, '--source', source,
                                 '--apply')['changes'], [])
            self.assertEqual(run('setup', '--source', source, '--revision', revision, '--target',
                                 target, '--repository', 'fixture/consumer')['changes'], [])


def exercise(target, authority, generation=None):
    from claims import ClaimStore, Registration
    from core import Invalid, git
    from handoff import Replay, Route
    from records import Assignment, delegate

    branch = git(target, 'symbolic-ref', '--short', 'HEAD').decode().strip()
    revision = git(target, 'rev-parse', 'HEAD').decode().strip()
    repository = 'fixture/consumer'
    binding = dict(repository=repository, issue=1, branch=branch, worktree=str(target), revision=revision)
    lead = Assignment(session='lead', role='lead',
                      grants=frozenset({'edit', 'test', 'delegate', 'escalate'}), **binding)
    reviewer = Assignment(session='reviewer', role='escalation-reviewer', grants=frozenset({'challenge'}), **binding)
    worker_grants = frozenset({'edit'})
    worker = delegate(lead, session='worker', grants=worker_grants)
    competitor = replace(lead, session='competitor')
    assignments = {actor.session: actor for actor in (lead, worker, reviewer, competitor)}
    registration = Registration(repository, 'test-host', target / '.git', authority)

    store = ClaimStore(registration, host_id='test-host', live_assignment=assignments.get)
    if generation is not None:
        assert store.require_writer(lead.session, generation).generation == generation
        worker_claim = store.require_worker(lead.session, worker.session, generation, grants=worker_grants)
        assert worker_claim.generation == generation
        exercise_preflight(target, store, lead, generation, recovery=True)
        return

    store.provision()
    claim = store.acquire(lead.session, expected=None).claim
    exercise_preflight(target, store, lead, claim.generation, recovery=False)
    assert store.require_worker(lead.session, worker.session, claim.generation, grants=worker_grants) == claim
    tester = delegate(lead, session='tester', grants=frozenset({'test'}))
    assignments[tester.session] = tester
    assert store.require_worker(lead.session, tester.session, claim.generation, grants=tester.grants) == claim
    assert git(target, 'rev-parse', 'HEAD').decode().strip() == tester.revision
    independent = Assignment(session='fresh', role='reviewer', grants=frozenset({'review'}), **binding)
    assignments[independent.session] = independent
    assert store.review(independent.session) == independent
    with unittest.TestCase().assertRaises(Invalid):
        store.acquire(independent.session)
    assert git(target, 'show', f'{independent.revision}:.workflow/config.json')
    assert git(target, 'status', '--porcelain') == b''
    assert store.require_writer(lead.session, claim.generation) == claim

    replay = Replay()
    artifact = 'https://github.com/fixture/consumer/pull/1'
    request_route = Route(lead.session, reviewer.session, repository, 1, revision,
                          frozenset({'ESCALATION_REQUEST'}), 'lead', 'escalation-reviewer')
    result_route = Route(reviewer.session, lead.session, repository, 1, revision,
                         frozenset({'ESCALATION_RESULT'}), 'escalation-reviewer', 'lead')
    request = dict(version=1, event_id='request-1', sender=lead.session, recipient=reviewer.session,
                   repository=repository, issue=1, type='ESCALATION_REQUEST', revision=revision,
                   requested_action='challenge_assumption',
                   evidence=dict(risk='Producer revision may be stale', question='Does delivery remain current?',
                                 links=[artifact], profile='advisory', limits='Read-only, one response'))
    review_result = dict(version=1, event_id='result-1', sender=reviewer.session, recipient=lead.session,
                         repository=repository, issue=1, type='ESCALATION_RESULT', revision=revision,
                         correlation_id=request['event_id'], requested_action='consider_findings',
                         evidence=dict(reviewer=reviewer.session, status='available',
                                       effective_profile=dict(model='test-model', effort='high'),
                                       counterexample='None observed', test='Compare revisions',
                                       observed='Revision matched during review',
                                       proposed='Repeat after a change', uncertainty='Later revisions unverified'))
    review_profile = ('test-model', 'high')
    admission = dict(artifact_access=True, review_available=True,
                     review_profile='advisory', effective_profile=review_profile)
    assert replay.receive(request, request_route, **admission) == 'received'
    store.review(reviewer.session)
    check = unittest.TestCase()
    with check.assertRaises(Invalid):
        store.acquire(reviewer.session, expected=claim.generation)
    with check.assertRaises(Invalid):
        store.transfer(reviewer.session, worker.session, claim.generation, stopped=True, preserved=True)
    assert replay.receive(request, request_route, **admission) == 'duplicate'

    # The host drops the reviewer's session after the timeout.
    del assignments[reviewer.session]
    with check.assertRaises(Invalid):
        store.review(reviewer.session)
    assert store.require_writer(lead.session, claim.generation) == claim
    assignments[reviewer.session] = reviewer
    assert replay.receive(review_result, result_route, effective_profile=review_profile) == 'available'
    assert store.require_writer(lead.session, claim.generation) == claim
    exercise_reconciliation(lead, artifact, replay, result_route, review_result)
    assert store.require_writer(lead.session, claim.generation) == claim
    print(claim.generation)


def exercise_workstream(target, authority):
    """Run the installed manual adapter with a single handle in two worktrees."""
    from claims import ClaimStore, Registration
    from core import Conflict, git
    from records import Assignment

    registration = Registration('fixture/consumer', 'manual', target / '.git', authority)
    bindings = {}
    guide = (target / 'docs/workflow/claims.md').read_text()
    example = next(block for block in re.findall(r'```python\n(.*?)\n```', guide, re.S)
                   if 'def claim_issue(' in block)
    adapter = {}
    exec(compile(example, 'claims.md', 'exec'), adapter)
    ClaimStore(registration, host_id='manual', live_assignment=bindings.get).provision()
    lead = 'native-lead'
    head = git(target, 'rev-parse', 'HEAD').decode().strip()
    claims = {}
    for issue in (12, 19):
        path = target.parent / f'work-{issue}'
        branch = f'work-{issue}'
        git(target, 'worktree', 'add', '-b', branch, str(path), head)
        bindings[lead, issue] = Assignment(lead, 'lead', registration.repository, issue, branch,
                                           str(path), head, frozenset({'edit', 'delegate'}))
        claims[issue] = adapter['claim_issue'](registration, 'manual', bindings, lead, issue)
        assert claims[issue].issue == issue

    first = adapter['for_issue'](registration, 'manual', bindings, 12)
    second = adapter['for_issue'](registration, 'manual', bindings, 19)
    assert adapter['claim_issue'](registration, 'manual', bindings, lead, 12) is None
    files = frozenset({'result'})
    worker = adapter['NativeTask'](bindings[lead, 12], claims[12].generation, 'child',
                                   'task-12', 'edit', files)
    writer = first.require_native(worker, handle='child', attempt='task-12', action='edit', paths=files)
    (pathlib.Path(writer.worktree) / 'result').write_text('12')
    reviewer = adapter['NativeTask'](bindings[lead, 19], claims[19].generation, 'reviewer',
                                     'task-19', 'review', frozenset())
    reviewed = second.require_native(reviewer, handle='reviewer', attempt='task-19',
                                     action='review', fresh=True, report_only=True)
    assert git(pathlib.Path(reviewed.worktree), 'status', '--porcelain') == b''
    assert reviewed == claims[19]
    first.release(lead, writer.generation, stopped=True, preserved=True)
    with unittest.TestCase().assertRaises(Conflict):
        first.require_native(worker, handle='child', attempt='task-12', action='edit', paths=files)
    assert second.require_writer(lead, reviewed.generation) == reviewed
    assert (pathlib.Path(writer.worktree) / 'result').read_text() == '12'


def exercise_preflight(target, store, lead, generation, recovery):
    from core import Conflict
    from handoff import Replay, Route
    from records import Execution, Probe, preflight

    pin = json.loads((target / '.workflow/install-manifest.json').read_text())['source_revision']
    required = Execution(lead, generation, pin, 'designated-approver', 'worktree', 'peer',
                         frozenset({'send', 'receive'}), None)
    current = store.require_writer(lead.session, generation)
    observed = replace(required, assignment=store.live_assignment(lead.session), generation=current.generation)
    route = Route(lead.session, 'peer', lead.repository, lead.issue, lead.revision,
                  frozenset({'QUESTION'}), 'lead', 'lead')
    reverse = Route('peer', lead.session, lead.repository, lead.issue, lead.revision,
                    frozenset({'ACK'}), 'lead', 'lead')
    replay = Replay()
    envelope = dict(version=1, repository=lead.repository, issue=lead.issue, revision=lead.revision)
    attempt = uuid4().hex

    def send(event_id):
        question = dict(envelope, sender=lead.session, recipient='peer', event_id=event_id,
                        type='QUESTION', requested_action='answer_question',
                        evidence=dict(question='Route available?', context='Harmless probe'))
        assert replay.receive(question, route) == 'received'

    def receipt(event_id):
        ack = dict(envelope, sender='peer', recipient=lead.session, event_id=uuid4().hex,
                   type='ACK', correlation_id=event_id, requested_action='record_receipt', evidence={})
        assert replay.receive(ack, reverse) == 'acknowledged'
        return Probe(ack['correlation_id'], ack['recipient'], current.generation, 'peer', 'confirmed', True)

    # Adapter observations stand in for the host's live policy and probe deadline.
    facts = dict(action='edit', authorized=True, ready=True, ownership_verified=True,
                 provenance_verified=True, attempt=attempt, recovery=recovery,
                 delivery='confirmed' if recovery else 'unsent')

    def decide(probe, **overrides):
        return preflight(required, observed, probe=probe, **(facts | overrides)).outcome

    send('previous')
    send(attempt)
    assert decide(receipt('previous')) == 'hold'
    assert decide(None) == 'hold'  # Session started but communication needs intervention.
    fresh = receipt(attempt)
    assert decide(fresh, delivery='uncertain') == 'hold'
    assert decide(fresh, authorized=False) == 'hold'
    assert decide(fresh) == ('reattach' if recovery else 'eligible')
    try:
        store.require_writer('competitor', generation)
    except Conflict:
        assert decide(fresh, ownership_verified=False) == 'hold'
    else:
        raise AssertionError('Competing session passed ownership check')
    assert store.require_writer(lead.session, generation) == current


def exercise_reconciliation(lead, artifact, replay, result_route, review_result):
    from reconcile import Delivery, Issue, PhaseGrant, Readiness, Target, preview, reconcile

    repository = lead.repository
    prefix = f'https://github.com/{repository}/issues/'
    producer, eligible, fan_in, deferred, unauthorized = [prefix + str(n) for n in range(1, 6)]
    independent = 'https://github.com/fixture/other/issues/1'
    consumers = (eligible, fan_in, deferred, unauthorized)
    blocked = frozenset({'wf:backlog', 'wf:blocked', 'team-owned'})
    ready = frozenset({'wf:ready', 'team-owned'})

    def issue(url, *requires, labels=blocked, state='open', reason=None):
        body = f'<!-- workflow-requires: {json.dumps(requires)} -->\n\n## Dependencies\n'
        body += '\n'.join(f'- {dependency} supplies required behavior' for dependency in requires)
        return Issue(url, body, state, reason, labels)

    issues = {
        producer: issue(producer, labels=frozenset({'wf:done'}), state='closed', reason='completed'),
        independent: issue(independent, labels=frozenset({'wf:ready'})),
        eligible: issue(eligible, producer),
        fan_in: issue(fan_in, producer, independent),
        deferred: issue(deferred, producer, labels=frozenset({'wf:backlog', 'wf:deferred'})),
        unauthorized: issue(unauthorized, producer),
    }
    initial = {url: issues[url].labels for url in consumers}
    target = Target(repository, 'main', lead.revision)
    delivery = None
    edits = []

    def edit_labels(url, *, add, remove):
        edits.append(url)
        issues[url] = replace(issues[url], labels=(issues[url].labels | add) - remove)

    coordinator = replace(lead, session='coordinator', role='coordinator', issue=2, grants=frozenset({'phase'}))
    grant = PhaseGrant(coordinator, coordinator.session, coordinator.branch, coordinator.worktree, coordinator.revision)
    reads = dict(read_issue=issues.__getitem__,
                 read_target=lambda consumer, prerequisite: target,
                 read_delivery=lambda consumer, prerequisite, live_target: delivery,
                 read_readiness=lambda consumer: Readiness(batch_eligible=True, may_clear_blocked=True))

    def run():
        return reconcile(consumers, approved=preview(consumers, **reads), **reads,
                         read_grant=lambda url: grant if url == eligible else None, edit_labels=edit_labels)

    # Completed closure plus a favorable result leaves the producer unverified.
    run()
    assert {url: issues[url].labels for url in consumers} == initial
    assert edits == []

    # The manual coordinator run discovers acceptance without a delivery notification.
    delivery = Delivery(producer, artifact, lead.revision, target, base_branch='main', merged=True,
                        merge_reachable=True, acceptance_verified=True, retained_content_verified=True)
    results = run()
    assert [result.proposal.consumer for result in results if result.outcome == 'applied'] == [eligible]
    assert results[-1].outcome.startswith('held:')
    assert {url: issues[url].labels for url in consumers} == {**initial, eligible: ready}
    assert set(edits) == {eligible}
    edits.clear()
    run()
    assert edits == []

    # A changed target makes old evidence stale. Replay cannot clear the resulting hold.
    target = replace(target, revision='e' * 40)
    new_route = replace(result_route, revision=target.revision)
    assert replay.receive(review_result, new_route, effective_profile=('test-model', 'high')) == 'duplicate'
    results = run()
    assert any('does not cover live intended target' in reason for reason in results[0].proposal.reasons)
    assert issues[eligible].labels == ready
    assert edits == []

    delivery = replace(delivery, target=target, retained_content_verified=False)
    run()
    assert {url: issues[url].labels for url in consumers} == initial
    assert set(edits) == {eligible}
    edits.clear()
    run()
    assert edits == []


if __name__ == '__main__':
    consumer = pathlib.Path(sys.argv[1])
    sys.path.insert(0, str(consumer / '.agents/tools/workflow'))
    if sys.argv[3:] == ['manual']:
        exercise_workstream(consumer, sys.argv[2])
    else:
        exercise(consumer, *sys.argv[2:])
