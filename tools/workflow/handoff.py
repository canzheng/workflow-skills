"""Validate and replay bounded coordination messages inside a trusted host."""

import json
import re
from dataclasses import dataclass
from threading import Lock
from urllib.parse import urlsplit

from core import Conflict, Invalid


@dataclass(frozen=True)
class Route:
    """Current host-authenticated endpoints and explicitly allowed message types."""

    sender: str
    recipient: str
    repository: str
    issue: int
    revision: str
    types: frozenset[str]
    sender_role: str
    recipient_role: str


_ACTIONS = {
    'QUESTION': 'answer_question',
    'CONTRACT_DRAFT': 'comment_on_contract',
    'BLOCKED': 'consider_blocker',
    'PR_READY': 'inspect_pr',
    'LANDED': 'verify_delivery',
    'ACK': 'record_receipt',
    'ESCALATION_REQUEST': 'challenge_assumption',
    'ESCALATION_RESULT': 'consider_findings',
}
_EVIDENCE = {
    'QUESTION': {'question', 'context'},
    'CONTRACT_DRAFT': {'artifact_url', 'summary'},
    'BLOCKED': {'blocker', 'impact'},
    'PR_READY': {'artifact_url', 'verification'},
    'LANDED': {'artifact_url', 'verification'},
    'ACK': set(),
    'ESCALATION_REQUEST': {'risk', 'question', 'links', 'profile', 'limits'},
    'ESCALATION_RESULT': {'reviewer', 'status', 'effective_profile', 'counterexample',
                          'test', 'observed', 'proposed', 'uncertainty'},
}
_CORRELATED = {'ACK', 'ESCALATION_RESULT'}
_BASIC = {'version', 'event_id', 'sender', 'recipient', 'repository', 'issue',
          'type', 'requested_action', 'revision', 'evidence'}
_FIELDS = {key: _BASIC | ({'correlation_id'} if key in _CORRELATED else set())
           for key in _ACTIONS}
_ROLES = {'coordinator', 'lead', 'worker', 'reviewer', 'escalation-reviewer', 'standalone'}
_TOKEN = r'[A-Za-z0-9][A-Za-z0-9._:@-]{0,127}'
_REPO = r'[A-Za-z0-9][A-Za-z0-9.-]{0,99}/[A-Za-z0-9_.-]{1,100}'
_SHA = r'[0-9a-f]{40}'


def _matches(value, pattern):
    return type(value) is str and len(value) <= 201 and re.fullmatch(pattern, value) is not None


def _text(value, size=2048):
    return (type(value) is str and 0 < len(value) <= size and bool(value.strip())
            and all(ch in '\n\t' or ch.isprintable() for ch in value))


def _fields(value, names):
    return type(value) is dict and len(value) == len(names) and value.keys() == names


def _url(value):
    if (not _text(value) or '\\' in value or any(ch.isspace() for ch in value)
            or not value.isascii() or not value.startswith('https://')):
        return False
    try:
        url = urlsplit(value)
        return (_matches(url.hostname, r'[A-Za-z0-9][A-Za-z0-9.-]{0,200}')
                and url.username is None and url.password is None
                and url.port in (None, 443) and bool(url.path.strip('/')))
    except ValueError:
        return False


def _verification(value):
    return type(value) is list and 0 < len(value) <= 12 and all(
        _fields(check, {'check', 'result'}) and _text(check['check'])
        and type(check['result']) is str
        and check['result'] in ('passed', 'failed', 'skipped', 'pending')
        for check in value)


def _profile(value):
    return (_fields(value, {'model', 'effort'})
            and all(_text(part, 128) for part in value.values()))


def _validate(message):
    if type(message) is not dict or type(message.get('type')) is not str:
        raise Invalid('Malformed handoff envelope')
    kind = message['type']
    if (kind not in _FIELDS or not _fields(message, _FIELDS[kind])
            or type(message['version']) is not int or message['version'] != 1
            or not all(_matches(message[key], _TOKEN) for key in ('event_id', 'sender', 'recipient'))
            or message['sender'] == message['recipient'] or not _matches(message['repository'], _REPO)
            or message['repository'].split('/')[1] in ('.', '..')
            or type(message['issue']) is not int or not 0 < message['issue'] <= 2**53 - 1
            or not _matches(message['revision'], _SHA) or message['revision'] == '0' * 40
            or type(message['requested_action']) is not str
            or message['requested_action'] != _ACTIONS[kind]
            or (kind in _CORRELATED and not _matches(message['correlation_id'], _TOKEN))):
        raise Invalid('Malformed handoff envelope')

    evidence = message['evidence']
    if not _fields(evidence, _EVIDENCE[kind]):
        raise Invalid('Invalid handoff evidence fields')
    for key, value in evidence.items():
        if key == 'artifact_url':
            valid = _url(value)
        elif key == 'verification':
            valid = _verification(value)
        elif key == 'links':
            valid = type(value) is list and 0 < len(value) <= 8 and all(map(_url, value))
        elif key == 'effective_profile':
            valid = value is None or _profile(value)
        else:
            valid = _text(value)
        if not valid:
            raise Invalid('Invalid handoff evidence value')

    if kind == 'ESCALATION_RESULT':
        status = evidence['status']
        if (evidence['reviewer'] != message['sender']
                or status not in ('available', 'unavailable', 'inconclusive', 'stale')
                or (status == 'available' and evidence['effective_profile'] is None)
                or (status == 'unavailable' and evidence['effective_profile'] is not None)):
            raise Invalid('Invalid challenge result')


def _authorize(message, route):
    if (type(route) is not Route or type(route.types) is not frozenset
            or not all(type(kind) is str and kind in _ACTIONS for kind in route.types)
            or message['type'] not in route.types or type(route.issue) is not int
            or not all(type(value) is str for value in
                       (route.sender, route.recipient, route.repository,
                        route.sender_role, route.recipient_role))
            or not _matches(route.revision, _SHA) or route.revision == '0' * 40
            or (route.sender, route.recipient, route.repository, route.issue) !=
            (message['sender'], message['recipient'], message['repository'], message['issue'])
            or route.sender_role not in _ROLES or route.recipient_role not in _ROLES):
        raise Invalid('Handoff route is not authorized')
    roles = (route.sender_role, route.recipient_role)
    kind = message['type']
    if kind == 'ESCALATION_REQUEST':
        allowed = roles in (('lead', 'escalation-reviewer'), ('standalone', 'escalation-reviewer'))
    elif kind == 'ESCALATION_RESULT':
        allowed = roles in (('escalation-reviewer', 'lead'), ('escalation-reviewer', 'standalone'))
    else:
        allowed = 'escalation-reviewer' not in roles or kind == 'ACK'
    if not allowed:
        raise Invalid('Handoff type is outside the endpoint roles')


@dataclass
class _Event:
    message: dict
    sender_role: str
    recipient_role: str
    disposition: str = 'busy'
    attempts: int = 0
    approved_profile: tuple[str, str] | None = None


class Replay:
    """In-memory host admission window. Keep it alive through all retries and ACKs."""

    def __init__(self, max_events=128, max_attempts=3):
        if (type(max_events) is not int or not 1 <= max_events <= 1024
                or type(max_attempts) is not int or not 1 <= max_attempts <= 8):
            raise Invalid('Invalid handoff replay limits')
        self._max_events = max_events
        self._max_attempts = max_attempts
        self._events = {}
        self._lock = Lock()

    def receive(self, message, route, *, busy=False, artifact_access=None,
                review_available=None, review_profile=None, effective_profile=None):
        """Return a receipt or evidence disposition. Authorization remains with the host."""
        _validate(message)
        if type(busy) is not bool or any(value is not None and type(value) is not bool
                                         for value in (artifact_access, review_available)):
            raise Invalid('Invalid host handoff observations')

        # Copy only validated JSON values so callers cannot mutate replay history.
        message = json.loads(json.dumps(message))
        _validate(message)
        _authorize(message, route)
        if effective_profile is not None and (
                type(effective_profile) is not tuple or len(effective_profile) != 2
                or not all(_text(part, 128) for part in effective_profile)):
            raise Invalid('Invalid host review profile')
        if review_profile is not None and not _text(review_profile, 128):
            raise Invalid('Invalid host policy profile')
        with self._lock:
            event = self._events.get(message['event_id'])
            if event is not None:
                if ((event.message, event.sender_role, event.recipient_role) !=
                        (message, route.sender_role, route.recipient_role)):
                    raise Conflict('Handoff event ID was reused with different content or roles')
                if event.disposition != 'busy':
                    return 'retry_exhausted' if event.disposition == 'retry_exhausted' else 'duplicate'

            kind = message['type']
            if kind in _CORRELATED:
                original = self._correlate(message, route)
            elif message['revision'] != route.revision:
                raise Invalid('Handoff does not target the current revision')

            if event is None:
                if len(self._events) >= self._max_events:
                    raise Conflict('Handoff replay window is full')
                self._reserve(message)
                event = _Event(message, route.sender_role, route.recipient_role)

            if kind == 'ESCALATION_RESULT':
                disposition = self._review_result(message, original, route, effective_profile)
            else:
                challenge_verified = (review_available is True and effective_profile is not None
                                      and review_profile == message['evidence'].get('profile'))
                disposition = self._disposition(message, artifact_access, challenge_verified)
            if kind == 'ESCALATION_REQUEST' and disposition == 'received':
                if event.approved_profile is not None and event.approved_profile != effective_profile:
                    raise Conflict('Challenge retry changed the approved review profile')
                event.approved_profile = effective_profile
            if busy and disposition not in ('artifact_unavailable', 'capability_unavailable'):
                event.attempts += 1
                disposition = 'busy' if event.attempts < self._max_attempts else 'retry_exhausted'
            event.disposition = disposition
            self._events[message['event_id']] = event
            return disposition

    def _correlate(self, message, route):
        original = self._events.get(message['correlation_id'])
        if original is None or original.disposition in ('busy', 'retry_exhausted'):
            raise Invalid('Handoff correlation needs a received original event')
        source = original.message
        if (source['type'] == 'ACK'
                or (message['type'] == 'ESCALATION_RESULT' and source['type'] != 'ESCALATION_REQUEST')
                or (route.sender_role, route.recipient_role) !=
                (original.recipient_role, original.sender_role)
                or (message['sender'], message['recipient']) != (source['recipient'], source['sender'])
                or any(message[key] != source[key] for key in ('repository', 'issue', 'revision'))):
            raise Invalid('Handoff correlation does not match the original exchange')
        return original

    def _reserve(self, message):
        for previous in self._events.values():
            source = previous.message
            if source['type'] != message['type']:
                continue
            if (message['type'] in _CORRELATED and
                    message['correlation_id'] == source['correlation_id']):
                raise Conflict('Handoff already has a response of this type')
            if (message['type'] == 'ESCALATION_REQUEST'
                    and all(message[key] == source[key] for key in
                            ('repository', 'issue', 'revision'))):
                raise Conflict('Issue revision already has a challenge request')

    @staticmethod
    def _review_result(message, original, route, effective_profile):
        evidence = message['evidence']
        status = evidence['status']
        claimed = evidence['effective_profile']
        if claimed is None and effective_profile is not None:
            raise Invalid('Challenge result omitted the verified review profile')
        if claimed is not None:
            pair = (claimed['model'], claimed['effort'])
            if effective_profile != pair or original.approved_profile != pair:
                raise Invalid('Challenge result profile does not match the approved pair')
        if original.disposition != 'received' and status != 'unavailable':
            raise Invalid('Challenge result requires an admitted challenge')
        return 'stale' if message['revision'] != route.revision else status

    @staticmethod
    def _disposition(message, artifact_access, review_available):
        kind = message['type']
        evidence = message['evidence']
        if kind == 'ACK':
            return 'acknowledged'
        if kind == 'ESCALATION_REQUEST' and review_available is not True:
            return 'capability_unavailable'
        if evidence.keys() & {'artifact_url', 'links'} and artifact_access is not True:
            return 'artifact_unavailable'
        return 'received'
