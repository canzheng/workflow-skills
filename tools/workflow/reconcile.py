"""Manual dependency reconciliation over fresh native snapshots and trusted evidence."""
import json
import re
from dataclasses import dataclass, field, replace
from graphlib import CycleError, TopologicalSorter

from core import Invalid, MODIFIERS, PHASES, TERMINAL_LABELS
from records import Assignment, issue_findings, permits

_REPOSITORY = r'[A-Za-z0-9-]+/(?!\.\.?(?:/|$))[A-Za-z0-9_.-]+'
_ISSUE = rf'https://github\.com/({_REPOSITORY})/issues/([1-9][0-9]{{0,9}})'
_PR = rf'https://github\.com/({_REPOSITORY})/pull/([1-9][0-9]{{0,9}})'
_READABLE = re.compile(r'^Direct prerequisites\s*(?:[:—–-])\s*(.*)$', re.I)
_LINK = re.compile(r'(?:\[(?P<label>[^\]\n]+)\]\((?P<markdown>' + _ISSUE + r')\)'
                   r'|<(?P<autolink>' + _ISSUE + r')>|(?P<bare>' + _ISSUE + r')(?=$|[\s,;]))')
_REFERENCE = re.compile(r'https?://\S+/issues/|#[0-9]+', re.I)
_HEADING = re.compile(r'^#{1,6}[ \t]+(.*?)(?:[ \t]+#+)?$')
_FENCE = re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')
_WORKFLOW_LABELS = PHASES | MODIFIERS | TERMINAL_LABELS


@dataclass(frozen=True)
class Issue:
    url: str
    body: str
    state: str
    state_reason: str | None
    labels: frozenset[str]


@dataclass(frozen=True)
class Target:
    repository: str
    branch: str
    revision: str


@dataclass(frozen=True)
class Delivery:
    issue: str
    pr: str
    merge_revision: str
    target: Target
    base_branch: str
    merged: bool
    merge_reachable: bool
    acceptance_verified: bool
    retained_content_verified: bool


@dataclass(frozen=True)
class Readiness:
    batch_eligible: bool
    unrelated_holds: tuple[str, ...] = ()
    may_clear_blocked: bool = False


@dataclass(frozen=True)
class PhaseGrant:
    assignment: Assignment
    session: str
    branch: str
    worktree: str
    revision: str


@dataclass(frozen=True)
class Proposal:
    consumer: str
    reasons: tuple[str, ...]
    add: frozenset[str] = frozenset()
    remove: frozenset[str] = frozenset()
    active_review: bool = False
    consumer_snapshot: tuple = field(default=(), repr=False)


@dataclass(frozen=True)
class Result:
    proposal: Proposal
    outcome: str


class Unavailable(Exception):
    """The adapter cannot establish a live read or confirm a native edit."""


def _issue_url(value):
    match = re.fullmatch(_ISSUE, value, re.ASCII) if isinstance(value, str) else None
    if match is None:
        raise Invalid('Expected an exact GitHub Issue URL')
    repository, issue = match.groups()
    return f'https://github.com/{repository.lower()}/issues/{issue}'


def _revision(value):
    return isinstance(value, str) and value != '0' * 40 and re.fullmatch(r'[0-9a-f]{40}', value) is not None


def _without_fences(body):
    lines = []
    fence = None
    for line in body.splitlines():
        match = _FENCE.match(line)
        if fence:
            if (match and match[1][0] == fence[0] and len(match[1]) >= len(fence)
                    and not match[2].strip()):
                fence = None
        elif match:
            fence = match[1]
        else:
            lines.append(line)
    return '\n'.join(lines)


def _readable_requirement(line, link):
    url = _issue_url(link['markdown'] or link['autolink'] or link['bare'])
    reason = line[link.end():].strip(' \t-–—:.')
    if not reason or not any(char.isalnum() for char in reason):
        raise Invalid('Readable prerequisite link must include its reason')
    if _REFERENCE.search(line[:link.start()]) or _REFERENCE.search(reason):
        raise Invalid('Readable prerequisite contains an extra Issue reference')
    label = (link['label'] or '').strip()
    if _REFERENCE.search(label):
        if re.fullmatch(_ISSUE, label, re.ASCII):
            consistent = _issue_url(label) == url
        else:
            number = url.rsplit('/', 1)[1]
            consistent = re.fullmatch(rf'(?:Issue[ \t]+)?#{number}', label, re.I) is not None
        if not consistent:
            raise Invalid('Readable link text contradicts its prerequisite URL')
    return url


def _requires(body):
    active = _without_fences(body)
    comments = re.finditer(r'^ {0,3}<!-- workflow-requires: ([^\r\n]*?) -->[ \t]*$|<!--.*?-->',
                           active, re.M | re.S)
    markers = [comment[1] for comment in comments if comment[1] is not None]
    if len(markers) != 1 or active.count('<!-- workflow-requires') != 1:
        raise Invalid('Missing, malformed or duplicate workflow-requires marker')
    try:
        values = json.loads(markers[0])
    except (ValueError, RecursionError):
        raise Invalid('Malformed workflow-requires JSON') from None
    if type(values) is not list:
        raise Invalid('workflow-requires must be a JSON array of Issue URLs')
    declared = tuple(_issue_url(value) for value in values)
    if len(set(declared)) != len(declared):
        raise Invalid('Duplicate Issue URLs in workflow-requires')

    visible = re.sub(r'<!--.*?-->', '', active, flags=re.S)
    readable = []
    section = False
    independent = False
    for line in visible.splitlines():
        line = line.strip()
        heading = _HEADING.fullmatch(line)
        if heading:
            section = heading[1].casefold() in ('dependencies', 'direct prerequisites')
            continue
        header = _READABLE.match(line)
        if header:
            line = header[1]
            section = True
        elif not section:
            continue
        if re.fullmatch(r'(?:none|independent: no required issue prerequisites)[.!]?', line, re.I):
            independent = True
            continue
        links = tuple(_LINK.finditer(line))
        if not links:
            if header and line or line.startswith(('- ', '* ')) or _REFERENCE.search(line):
                raise Invalid('Readable prerequisite must use an exact GitHub Issue URL')
            continue
        if len(links) != 1:
            raise Invalid('Write one readable prerequisite and reason per line')
        readable.append(_readable_requirement(line, links[0]))
    if sorted(declared) != sorted(readable) or (independent and readable):
        raise Invalid('Readable prerequisites contradict workflow-requires')
    return declared


def _read_issue(url, read_issue):
    issue = read_issue(url)
    if (not isinstance(issue, Issue) or _issue_url(issue.url) != url
            or not isinstance(issue.body, str) or issue.state not in ('open', 'closed')
            or not isinstance(issue.labels, frozenset)):
        raise Invalid('Invalid or mismatched live Issue snapshot')
    issue_findings({'state': issue.state, 'state_reason': issue.state_reason,
                    'labels': list(issue.labels)})
    if any(type(label) is not str for label in issue.labels):
        raise Invalid('Expected normalized native Issue label names')
    return issue


def _graph(consumer, read_issue):
    graph = TopologicalSorter()
    issues = {consumer.url: consumer}
    requires = {}
    pending = [consumer.url]
    seen = set()
    problems = []
    while pending:
        url = pending.pop()
        if url in seen:
            continue
        seen.add(url)
        try:
            if url not in issues:
                issues[url] = _read_issue(url, read_issue)
            requires[url] = _requires(issues[url].body)
        except (OSError, Unavailable):
            problems.append(f'{url}: cannot read live prerequisite Issue')
            continue
        except Invalid as error:
            problems.append(f'{url}: {error}')
            continue
        graph.add(url, *requires[url])
        pending.extend(reversed(requires[url]))
    try:
        graph.prepare()
    except CycleError as error:
        problems.append('Dependency cycle: ' + ' -> '.join(error.args[1]))
    return requires.get(consumer.url, ()), issues, problems


def _dependency(consumer, prerequisite, url, read_target, read_delivery):
    if prerequisite.state == 'open':
        reason = 'prerequisite was reopened' if prerequisite.state_reason == 'reopened' else 'prerequisite is open'
        return False, f'{url}: {reason}'
    if prerequisite.state_reason != 'completed':
        reason = prerequisite.state_reason or 'missing native closure reason'
        return False, f'{url}: closure is not completed ({reason})'

    target = read_target(consumer, prerequisite)
    if (not isinstance(target, Target)
            or not isinstance(target.repository, str)
            or not re.fullmatch(_REPOSITORY, target.repository)
            or not isinstance(target.branch, str) or not target.branch.strip()
            or not _revision(target.revision)):
        raise Invalid('Missing or invalid intended target and live revision')
    suffix = f'{target.repository}/{target.branch} at {target.revision}'
    evidence = read_delivery(consumer, prerequisite, target)
    if evidence is None:
        return False, f'{url}: accepted delivery evidence missing for {suffix}'
    if (not isinstance(evidence, Delivery) or _issue_url(evidence.issue) != url
            or not isinstance(evidence.pr, str)
            or not re.fullmatch(_PR, evidence.pr, re.ASCII)
            or any(type(value) is not bool for value in (evidence.merged, evidence.merge_reachable,
                    evidence.acceptance_verified, evidence.retained_content_verified))):
        raise Invalid('Invalid delivery evidence or mismatched linked Issue')
    if evidence.target != target or evidence.base_branch != target.branch:
        raise Invalid(f'Delivery evidence does not cover live intended target {suffix}')
    if not evidence.merged:
        return False, f'{url}: PR {evidence.pr} has not merged on {suffix}'
    if (evidence.pr.split('/pull/')[0].removeprefix('https://github.com/').lower()
            != target.repository.lower() or not _revision(evidence.merge_revision)):
        raise Invalid('Merged PR is missing an exact merge revision or is from another repository')
    if not evidence.merge_reachable:
        return False, f'{url}: PR {evidence.pr} merge is absent from {suffix}'
    if not evidence.retained_content_verified:
        return False, f'{url}: retained content failed verification on {suffix} (possible revert)'
    if not evidence.acceptance_verified:
        return False, f'{url}: acceptance is unverified on {suffix}'
    return True, (f'{url}: accepted delivery via {evidence.pr} at merge '
                  f'{evidence.merge_revision} verified on {suffix}')


def _workflow_snapshot(issue):
    return issue.state, issue.state_reason, issue.body, issue.labels & _WORKFLOW_LABELS


def _preview(url, read_issue, read_target, read_delivery, read_readiness, *, planning_labels=None):
    try:
        url = _issue_url(url)
        issue = _read_issue(url, read_issue)
    except (Unavailable, OSError):
        return Proposal(url, ('Cannot read live consumer Issue',)), None
    except Invalid as error:
        return Proposal(url, (str(error),)), None

    snapshot = _workflow_snapshot(issue)
    if issue.state == 'closed':
        return Proposal(url, ('Consumer Issue is closed',)), snapshot

    # Traverse the prerequisite graph for integrity, then check every direct dependency.
    canonical_issue = Issue(url, issue.body, issue.state, issue.state_reason, issue.labels)
    direct, issues, problems = _graph(canonical_issue, read_issue)
    uncertain = bool(problems)
    reasons = list(problems)
    satisfied = not uncertain
    for dependency in direct:
        if dependency not in issues:
            continue
        try:
            accepted, reason = _dependency(canonical_issue, issues[dependency], dependency,
                                           read_target, read_delivery)
        except (Unavailable, OSError):
            accepted, reason = False, f'{dependency}: cannot read live target or delivery evidence'
            uncertain = True
        except Invalid as error:
            accepted, reason = False, f'{dependency}: {error}'
            uncertain = True
        reasons.append(reason)
        satisfied &= accepted

    labels = snapshot[3] if planning_labels is None else planning_labels
    phases = labels & PHASES
    active = bool(labels & {'wf:in-progress', 'wf:review'})
    phase_problems = issue_findings({'labels': sorted(labels), 'state': issue.state,
                                   'state_reason': issue.state_reason})
    if phase_problems or active or 'wf:deferred' in labels:
        reasons.extend(phase_problems)
        if active:
            reasons.append('Active consumer requires coordinator review' if not satisfied or phase_problems
                           else 'Active consumer phase is preserved')
        if 'wf:deferred' in labels:
            reasons.append('Consumer is deferred')
        return Proposal(url, tuple(reasons), active_review=active and (not satisfied or bool(phase_problems))), snapshot

    try:
        policy = read_readiness(canonical_issue)
    except (Unavailable, OSError):
        policy = None
    if (not isinstance(policy, Readiness)
            or type(policy.batch_eligible) is not bool
            or type(policy.may_clear_blocked) is not bool
            or type(policy.unrelated_holds) is not tuple
            or not all(isinstance(hold, str) and hold.strip() for hold in policy.unrelated_holds)):
        reasons.append('Batch eligibility or independent holds could not be verified')
    elif policy.unrelated_holds:
        reasons.extend(policy.unrelated_holds)
    elif not policy.batch_eligible:
        reasons.append('Consumer is outside the approved eligible batch')
    elif uncertain:
        reasons.append('Resolve uncertain dependency evidence before editing')
    elif satisfied and 'wf:blocked' in labels and not policy.may_clear_blocked:
        reasons.append('Existing blocker ownership could not be verified')
    else:
        desired = {'wf:ready'} if satisfied else {'wf:backlog', 'wf:blocked'}
        reasons.append('All direct prerequisites verified' if satisfied else 'Direct prerequisites are unsatisfied')
        return Proposal(url, tuple(reasons), frozenset(desired - labels),
                        frozenset((phases | (labels & {'wf:blocked'})) - desired)), snapshot
    return Proposal(url, tuple(reasons)), snapshot


def _consumers(consumers):
    # Deduplicate canonical aliases while isolating malformed consumer inputs.
    if isinstance(consumers, (str, bytes)):
        raise Invalid('Pass an iterable of Issue URLs')
    result = []
    for value in consumers:
        try:
            value = _issue_url(value)
        except Invalid:
            if not isinstance(value, str):
                value = '<invalid consumer Issue URL>'
        if value not in result:
            result.append(value)
    return result


def preview(consumers, *, read_issue, read_target, read_delivery, read_readiness):
    """Read native state and return one proposed label delta per explicit consumer."""
    return tuple(_bound_preview(url, read_issue, read_target, read_delivery, read_readiness)
                 for url in _consumers(consumers))


def _bound_preview(url, *readers, planning_labels=None):
    proposal, snapshot = _preview(url, *readers, planning_labels=planning_labels)
    return replace(proposal, consumer_snapshot=snapshot)

def _authorized(url, read_grant):
    try:
        grant = read_grant(url)
    except (Unavailable, OSError):
        return False
    repository, issue = re.fullmatch(_ISSUE, url, re.ASCII).groups()
    return (isinstance(grant, PhaseGrant) and isinstance(grant.assignment, Assignment)
            and grant.assignment.role == 'coordinator'
            and permits(grant.assignment, 'phase', session=grant.session, repository=repository,
                        issue=int(issue), branch=grant.branch, worktree=grant.worktree,
                        revision=grant.revision))


def _steps(proposal):
    if proposal.add:
        yield proposal.add, frozenset()
    # Keep a blocker until the phase change is confirmed.
    for label in sorted(proposal.remove, key=lambda label: label == 'wf:blocked'):
        yield frozenset(), frozenset({label})


def _apply(proposal, readers, read_grant, edit_labels):
    url = proposal.consumer
    original = proposal.consumer_snapshot
    interim = original
    uncertain_response = False
    for index, (add, remove) in enumerate(_steps(proposal)):
        if index:
            # Check the exact readback from the last step. Recompute the approved
            # transition against the original labels while our edit is in flight.
            fresh = _bound_preview(url, *readers, planning_labels=original[3])
            if (fresh.consumer_snapshot != interim
                    or replace(fresh, consumer_snapshot=original) != proposal):
                return 'held: live state or evidence changed during the approved edit'
        if not _authorized(url, read_grant):
            return 'held: live coordinator phase grant missing'
        try:
            edit_labels(url, add=add, remove=remove)
        except (Unavailable, OSError):
            uncertain_response = True
        try:
            actual = _workflow_snapshot(_read_issue(url, readers[0]))
        except (Unavailable, OSError, Invalid):
            return 'held: could not confirm the edit by readback'
        desired = (interim[3] | add) - remove
        if actual[:3] != interim[:3] or actual[3] != desired:
            return 'held: readback differs from the approved result'
        interim = actual
    return 'confirmed by readback' if uncertain_response else 'applied'


def reconcile(consumers, *, read_issue, read_target, read_delivery, read_readiness,
              read_grant, edit_labels, approved):
    """Apply approved proposal deltas and verify native readback for each attempt."""
    proposed = {}
    for proposal in approved:
        if type(proposal) is not Proposal or proposal.consumer in proposed:
            raise Invalid('Approve exact, unique proposals from preview')
        proposed[proposal.consumer] = proposal
    readers = read_issue, read_target, read_delivery, read_readiness
    results = []
    for url in _consumers(consumers):
        current = _bound_preview(url, *readers)
        if not (current.add or current.remove):
            outcome = 'no edit'
        elif current != proposed.get(url):
            outcome = 'held: approved proposal changed or missing'
        else:
            outcome = _apply(current, readers, read_grant, edit_labels)
        results.append(Result(current, outcome))
    return tuple(results)
