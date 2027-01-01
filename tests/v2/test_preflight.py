import pathlib
import sys
import unittest
from dataclasses import replace

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/workflow'))
from records import Assignment, Execution, Probe, permits, preflight


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.assignment = Assignment(
            session='assigned-session', role='worker', repository='example/consumer',
            issue=39, branch='feat/issue-39', worktree='worktrees/issue-39',
            revision='a' * 40, grants=frozenset({'edit', 'test'}),
        )
        self.expected = Execution(
            assignment=self.assignment, generation='assignment-3', workflow_revision='b' * 40,
            approval_route='review-required', sandbox='assigned-checkout', channel='handoff-channel',
            capabilities=frozenset({'read-checkout', 'write-assigned-files'}),
            profile=('implementation-model', 'standard'),
        )
        self.observed = replace(self.expected, capabilities=self.expected.capabilities | {'run-tests'})
        self.probe = Probe(attempt='start-1', session=self.assignment.session,
                           generation=self.expected.generation, channel=self.expected.channel,
                           status='confirmed', timely=True)

    def decide(self, *, expected=None, observed=None, **changes):
        inputs = dict(action='edit', authorized=True, ready=True, ownership_verified=True,
                      provenance_verified=True, attempt='start-1', probe=self.probe,
                      recovery=False, delivery='unsent')
        return preflight(expected or self.expected, observed or self.observed, **(inputs | changes))

    def assert_held(self, **changes):
        result = self.decide(**changes)
        self.assertEqual(result.outcome, 'hold')
        self.assertTrue(result.reason)
        self.assertTrue(result.next_action)
        self.assertNotIn('private-value', result.reason + ' ' + result.next_action)
        return result

    def test_completed_preflight_allows_first_dispatch_for_host_neutral_profiles(self):
        self.assertEqual(self.decide().outcome, 'eligible')
        reviewer = replace(self.assignment, role='reviewer', grants=frozenset({'review'}))
        explicit_review = replace(self.expected, assignment=reviewer,
                                  capabilities=frozenset({'read-checkout'}),
                                  profile=('review-model', 'extended'))
        live_review = replace(self.observed, assignment=replace(reviewer),
                              capabilities=frozenset({'read-checkout'}), profile=('review-model', 'extended'))
        self.assertEqual(self.decide(expected=explicit_review, observed=live_review,
                                     action='review').outcome, 'eligible')
        self.assertEqual(self.decide(expected=replace(self.expected, profile=None),
                                     observed=replace(self.observed, profile=None)).outcome, 'eligible')

    def test_standard_sandbox_review_keeps_authority_and_session_checks(self):
        reviewer = replace(self.assignment, session='fresh-review', role='reviewer',
                           grants=frozenset({'review'}))
        strict = replace(self.expected, assignment=reviewer, sandbox='read-only',
                         capabilities=frozenset({'read-checkout', 'coordinate'}))
        blocked = replace(self.probe, session=reviewer.session, status='blocked')
        self.assert_held(expected=strict, observed=strict, probe=blocked, action='review')

        fresh = replace(reviewer, session='standard-review')
        standard = replace(strict, assignment=fresh, sandbox='standard')
        actual = replace(standard, capabilities=standard.capabilities | {'write-checkout'})
        probe = replace(blocked, session=fresh.session, status='confirmed', attempt='new-launch')
        facts = dict(expected=standard, observed=actual, probe=probe, attempt=probe.attempt,
                     action='review')
        self.assertEqual(self.decide(**facts).outcome, 'eligible')
        self.assert_held(**(facts | dict(expected=replace(standard, sandbox='read-only'))))
        self.assert_held(**(facts | dict(probe=replace(probe, status='blocked'))))
        self.assert_held(**(facts | dict(probe=blocked)))
        self.assert_held(**(facts | dict(ownership_verified=False)))
        stale = replace(actual, assignment=replace(fresh, revision='c' * 40))
        self.assert_held(**(facts | dict(observed=stale)))
        for action in ('edit', 'publish', 'approve', 'transfer', 'delegate'):
            self.assert_held(**(facts | dict(action=action)))
        resume = facts | dict(recovery=True, delivery='confirmed', attempt='resume',
                              probe=replace(probe, attempt='resume'))
        self.assertEqual(self.decide(**resume).outcome, 'reattach')
        self.assert_held(**(resume | dict(observed=replace(actual, sandbox=None))))

    def test_escalation_reviewer_cannot_skip_required_pair(self):
        reviewer = replace(self.assignment, role='escalation-reviewer', grants=frozenset({'challenge'}))
        request = replace(self.expected, assignment=reviewer, profile=None)
        self.assert_held(expected=request, observed=replace(request), action='challenge')

    def test_authority_readiness_writer_and_workflow_evidence_are_required(self):
        for field in ('authorized', 'ready', 'ownership_verified', 'provenance_verified'):
            with self.subTest(field=field):
                self.assert_held(**{field: False})
        self.assert_held(action='merge')

    def test_live_assignment_must_match_every_requested_target_field(self):
        differences = dict(session='private-value', role='lead', repository='private-value/consumer',
                           issue=40, branch='feat/private-value', worktree='worktrees/private-value',
                           revision='c' * 40, grants=frozenset({'test'}))
        for field, value in differences.items():
            with self.subTest(field=field):
                assigned = replace(self.assignment, **{field: value})
                self.assert_held(observed=replace(self.observed, assignment=assigned))
        self.assert_held(observed=replace(self.observed, generation='assignment-4'))
        self.assert_held(observed=replace(self.observed, workflow_revision='c' * 40))

    def test_host_must_observe_capabilities_and_both_effective_profile_values(self):
        self.assert_held(observed=replace(self.observed, capabilities=frozenset({'read-checkout'})))
        unavailable = self.assert_held(observed=replace(self.observed, profile=None))
        for profile in (('private-value', 'standard'), ('implementation-model', 'lower')):
            with self.subTest(profile=profile):
                mismatch = self.assert_held(observed=replace(self.observed, profile=profile))
                self.assertNotEqual(unavailable.reason, mismatch.reason)

    def test_communication_probe_must_be_live_and_bound_to_assignment(self):
        differences = dict(status='blocked', timely=False, session='private-value',
                           generation='assignment-4', channel='private-value')
        for field, value in differences.items():
            with self.subTest(field=field):
                self.assert_held(probe=replace(self.probe, **{field: value}))
        self.assert_held(probe=replace(self.probe, status='uncertain'))
        self.assert_held(observed=replace(self.observed, channel='private-value'))

    def test_recovery_requires_a_fresh_probe_and_current_host_settings(self):
        recovery = dict(recovery=True, delivery='confirmed', attempt='restart-1')
        self.assert_held(**recovery)
        recovery['probe'] = replace(self.probe, attempt='restart-1')
        self.assertEqual(self.decide(**recovery).outcome, 'reattach')
        self.assert_held(authorized=False, **recovery)
        self.assert_held(observed=replace(self.observed,
                                          assignment=replace(self.assignment, grants=frozenset({'test'}))),
                         **recovery)
        for field in ('approval_route', 'sandbox'):
            with self.subTest(field=field):
                self.assert_held(observed=replace(self.observed, **{field: 'private-value'}),
                                 **recovery)

    def test_busy_blocked_stale_interrupted_and_uncertain_delivery_cannot_replay(self):
        for delivery in ('busy', 'blocked', 'stale', 'interrupted', 'uncertain', 'private-value'):
            for recovery in (False, True):
                with self.subTest(delivery=delivery, recovery=recovery):
                    self.assert_held(recovery=recovery, delivery=delivery)
        self.assert_held(recovery=False, delivery='confirmed')
        self.assert_held(recovery=True, delivery='unsent')

    def test_standalone_continues_with_existing_assignment_permissions(self):
        standalone = replace(self.assignment, role='standalone')
        self.assertTrue(permits(standalone, 'edit', session=standalone.session,
                                repository=standalone.repository, issue=standalone.issue,
                                branch=standalone.branch, worktree=standalone.worktree,
                                revision=standalone.revision))
