"""Pure snapshot helpers for native records and coordinated assignments."""
import argparse
import json
import pathlib
import re
from dataclasses import dataclass, replace

from core import Conflict, Invalid, MODIFIERS, PHASES, TERMINAL_LABELS


@dataclass(frozen=True)
class Assignment:
    """One trusted launch snapshot. The host verifies identity and currency."""
    session: str
    role: str
    repository: str
    issue: int
    branch: str
    worktree: str
    revision: str
    grants: frozenset[str]


_WORK = frozenset({'edit', 'test', 'evidence'})
_ACTIONS = {
    'coordinator': {'dispatch', 'transfer', 'phase', 'integrate'},
    'lead': _WORK | {'delegate', 'escalate'},
    'worker': _WORK,
    'reviewer': {'review'},
    'escalation-reviewer': {'challenge'},
    'standalone': _WORK | {'phase', 'escalate'},
}


def permits(assignment, action, *, session, repository, issue, branch, worktree, revision):
    """Check one operation against a current assignment, never a message grant."""
    return (isinstance(assignment, Assignment)
            and isinstance(assignment.role, str) and isinstance(action, str)
            and isinstance(assignment.grants, frozenset)
            and action in _ACTIONS.get(assignment.role, ()) and action in assignment.grants
            and all(isinstance(s, str) and s.strip() for s in
                    (session, repository, branch, worktree, revision))
            and type(issue) is int and type(assignment.issue) is int and issue > 0
            and re.fullmatch(r'[\w.-]+/[\w.-]+', repository) is not None
            and re.fullmatch(r'[0-9a-f]{40}', revision) is not None
            and (session, repository, issue, branch, worktree, revision) ==
            (assignment.session, assignment.repository, assignment.issue,
             assignment.branch, assignment.worktree, assignment.revision))


def delegate(lead, *, session, grants):
    """Narrow a verified lead assignment for a distinct host-bound worker."""
    if (not isinstance(lead, Assignment)
            or not permits(lead, 'delegate', session=lead.session, repository=lead.repository,
                           issue=lead.issue, branch=lead.branch, worktree=lead.worktree,
                           revision=lead.revision)
            or not isinstance(session, str) or not session.strip() or session == lead.session
            or not isinstance(grants, frozenset)):
        raise Invalid('Delegation requires a current lead, distinct worker and explicit grants')
    return replace(lead, session=session, role='worker', grants=_WORK & lead.grants & grants)


def review_route(*, consequential, unresolved, attempted, requested, effective):
    """After authorization, compare project and host (model, effort) pairs."""
    if consequential is False or unresolved is False:
        return 'ordinary'
    if consequential is not True or unresolved is not True or attempted is not False:
        return 'refer'
    if (not isinstance(requested, tuple) or len(requested) != 2
            or not all(isinstance(value, str) and value.strip() for value in requested)
            or requested != effective):
        return 'unavailable'
    return 'request'


@dataclass(frozen=True)
class Execution:
    """Policy requirements or independently observed facts for one session."""
    assignment: Assignment
    generation: str
    workflow_revision: str
    approval_route: str
    sandbox: str
    channel: str
    capabilities: frozenset[str]
    profile: tuple[str, str] | None


@dataclass(frozen=True)
class Probe:
    """Host observation of a bounded exchange in the actual runtime."""
    attempt: str
    session: str
    generation: str
    channel: str
    status: str
    timely: bool


@dataclass(frozen=True)
class Preflight:
    outcome: str
    reason: str
    next_action: str


def _present(value):
    return type(value) is str and bool(value.strip())


def _capabilities(values):
    return type(values) is frozenset and all(_present(value) for value in values)


def _profile_pair(pair):
    return type(pair) is tuple and len(pair) == 2 and all(_present(value) for value in pair)


def preflight(expected, observed, *, action, authorized, ready, ownership_verified,
              provenance_verified, attempt, probe, recovery, delivery):
    """Compare trusted snapshots only. Never launch, authorize, send or replay work."""
    def hold(reason, step='Reconcile the affected assignment with the coordinator'):
        return Preflight('hold', reason, step)

    for fact, verified in (('authorization', authorized), ('readiness', ready),
                           ('ownership', ownership_verified), ('provenance', provenance_verified)):
        if verified is not True:
            return hold(f'{fact} unverified')
    if type(expected) is not Execution or type(observed) is not Execution:
        return hold('execution evidence unavailable')
    target = expected.assignment
    live = observed.assignment
    if type(target) is not Assignment or type(live) is not Assignment:
        return hold('assignment unavailable')
    if (target != live or type(target.issue) is not int or target.revision == '0' * 40
            or target.role == 'standalone' or not _capabilities(target.grants)
            or not permits(live, action, session=target.session, repository=target.repository,
                           issue=target.issue, branch=target.branch, worktree=target.worktree,
                           revision=target.revision)):
        return hold('assignment or grant mismatch')
    for name in ('generation', 'workflow_revision', 'approval_route', 'sandbox', 'channel'):
        required = getattr(expected, name)
        actual = getattr(observed, name)
        if not _present(required) or not _present(actual):
            return hold(f'{name} unavailable')
        if required != actual:
            return hold(f'{name} mismatch')
    if (not re.fullmatch('[0-9a-f]{40}', expected.workflow_revision)
            or expected.workflow_revision == '0' * 40):
        return hold('invalid workflow revision')
    if (not _capabilities(expected.capabilities) or not _capabilities(observed.capabilities)
            or not expected.capabilities <= observed.capabilities):
        return hold('required capability unavailable')
    if expected.profile is not None or target.role == 'escalation-reviewer':
        if not _profile_pair(expected.profile) or not _profile_pair(observed.profile):
            return hold('required profile unavailable')
        if observed.profile != expected.profile:
            return hold('effective profile mismatch')

    if (type(probe) is not Probe or not _present(attempt)
            or (probe.attempt, probe.session, probe.generation, probe.channel) !=
            (attempt, target.session, expected.generation, expected.channel)):
        return hold('probe missing or stale', 'Verify the current session and use a fresh bounded probe')
    if probe.status != 'confirmed' or probe.timely is not True:
        return hold('communication unconfirmed', 'Inspect the route and resolve any pending prompt')
    if recovery is True and delivery == 'confirmed':
        return Preflight('reattach', 'prior delivery confirmed', 'Reattach without resending work')
    if recovery is False and delivery == 'unsent':
        return Preflight('eligible', 'preflight passed', 'Revalidate before authorized dispatch')
    return hold('delivery unresolved', 'Inspect prior effects and the original session before proceeding')


def source_match(items, source_id):
    marker = '<!-- workflow-source: ' + source_id + ' -->'
    matches = [x for x in items if marker in (x.get('body') or '')]
    if len(matches) > 1:
        raise Conflict('Ambiguous source identity: ' + source_id)
    return matches[0] if matches else None


def phase_labels(current, phase=None, modifiers=(), closed=False, state_reason=None):
    """Compute bounded label edit from a freshly read snapshot, preserving others."""
    if not closed and phase not in PHASES:
        raise Invalid('An open workflow Issue requires one supported phase')
    if any(x not in MODIFIERS for x in modifiers):
        raise Invalid('Unknown workflow modifier')
    if 'wf:deferred' in modifiers and phase != 'wf:backlog' and not closed:
        raise Invalid('Deferred work must be backlog')
    terminal = TERMINAL_LABELS if state_reason == 'completed' else set()
    return sorted((set(current) - PHASES - MODIFIERS - TERMINAL_LABELS) |
                  (terminal if closed else {phase, *modifiers}))


def managed_update(expected, fresh, replacement, start, end):
    """Read/compare/update body block. Caller re-reads before native API mutation."""
    if expected != fresh:
        raise Conflict('Remote body changed since read; reconcile human edits before update')
    if fresh.count(start) != 1 or fresh.count(end) != 1 or fresh.index(start) >= fresh.index(end):
        raise Conflict('Missing or ambiguous managed body markers')
    a, b = fresh.index(start) + len(start), fresh.index(end)
    return fresh[:a] + '\n' + replacement.rstrip() + '\n' + fresh[b:]


def issue_findings(item):
    if not isinstance(item, dict):
        raise Invalid('Each Issue snapshot entry must be an object')
    raw_labels = item.get('labels', [])
    if not isinstance(raw_labels, list):
        raise Invalid('Issue snapshot labels must be an array')
    labels = set()
    for label in raw_labels:
        name = label.get('name') if isinstance(label, dict) else label
        if not isinstance(name, str) or not name:
            raise Invalid('Each Issue label must be a nonempty string or an object with a name string')
        labels.add(name)
    state = item.get('state', 'open')
    if not isinstance(state, str):
        raise Invalid('Issue snapshot state must be a string')
    state = state.lower()
    if state not in ('open', 'closed'):
        raise Invalid('Issue snapshot state must be open or closed')
    reason = item.get('state_reason')
    if reason is not None:
        if not isinstance(reason, str) or reason.lower() not in ('completed', 'not_planned', 'duplicate', 'reopened'):
            raise Invalid('Issue snapshot state_reason must be null, completed, not_planned, duplicate or reopened')
        reason = reason.lower()
        if (state == 'open') != (reason == 'reopened'):
            raise Invalid('Issue snapshot state_reason contradicts state')
    evidence = item.get('delivery_evidence')
    if evidence is not None and not isinstance(evidence, str):
        raise Invalid('Issue snapshot delivery_evidence must be a string or null')
    problems = []
    if state == 'closed':
        if labels & (PHASES | MODIFIERS):
            problems.append('Closed Issue has stale workflow labels')
        if labels & TERMINAL_LABELS and reason != 'completed':
            problems.append('Completion label contradicts native closure reason')
        if reason == 'completed' and not (evidence and evidence.strip()):
            problems.append('Completed claim has no indexed delivery evidence; inspect acceptance and merge manually')
    else:
        if labels & TERMINAL_LABELS:
            problems.append('Open Issue has a stale completion label')
        if len(labels & PHASES) != 1:
            problems.append('Open workflow Issue must have exactly one phase')
        if 'wf:deferred' in labels and 'wf:backlog' not in labels:
            problems.append('Deferred modifier requires backlog')
    return problems


def render(catalog):
    text = pathlib.Path(catalog).read_text()
    sections = list(re.finditer(r'^### (WF2-F\d{2}) (.+)$', text, re.M))
    result = []
    for i, match in enumerate(sections):
        body = text[match.end():sections[i + 1].start() if i + 1 < len(sections) else text.index('\n## 5. Cross-feature')].strip()
        fid, title = match.groups()
        result.append(dict(source_id=fid, title=fid + ' ' + title,
                           body='<!-- workflow-source: ' + fid + ' -->\n\n' + body + '\n\n'
                           'Approved acceptance source: [feature catalog](https://github.com/canzheng/workflow-skills/blob/rewrite/workflow-skills-v2/docs/v2/v2-feature-list.md).\n'
                           'Dependency implementation may be verified on the same rewrite branch before merge. Use non-closing PR references until complete delivery.\n'))
    if len(result) != 14 or len({x['source_id'] for x in result}) != 14:
        raise Invalid('Catalog must contain all 14 unique approved feature sections')
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description='Render approved WF2 catalog to temporary Issue bodies; no remote writes')
    p.add_argument('--catalog', required=True)
    args = p.parse_args()
    print(json.dumps(render(args.catalog), indent=2))
