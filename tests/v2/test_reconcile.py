"""Manual native-adapter scenarios using in-memory GitHub records."""
import json
import unittest
from dataclasses import replace

from test_setup import ROOT
from reconcile import (Delivery, Issue, PhaseGrant, Readiness, Target, Unavailable,
                       preview, reconcile)
from records import Assignment


PRODUCER = 'https://github.com/other/common/issues/31'
SECOND = 'https://github.com/other/common/issues/32'
FIRST, HELD, THIRD, UNAUTHORIZED = (
    f'https://github.com/example/service/issues/{number}' for number in range(1, 5)
)
SHA = 'a' * 40
NEW_SHA = 'b' * 40
MERGE = 'c' * 40


def record(url, dependencies=(), *, state='open', reason=None, labels=('wf:backlog',)):
    marker = '<!-- workflow-requires: ' + json.dumps(dependencies) + ' -->\n'
    # Same readable prose form as the real coordination backlog.
    readable = ''.join(f'Direct prerequisites — {dependency} provides the required interface.\n'
                       for dependency in dependencies)
    return Issue(url, marker + readable, state, reason, frozenset((*labels, 'product')))


class NativeFixture:
    def __init__(self):
        self.issues = {PRODUCER: record(PRODUCER, state='closed', reason='completed',
                                       labels=('wf:done',)), SECOND: record(SECOND)}
        for consumer, dependencies in ((FIRST, (PRODUCER,)), (HELD, (PRODUCER, SECOND)),
                                       (THIRD, (PRODUCER,)), (UNAUTHORIZED, (PRODUCER,))):
            self.issues[consumer] = record(consumer, dependencies, labels=('wf:backlog', 'wf:blocked'))
        self.target = Target('other/common', 'main', SHA)
        self.delivery = Delivery(PRODUCER, 'https://github.com/other/common/pull/9', MERGE,
                                 self.target, 'main', True, True, True, True)
        self.readiness = {}
        self.no_grant = {UNAUTHORIZED}
        self.access_denied = set()
        self.edits = []
        self.faults = {}
        self.optional_review = None

    def read_issue(self, url):
        if url in self.access_denied:
            raise Unavailable
        return self.issues[url]

    def read_target(self, consumer, prerequisite):
        return self.target

    def read_delivery(self, consumer, prerequisite, target):
        return self.delivery

    def read_readiness(self, consumer):
        return self.readiness.get(consumer.url, Readiness(True, may_clear_blocked=True))

    def read_grant(self, consumer):
        if consumer in self.no_grant:
            return None
        issue = int(consumer.rsplit('/', 1)[1])
        assignment = Assignment('trusted', 'coordinator', 'example/service', issue, 'work',
                                'worktree', SHA, frozenset({'phase'}))
        return PhaseGrant(assignment, 'trusted', 'work', 'worktree', SHA)

    def edit_labels(self, url, *, add, remove):
        self.edits.append((url, add, remove))
        fault = self.faults.get(url)
        if fault == 'before':
            raise TimeoutError
        old = self.issues[url]
        labels = old.labels | add | {'native-edit'}
        if fault != 'partial' or not remove:
            labels -= remove
        self.issues[url] = replace(old, labels=labels)
        if fault:
            raise TimeoutError

    def readers(self):
        return {key: getattr(self, key) for key in
                ('read_issue', 'read_target', 'read_delivery', 'read_readiness')}

    def preview(self, *urls):
        return preview(urls, **self.readers())

    def apply(self, *urls, approved=None):
        return reconcile(urls, **self.readers(), read_grant=self.read_grant,
                         edit_labels=self.edit_labels,
                         approved=self.preview(*urls) if approved is None else approved)


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.native = NativeFixture()

    def test_missed_notification_fan_out_and_fan_in(self):
        native = self.native
        targets = (FIRST, HELD, THIRD, UNAUTHORIZED)
        proposals = native.preview(*targets)
        self.assertFalse(native.edits)
        self.assertIn(PRODUCER, proposals[0].reasons[0])
        self.assertIn(SECOND, proposals[1].reasons[1])
        outcomes = native.apply(*targets, approved=proposals)
        self.assertEqual([result.outcome for result in outcomes[:3]], ['applied', 'no edit', 'applied'])
        self.assertIn('coordinator phase grant missing', outcomes[3].outcome)
        for url in (FIRST, THIRD):
            self.assertEqual(native.issues[url].labels, {'wf:ready', 'product', 'native-edit'})
        for url in (HELD, UNAUTHORIZED):
            self.assertEqual(native.issues[url].labels, {'wf:backlog', 'wf:blocked', 'product'})
        applied = list(native.edits)
        native.apply(*targets)
        self.assertEqual(native.edits, applied)
        self.assertEqual({url for url, _, _ in applied}, {FIRST, THIRD})

    def test_optional_review_and_revert(self):
        native = self.native
        original = native.delivery
        native.delivery = None
        for optional in ('eligible', 'pending', 'unavailable', 'favorable'):
            native.optional_review = optional
            self.assertFalse(native.preview(FIRST)[0].add)
            self.assertEqual(native.apply(FIRST)[0].outcome, 'no edit')
        native.delivery = original
        native.apply(FIRST)
        native.issues[THIRD] = replace(native.issues[THIRD], labels=frozenset({'wf:in-progress'}))
        native.target = replace(native.target, revision=NEW_SHA)
        native.optional_review = 'replayed favorable'
        stale, active = native.preview(FIRST, THIRD)
        self.assertIn('does not cover live intended target', stale.reasons[0])
        self.assertFalse(stale.add)
        self.assertTrue(active.active_review)
        native.delivery = replace(original, target=native.target, retained_content_verified=False)
        self.assertEqual(native.apply(FIRST, THIRD)[0].outcome, 'applied')
        self.assertIn('wf:blocked', native.issues[FIRST].labels)
        self.assertIn('wf:in-progress', native.issues[THIRD].labels)
        self.assertIn('possible revert', native.preview(FIRST)[0].reasons[0])

    def test_access_metadata_and_cycles_isolate_consumers(self):
        native = self.native
        native.access_denied.add(SECOND)
        first, held = native.apply(FIRST, HELD)
        self.assertEqual(first.outcome, 'applied')
        self.assertIn('cannot read live prerequisite', ' '.join(held.proposal.reasons))
        native.access_denied.remove(SECOND)
        native.issues[SECOND] = record(SECOND, (HELD,))
        proposal = native.preview(HELD)[0]
        self.assertIn('Dependency cycle', ' '.join(proposal.reasons))
        self.assertFalse(proposal.add)
        native.issues[HELD] = replace(native.issues[HELD], body='Direct prerequisites: missing')
        self.assertIn('workflow-requires marker', native.preview(HELD)[0].reasons[0])
        native.issues[HELD] = record(HELD, (HELD,))
        self.assertIn('Dependency cycle', ' '.join(native.preview(HELD)[0].reasons))

    def test_readable_links_require_exact_urls_and_reasons(self):
        native = self.native
        native.issues[FIRST] = replace(native.issues[FIRST],
            body='<!-- workflow-requires: ' + json.dumps([PRODUCER]) +
            f' -->\n## Dependencies\n- [Cross-repository API]({PRODUCER}) — stable result type.\n')
        self.assertEqual(native.preview(FIRST)[0].add, {'wf:ready'})
        invalid = (
            ([], 'Direct prerequisites — #2 provides support.'),
            ([PRODUCER], f'Direct prerequisites — {PRODUCER}/extra provides support.'),
            ([PRODUCER], f'Direct prerequisites — {PRODUCER}?q=1 provides support.'),
            ([PRODUCER], f'Direct prerequisites — [{PRODUCER}]({SECOND}) provides support.'),
            ([PRODUCER], f'Direct prerequisites — {PRODUCER}'),
            ([PRODUCER], f'## Dependencies\nNone.\n- {PRODUCER} provides support.'),
            ([PRODUCER], f'<!-- Direct prerequisites — {PRODUCER} provides support. -->'),
            ([PRODUCER, PRODUCER.upper()], f'Direct prerequisites — {PRODUCER} provides support.'),
        )
        for marker, readable in invalid:
            with self.subTest(readable=readable):
                body = '<!-- workflow-requires: ' + json.dumps(marker) + ' -->\n' + readable
                native.issues[FIRST] = replace(native.issues[FIRST], body=body)
                self.assertFalse(native.preview(FIRST)[0].add)

    def test_ambiguous_dependencies_hold_active_and_unstarted_consumers(self):
        native = self.native
        invalid = (
            '<!-- workflow-requires: [] -->\n## Dependencies\n'
            f'#31 requires approval\n- {SECOND} other requirement',
            '<!-- workflow-requires: [] -->\n## Dependencies ##\n'
            f'<{SECOND}> supplies the API',
            f'<!-- workflow-requires: ["{PRODUCER}"] -->\n## Dependencies\n'
            f'[{SECOND}]({PRODUCER}) needs API',
            f'<!-- workflow-requires: ["{PRODUCER}"] -->\n## Dependencies\n'
            f'<{PRODUCER}> requires support from #32',
            '```markdown\n<!-- workflow-requires: [] -->\n```',
            '~~~markdown\n<!-- workflow-requires: [] -->\n',
        )
        for body in invalid:
            with self.subTest(body=body):
                native.issues[FIRST] = replace(record(FIRST), body=body)
                native.issues[THIRD] = replace(record(THIRD, labels=('wf:review',)), body=body)
                first, active = native.apply(FIRST, THIRD)
                self.assertEqual(first.outcome, 'no edit')
                self.assertTrue(first.proposal.reasons)
                self.assertTrue(active.proposal.active_review)
        self.assertFalse(native.edits)

    def test_crlf_and_markdown_heading_with_closing_hashes(self):
        native = self.native
        body = (f'<!-- workflow-requires: ["{PRODUCER}"] -->\r\n## Dependencies ##\r\n'
                f'- [Issue #31]({PRODUCER}) — stable API.\r\n')
        native.issues[FIRST] = replace(record(FIRST), body=body)
        proposal = native.preview(FIRST)[0]
        self.assertEqual(proposal.add, {'wf:ready'})
        self.assertIn(MERGE, proposal.reasons[0])
        native.delivery = replace(native.delivery, merge_revision='d' * 40)
        self.assertIn('proposal changed', native.apply(FIRST, approved=(proposal,))[0].outcome)
        self.assertFalse(native.edits)

    def test_pathological_marker_does_not_abort_other_consumers(self):
        native = self.native
        for value in ('[' + '9' * 4600 + ']', '[' * 20000 + ']' * 20000,
                      json.dumps([f'{PRODUCER}{"9" * 4600}']),
                      json.dumps(['https://github.com/other/../issues/31'])):
            with self.subTest(length=len(value)):
                native.issues[FIRST] = replace(record(FIRST),
                    body=f'<!-- workflow-requires: {value} -->')
                native.issues[THIRD] = record(THIRD, (PRODUCER,))
                held, healthy = native.apply(FIRST, THIRD)
                self.assertEqual(held.outcome, 'no edit')
                self.assertTrue(held.proposal.reasons)
                self.assertEqual(healthy.outcome, 'applied')
        self.assertTrue(all(url == THIRD for url, _, _ in native.edits))

    def test_invalid_repository_and_zero_revisions_hold(self):
        native = self.native
        target = native.target
        for value in (replace(target, repository='other/.'), replace(target, repository='other/..'),
                      replace(target, revision='0' * 40)):
            native.target = value
            proposal = native.preview(FIRST)[0]
            self.assertIn('invalid intended target', proposal.reasons[0])
            self.assertFalse(proposal.add)
        native.target = target
        native.delivery = replace(native.delivery, merge_revision='0' * 40)
        proposal = native.preview(FIRST)[0]
        self.assertIn('missing an exact merge revision', proposal.reasons[0])
        self.assertFalse(proposal.add)

    def test_native_state_and_pr_target_are_independent_checks(self):
        native = self.native
        issue = native.issues[PRODUCER]
        for state, reason, expected in (('closed', 'not_planned', 'not completed'),
                                        ('open', 'reopened', 'reopened')):
            native.issues[PRODUCER] = replace(issue, state=state, state_reason=reason)
            self.assertIn(expected, native.preview(FIRST)[0].reasons[0])
        native.issues[PRODUCER] = issue
        delivery = native.delivery
        for change, expected in (({'merged': False}, 'has not merged'),
                                 ({'issue': SECOND}, 'mismatched linked Issue'),
                                 ({'base_branch': 'develop'}, 'does not cover live intended target'),
                                 ({'merge_reachable': False}, 'merge is absent'),
                                 ({'acceptance_verified': False}, 'acceptance is unverified')):
            native.delivery = replace(delivery, **change)
            proposal = native.preview(FIRST)[0]
            self.assertIn(expected, proposal.reasons[0])
            self.assertFalse(proposal.add)

    def test_holds_active_deferred_and_roles_are_preserved(self):
        native = self.native
        for policy in (Readiness(False), Readiness(True), Readiness(True, ('Waiting on user decision',))):
            native.readiness[FIRST] = policy
            self.assertFalse(native.preview(FIRST)[0].add)
        native.readiness.clear()
        first = native.issues[FIRST]
        native.issues[FIRST] = replace(first, labels=first.labels | {'wf:deferred'})
        self.assertIn('Consumer is deferred', native.preview(FIRST)[0].reasons)
        native.issues[FIRST] = first
        grant = native.read_grant(FIRST)
        for assignment in (replace(grant.assignment, role='standalone'),
                           replace(grant.assignment, role='lead'),
                           replace(grant.assignment, grants=frozenset()),
                           replace(grant.assignment, issue=42),
                           replace(grant.assignment, revision=NEW_SHA)):
            native.read_grant = lambda url: replace(grant, assignment=assignment)
            self.assertIn('coordinator phase grant missing', native.apply(FIRST)[0].outcome)
        self.assertFalse(native.edits)

    def test_apply_rereads_body_and_live_target_before_write(self):
        native = self.native
        proposed = native.preview(FIRST)
        native.issues[FIRST] = replace(native.issues[FIRST], body=native.issues[FIRST].body + '\nRevised acceptance.')
        self.assertIn('proposal changed', native.apply(FIRST, approved=proposed)[0].outcome)
        proposed = native.preview(FIRST)
        native.target = replace(native.target, revision=NEW_SHA)
        native.delivery = replace(native.delivery, target=native.target)
        self.assertIn('proposal changed', native.apply(FIRST, approved=proposed)[0].outcome)
        self.assertFalse(native.edits)

    def test_readback_timeout_and_partial_failure_recover_independently(self):
        native = self.native
        native.no_grant.clear()
        native.faults = {FIRST: 'after', THIRD: 'before', UNAUTHORIZED: 'partial'}
        first, third, partial = native.apply(FIRST, THIRD, UNAUTHORIZED)
        self.assertEqual(first.outcome, 'confirmed by readback')
        self.assertIn('readback differs', third.outcome)
        self.assertIn('readback differs', partial.outcome)
        native.faults.clear()
        first, third, partial = native.apply(FIRST, THIRD, UNAUTHORIZED)
        self.assertEqual((first.outcome, third.outcome, partial.outcome), ('no edit', 'applied', 'no edit'))
        self.assertIn('exactly one phase', ' '.join(partial.proposal.reasons))
        self.assertEqual([edit[0] for edit in native.edits],
                         [FIRST] * 3 + [THIRD] + [UNAUTHORIZED] * 2 + [THIRD] * 3)

    def test_apply_rechecks_evidence_and_authority_between_native_edits(self):
        native = self.native
        edit = native.edit_labels

        def revoke(url, *, add, remove):
            edit(url, add=add, remove=remove)
            native.no_grant.add(url)

        native.edit_labels = revoke
        self.assertIn('grant missing', native.apply(FIRST)[0].outcome)
        self.assertEqual(len(native.edits), 1)

        def change_evidence(url, *, add, remove):
            edit(url, add=add, remove=remove)
            native.delivery = replace(native.delivery, retained_content_verified=False)

        native.edit_labels = change_evidence
        self.assertIn('evidence changed', native.apply(THIRD)[0].outcome)
        self.assertEqual(len(native.edits), 2)
