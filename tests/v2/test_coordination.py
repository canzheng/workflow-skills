import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/workflow'))
from core import Invalid
from records import Assignment, delegate, permits, review_route


TARGET = {
    'repository': 'example/workflow-consumer',
    'issue': 33,
    'branch': 'feat/issue-33',
    'worktree': 'worktrees/issue-33',
    'revision': 'a' * 40,
}


class AssignmentTests(unittest.TestCase):
    def test_two_sessions_sharing_one_github_login_have_distinct_permissions(self):
        lead_session = 'octocat/lead-session'
        worker_session = 'octocat/worker-session'
        lead = Assignment(session=lead_session, role='lead',
                          grants=frozenset({'edit', 'delegate'}), **TARGET)
        worker = Assignment(session=worker_session, role='worker',
                            grants=frozenset({'edit', 'test', 'evidence'}), **TARGET)

        self.assertTrue(permits(lead, 'delegate', session=lead_session, **TARGET))
        self.assertTrue(permits(worker, 'edit', session=worker_session, **TARGET))
        self.assertFalse(permits(lead, 'edit', session=worker_session, **TARGET))
        self.assertFalse(permits(worker, 'edit', session=lead_session, **TARGET))
        self.assertFalse(permits(lead, 'delegate', session='octocat', **TARGET))

    def test_worker_cannot_reuse_assignment_for_a_different_target(self):
        worker = Assignment(session='worker-session', role='worker',
                            grants=frozenset({'edit'}), **TARGET)
        self.assertTrue(permits(worker, 'edit', session=worker.session, **TARGET))
        differences = {
            'repository': 'other/workflow-consumer',
            'issue': 34,
            'branch': 'feat/issue-34',
            'worktree': 'worktrees/issue-34',
            'revision': 'b' * 40,
        }
        for field, value in differences.items():
            with self.subTest(field=field):
                self.assertFalse(permits(worker, 'edit', session=worker.session,
                                         **dict(TARGET, **{field: value})))

    def test_explicit_grants_narrow_roles_and_cannot_override_their_limits(self):
        allowed = {
            'coordinator': {'dispatch', 'transfer', 'phase', 'integrate'},
            'lead': {'edit', 'test', 'evidence', 'delegate', 'escalate'},
            'worker': {'edit', 'test', 'evidence'},
            'reviewer': {'review'},
            'escalation-reviewer': {'challenge'},
            'standalone': {'edit', 'test', 'evidence', 'phase', 'escalate'},
        }
        actions = set().union(*allowed.values(), {'merge', 'self-approve', 'expand'})
        for role, allowed_actions in allowed.items():
            assignment = Assignment(session=f'{role}-session', role=role,
                                    grants=frozenset(actions), **TARGET)
            for action in actions:
                with self.subTest(role=role, action=action):
                    self.assertEqual(
                        permits(assignment, action, session=assignment.session, **TARGET),
                        action in allowed_actions,
                    )

        coordinator = Assignment(session='coordinator-session', role='coordinator',
                                 grants=frozenset({'dispatch'}), **TARGET)
        self.assertTrue(permits(coordinator, 'dispatch', session=coordinator.session, **TARGET))
        self.assertFalse(permits(coordinator, 'phase', session=coordinator.session, **TARGET))

    def test_issue_annotation_cannot_supply_a_missing_grant(self):
        lead = Assignment(session='lead-session', role='lead',
                          grants=frozenset({'edit'}), **TARGET)
        annotation = {'workflow-grants': ['escalate'], 'workflow-review-profile': 'deep'}
        self.assertFalse(permits(lead, annotation['workflow-grants'][0],
                                 session=lead.session, **TARGET))

    def test_delegation_cannot_repair_an_unidentified_parent(self):
        for session in (None, '', ' '):
            with self.subTest(session=session):
                lead = Assignment(session=session, role='lead',
                                  grants=frozenset({'delegate', 'edit'}), **TARGET)
                self.assertFalse(permits(lead, 'delegate', session=session, **TARGET))
                with self.assertRaises(Invalid):
                    delegate(lead, session='child', grants=frozenset({'edit'}))

    def test_delegation_preserves_target_and_intersects_all_grants(self):
        lead = Assignment(session='lead-session', role='lead',
                          grants=frozenset({'delegate', 'edit', 'test'}), **TARGET)
        child = delegate(lead, session='worker-session',
                         grants=frozenset({'delegate', 'edit', 'test', 'evidence'}))
        self.assertEqual(child.role, 'worker')
        self.assertTrue(permits(child, 'edit', session=child.session, **TARGET))
        self.assertTrue(permits(child, 'test', session=child.session, **TARGET))
        self.assertFalse(permits(child, 'evidence', session=child.session, **TARGET))
        self.assertFalse(permits(child, 'test', session=lead.session, **TARGET))
        self.assertFalse(permits(child, 'edit', session=child.session, **dict(TARGET, issue=34)))

        lead = Assignment(session='lead-session', role='lead',
                          grants=frozenset({'delegate', 'edit', 'evidence'}), **TARGET)
        editor = delegate(lead, session='edit-session', grants=frozenset({'edit'}))
        publisher = delegate(lead, session='evidence-session', grants=frozenset({'evidence'}))
        self.assertFalse(permits(editor, 'evidence', session=editor.session, **TARGET))
        self.assertTrue(permits(publisher, 'evidence', session=publisher.session, **TARGET))

        with self.assertRaises(Invalid):
            delegate(child, session='other-worker', grants=frozenset({'edit'}))
        with self.assertRaises(Invalid):
            delegate(lead, session=lead.session, grants=frozenset({'edit'}))
        restricted_lead = Assignment(session='restricted-lead', role='lead',
                                     grants=frozenset({'edit'}), **TARGET)
        with self.assertRaises(Invalid):
            delegate(restricted_lead, session='other-worker', grants=frozenset({'edit'}))


class ReviewRouteTests(unittest.TestCase):
    def test_ordinary_and_resolved_concerns_continue_without_escalation(self):
        self.assertEqual(review_route(consequential=False, unresolved=True, attempted=False,
                                      requested=None, effective=None), 'ordinary')
        self.assertEqual(review_route(consequential=True, unresolved=False, attempted=True,
                                      requested=None, effective=None), 'ordinary')

    def test_unavailable_unverified_and_substituted_profiles_are_rejected(self):
        requested = ('review-model', 'high')
        candidates = [
            (None, requested),
            (requested, None),
            (requested, ('review-model', 'medium')),
            (requested, ('different-model', 'high')),
            (('review-model', ' '), ('review-model', ' ')),
            (('', 'high'), ('', 'high')),
        ]
        for policy_profile, host_profile in candidates:
            with self.subTest(requested=policy_profile, effective=host_profile):
                self.assertEqual(review_route(consequential=True, unresolved=True,
                                              attempted=False, requested=policy_profile,
                                              effective=host_profile), 'unavailable')

    def test_high_impact_disagreement_gets_one_review_then_referral(self):
        profile = ('review-model', 'high')
        self.assertEqual(review_route(consequential=True, unresolved=True, attempted=False,
                                      requested=profile, effective=profile), 'request')
        self.assertEqual(review_route(consequential=True, unresolved=True, attempted=True,
                                      requested=profile, effective=None), 'refer')
        self.assertEqual(review_route(consequential=True, unresolved=True, attempted=True,
                                      requested=profile, effective=profile), 'refer')
