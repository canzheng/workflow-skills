import re
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/workflow'))

from core import Conflict, Invalid
from handoff import Replay, Route


FIRST, NEXT = '1' * 40, '2' * 40
URL = 'https://github.com/example/service/pull/21'
ROUTE = Route('lead-a', 'lead-b', 'example/service', 12, FIRST,
              frozenset({'QUESTION', 'BLOCKED', 'CONTRACT_DRAFT', 'PR_READY', 'LANDED'}),
              'lead', 'lead')
ACK_ROUTE = Route('lead-b', 'lead-a', 'example/service', 12, NEXT, frozenset({'ACK'}),
                  'lead', 'lead')
REVIEW_ROUTE = replace(ROUTE, recipient='reviewer-c', recipient_role='escalation-reviewer',
                       types=frozenset({'ESCALATION_REQUEST'}))
RESULT_ROUTE = Route('reviewer-c', 'lead-a', 'example/service', 12, NEXT,
                     frozenset({'ESCALATION_RESULT'}), 'escalation-reviewer', 'lead')
MODEL = ('exact-model', 'high')
CAPABILITY = dict(artifact_access=True, review_available=True, review_profile='challenge',
                  effective_profile=MODEL)


def message(route, kind, action, default_evidence, **fields):
    return dict(dict(version=1, event_id=kind.lower(), type=kind, requested_action=action,
                     sender=route.sender, recipient=route.recipient, revision=route.revision,
                     repository=route.repository, issue=route.issue, evidence=default_evidence), **fields)


def question(**fields):
    return message(ROUTE, 'QUESTION', 'answer_question',
                   dict(question='Why is input empty?', context='Second call'), **fields)


def challenge(**fields):
    return message(REVIEW_ROUTE, 'ESCALATION_REQUEST', 'challenge_assumption',
                   dict(risk='stale default', question='Can empty input reuse state?', links=[URL],
                        profile='challenge', limits='Read-only'), **fields)


def review(**fields):
    return message(RESULT_ROUTE, 'ESCALATION_RESULT', 'consider_findings',
                   dict(reviewer='reviewer-c', status='available',
                        effective_profile=dict(model=MODEL[0], effort=MODEL[1]),
                        counterexample='second call', test='try empty input',
                        observed='second call passed', proposed='reject missing inputs',
                        uncertainty='other clients untested'),
                   **dict(dict(correlation_id='escalation_request', revision=FIRST), **fields))


class AgentHandoffTests(unittest.TestCase):
    def test_guide_example_uses_real_helper(self):
        guide = Path(__file__).resolve().parents[2] / 'docs/workflow/agent-handoff.md'
        example = re.search(r'```python\n(.*?)\n```', guide.read_text(), re.S).group(1)
        source_example = example.replace('.agents/tools/workflow', 'tools/workflow')
        subprocess.run([sys.executable, '-I', '-B', '-'], cwd=guide.parents[2],
                       input=source_example, text=True, check=True)

    def test_busy_retries_admit_work_once_and_keep_conflict_history(self):
        replay = Replay(max_attempts=2, max_events=2)
        first = question()
        self.assertEqual(replay.receive(first, ROUTE, busy=True), 'busy')
        self.assertEqual(replay.receive(first, ROUTE), 'received')
        self.assertEqual(replay.receive(first, ROUTE), 'duplicate')
        first['evidence']['context'] = 'new content'
        with self.assertRaises(Conflict):
            replay.receive(first, ROUTE)
        blocked = message(ROUTE, 'BLOCKED', 'consider_blocker',
                          dict(blocker='no access', impact='pending'))
        self.assertEqual(replay.receive(blocked, ROUTE, busy=True), 'busy')
        self.assertEqual(replay.receive(blocked, ROUTE, busy=True), 'retry_exhausted')
        self.assertEqual(replay.receive(blocked, ROUTE), 'retry_exhausted')
        with self.assertRaises(Conflict):
            replay.receive(question(event_id='extra'), ROUTE)

    def test_delayed_ack_cannot_ack_an_ack_or_another_exchange(self):
        replay = Replay()
        self.assertEqual(replay.receive(question(), ROUTE), 'received')
        ack = message(ACK_ROUTE, 'ACK', 'record_receipt', {}, revision=FIRST,
                      correlation_id='question')
        with self.assertRaises(Invalid):
            replay.receive(dict(ack, revision=NEXT), ACK_ROUTE)
        self.assertEqual(replay.receive(ack, ACK_ROUTE), 'acknowledged')
        self.assertEqual(replay.receive(ack, ACK_ROUTE), 'duplicate')
        with self.assertRaises(Conflict):
            replay.receive(dict(ack, event_id='second-ack'), ACK_ROUTE)
        reverse = replace(ROUTE, types=frozenset({'ACK'}))
        with self.assertRaises(Invalid):
            replay.receive(message(reverse, 'ACK', 'record_receipt', {},
                                   event_id='ack-to-ack', correlation_id='ack'), reverse)

    def test_pr_ready_requires_a_link_a_commit_and_results(self):
        ready = message(ROUTE, 'PR_READY', 'inspect_pr',
                        dict(artifact_url=URL, verification=[
                            dict(check='unit', result='passed'), dict(check='smoke', result='pending')]))
        for evidence in ({}, dict(ready['evidence'], verification=[]),
                         dict(ready['evidence'], artifact_url='https://good.invalid@wrong.invalid/x')):
            with self.subTest(evidence=evidence), self.assertRaises(Invalid):
                Replay().receive(dict(ready, evidence=evidence), ROUTE)
        with self.assertRaises(Invalid):
            Replay().receive(dict(ready, revision=FIRST[:-1]), ROUTE)
        self.assertEqual(Replay().receive(ready, ROUTE, artifact_access=True), 'received')

    def test_reject_forged_privilege_and_revalidate_route_on_replay(self):
        replay = Replay()
        for bad in [question(sender='coordinator'), question(issue=True),
                    question(issue=13), question(requested_action='merge'),
                    question(grants=['merge']), question(evidence={'question': 'hello', 'grants': []})]:
            with self.subTest(bad=bad), self.assertRaises(Invalid):
                replay.receive(bad, ROUTE)
        self.assertEqual(replay.receive(question(), ROUTE), 'received')
        with self.assertRaises(Invalid):
            replay.receive(question(), replace(ROUTE, types=frozenset()))
        with self.assertRaises(Invalid):
            replay.receive(challenge(), replace(REVIEW_ROUTE, sender_role='escalation-reviewer'),
                           **CAPABILITY)

    def test_review_is_bounded_and_pair_matches_requested_policy(self):
        replay = Replay()
        wrong_policy = dict(CAPABILITY, review_profile='other')
        self.assertEqual(replay.receive(challenge(), REVIEW_ROUTE, **wrong_policy),
                         'capability_unavailable')
        with self.assertRaises(Conflict):
            replay.receive(challenge(event_id='substitute'), REVIEW_ROUTE, **CAPABILITY)
        with self.assertRaises(Invalid):
            replay.receive(review(), RESULT_ROUTE, effective_profile=MODEL)

        replay = Replay()
        self.assertEqual(replay.receive(challenge(), REVIEW_ROUTE, busy=True, **CAPABILITY), 'busy')
        wrong_pair = dict(CAPABILITY, effective_profile=('another-model', 'high'))
        with self.assertRaises(Conflict):
            replay.receive(challenge(), REVIEW_ROUTE, **wrong_pair)
        self.assertEqual(replay.receive(challenge(), REVIEW_ROUTE, **CAPABILITY), 'received')
        result = review()
        substituted = dict(result, evidence=dict(result['evidence'],
                                                  effective_profile=dict(model='another-model', effort='high')))
        with self.assertRaises(Invalid):
            replay.receive(substituted, RESULT_ROUTE, effective_profile=('another-model', 'high'))
        self.assertEqual(replay.receive(result, RESULT_ROUTE, effective_profile=MODEL), 'stale')
        self.assertEqual(replay.receive(result, RESULT_ROUTE), 'duplicate')
        with self.assertRaises(Conflict):
            replay.receive(dict(result, event_id='second-result'), RESULT_ROUTE, effective_profile=MODEL)

    def test_lead_change_does_not_allow_a_second_challenge_at_the_same_revision(self):
        replay = Replay()
        self.assertEqual(replay.receive(challenge(), REVIEW_ROUTE, **CAPABILITY), 'received')
        replacement = challenge(event_id='replacement-lead', sender='lead-b')
        replacement_route = replace(REVIEW_ROUTE, sender='lead-b')
        with self.assertRaises(Conflict):
            replay.receive(replacement, replacement_route, **CAPABILITY)
        self.assertEqual(
            replay.receive(dict(replacement, revision=NEXT),
                           replace(replacement_route, revision=NEXT), **CAPABILITY),
            'received')

    def test_inconclusive_result_cannot_omit_a_verified_profile(self):
        replay = Replay()
        self.assertEqual(replay.receive(challenge(), REVIEW_ROUTE, **CAPABILITY), 'received')
        result = review()
        original_revision = replace(RESULT_ROUTE, revision=FIRST)
        omitted = dict(result, evidence=dict(result['evidence'], status='inconclusive',
                                             effective_profile=None))
        for profile in (MODEL, ('alternate', 'low')):
            with self.subTest(profile=profile), self.assertRaises(Invalid):
                replay.receive(omitted, original_revision, effective_profile=profile)
        corrected = dict(result, evidence=dict(result['evidence'], status='inconclusive'))
        self.assertEqual(replay.receive(corrected, original_revision, effective_profile=MODEL),
                         'inconclusive')

    def test_inconclusive_and_unavailable_are_explicit_advisory_results(self):
        result = review()
        original_revision = replace(RESULT_ROUTE, revision=FIRST)
        for available, status in [(True, 'inconclusive'), (False, 'unavailable')]:
            with self.subTest(status=status):
                replay = Replay()
                admission = CAPABILITY if available else {}
                replay.receive(challenge(), REVIEW_ROUTE, **admission)
                payload = dict(result, evidence=dict(result['evidence'], status=status,
                                                       effective_profile=None))
                self.assertEqual(replay.receive(payload, original_revision), status)

    def test_stale_busy_event_cannot_be_admitted_after_revision_change(self):
        replay = Replay()
        payload = question()
        self.assertEqual(replay.receive(payload, ROUTE, busy=True), 'busy')
        with self.assertRaises(Invalid):
            replay.receive(payload, replace(ROUTE, revision=NEXT))
