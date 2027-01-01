"""Coordinated issue claims for a trusted host with one local Git common directory."""

import json
import os
import pathlib
import re
import stat
import subprocess
import tempfile
import uuid
from dataclasses import asdict, dataclass, replace

from core import Conflict, Invalid, config
from records import Assignment, delegate, permits

_STORE = 'workflow-claims.git'
_REPO = re.compile(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+')
_REVISION = re.compile(r'[0-9a-f]{40}')
_GENERATION = re.compile(r'[0-9a-f]{32}')


@dataclass(frozen=True)
class Registration:
    """Host-owned enrollment, trusted to cover every writer for this repository."""
    repository: str
    host_id: str
    common_dir: pathlib.Path
    authority_id: str


@dataclass(frozen=True)
class Claim:
    repository: str
    issue: int
    owner: str
    branch: str
    worktree: str
    revision: str
    generation: str
    previous: str | None
    operation: str

    @property
    def state(self):
        return 'released' if self.operation == 'release' else 'active'


@dataclass(frozen=True)
class NativeTask:
    """The launcher's original task binding, kept across checks of this child."""
    parent: Assignment
    generation: str
    handle: str
    attempt: str
    action: str
    files: frozenset[str]


@dataclass(frozen=True)
class Transition:
    claim: Claim
    changed: bool


def _text(value):
    return isinstance(value, str) and bool(value.strip()) and not any(
        char in value for char in '\0\n\r')


def _canonical(value):
    if not isinstance(value, str) or not _REPO.fullmatch(value):
        raise Invalid('Claim repository must be GitHub owner/name')
    if any(part in ('.', '..') for part in value.split('/')):
        raise Invalid('Invalid claim repository')
    return value.lower()


def _generation(value):
    return isinstance(value, str) and _GENERATION.fullmatch(value) is not None


def _git(*args, data=None, allowed=(0,), pass_fds=()):
    # A tool session's Git environment must not redirect the authority or the target.
    env = {key: value for key, value in os.environ.items() if not key.startswith('GIT_')}
    env.update(GIT_CONFIG_NOSYSTEM='1', GIT_CONFIG_GLOBAL=os.devnull, GIT_NO_REPLACE_OBJECTS='1')
    try:
        result = subprocess.run(
            ['git', '--no-optional-locks', '-c', f'core.hooksPath={os.devnull}', *args],
            input=data, capture_output=True, check=False, env=env, pass_fds=pass_fds)
    except (OSError, ValueError) as exc:
        raise Invalid('Git claim verification is unavailable') from exc
    if result.returncode not in allowed:
        raise Conflict('Git claim verification or update failed. Reconcile the exact authority and retry.')
    return result


def _encode(claim):
    return json.dumps(asdict(claim), sort_keys=True, separators=(',', ':')).encode('ascii')


def _require_generation(generation):
    if not _generation(generation):
        raise Invalid('Require an exact claim generation')


def _check_file(root, name):
    if (not _text(name) or pathlib.Path(name).is_absolute()
            or any(part in ('', '.', '..', '.git') for part in name.split('/'))):
        raise Invalid('Require exact checkout-relative files')
    current = root
    try:
        for part in name.split('/'):
            current /= part
            info = current.lstat()
            if current == root / name:
                if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
                    raise Invalid('Require regular files without links')
            elif not stat.S_ISDIR(info.st_mode) or os.path.lexists(current / '.git'):
                raise Invalid('Cannot edit through redirects or nested checkouts')
    except FileNotFoundError:
        return  # New file or directory. Revalidate immediately before writing.
    except OSError as exc:
        raise Invalid('Cannot verify checkout-relative file') from exc


def _confirm(stopped, preserved):
    if stopped is not True or preserved is not True:
        raise Invalid('Require confirmation that all prior writes and children stopped and dirty work was preserved')


class ClaimStore:
    """Call only from a trusted host using authenticated sessions and current assignments."""

    def __init__(self, registration, *, host_id, live_assignment, issue=None):
        if issue is not None and (type(issue) is not int or issue <= 0):
            raise Invalid('Require a positive Issue number for the scoped lookup')
        self.issue = issue
        if (not isinstance(registration, Registration) or not _text(host_id)
                or host_id != registration.host_id
                or not isinstance(registration.common_dir, (str, pathlib.Path))
                or not _generation(registration.authority_id)
                or not callable(live_assignment)):
            raise Invalid('Require trusted registration for this host and one authoritative Git common directory')
        common_dir = pathlib.Path(registration.common_dir)
        if not common_dir.is_absolute() or common_dir.resolve() != common_dir or not common_dir.is_dir():
            raise Invalid('The registered Git common directory must be an existing canonical absolute path')
        self.repository = _canonical(registration.repository)
        self.common_dir = common_dir
        self.binding = (('workflow.authority', registration.authority_id),
                        ('workflow.repository', self.repository), ('workflow.host', host_id))
        self.live_assignment = live_assignment
        self.path = common_dir / _STORE

    def provision(self):
        """One-time trusted enrollment only. A missing operational store requires recovery."""
        if os.path.lexists(self.path):
            raise Conflict('The claim authority path is already in use')
        location = _git('--git-dir', str(self.common_dir), 'rev-parse', '--path-format=absolute',
                        '--git-common-dir').stdout
        if location != os.fsencode(self.common_dir) + b'\n':
            raise Invalid('The registered path must be a Git common directory')
        try:
            with tempfile.TemporaryDirectory(prefix='workflow-claims-', dir=self.common_dir) as staging:
                private = pathlib.Path(staging) / _STORE
                _git('init', '--bare', '--template=', '--object-format=sha1', str(private))
                private.chmod(0o700)
                for key, value in self.binding:
                    _git('--git-dir', str(private), 'config', '--local', key, value)
                os.rename(private, self.path)
        except OSError as exc:
            raise Conflict('Could not provision the private Git claim authority') from exc

    def _store_git(self, *args, **kwargs):
        return _git('--git-dir', str(self.path), *args, **kwargs)

    def _verify_store(self):
        if self.path.resolve() != self.path or not self.path.is_dir():
            raise Conflict('The registered claim authority is missing or relocated. Stop coordinated dispatch.')
        for key, value in self.binding:
            values = self._store_git('config', '--local', '--get-all', key).stdout
            if values != os.fsencode(value) + b'\n':
                raise Conflict('The private Git claim authority does not match its trusted registration')

    def _target(self, session, action, roles):
        if not _text(session):
            raise Invalid('Require an authenticated host session')
        assignment = self.live_assignment(session)
        if (not isinstance(assignment, Assignment) or assignment.role not in roles
                or (self.issue is not None and self.issue != assignment.issue)
                or not _text(assignment.worktree) or not _text(assignment.branch)
                or _canonical(assignment.repository) != self.repository):
            raise Invalid('Require a current authorized session assignment for this repository')

        checkout = pathlib.Path(assignment.worktree)
        if not checkout.is_absolute() or not checkout.is_dir() or checkout.resolve() != checkout:
            raise Invalid('Assignment worktree must be an existing canonical absolute path')
        location = _git('-C', str(checkout), 'rev-parse', '--path-format=absolute', '--show-toplevel',
                        '--git-common-dir').stdout
        if location != os.fsencode(checkout) + b'\n' + os.fsencode(self.common_dir) + b'\n':
            raise Invalid('Unsupported checkout. Dispatch requires a worktree in the registered common directory.')
        worktrees = _git('-C', str(checkout), 'worktree', 'list', '--porcelain', '-z').stdout
        if worktrees.split(b'\0').count(b'worktree ' + os.fsencode(checkout)) != 1:
            raise Invalid('The assignment worktree is missing or ambiguous in Git')
        if _canonical(config(checkout)['repository']) != self.repository:
            raise Invalid('The checkout configuration does not match the registered repository')
        branch_ref = _git('-C', str(checkout), 'symbolic-ref', '--quiet', 'HEAD').stdout
        revision = _git('-C', str(checkout), 'rev-parse', '--verify', 'HEAD^{commit}').stdout
        if (branch_ref != os.fsencode('refs/heads/' + assignment.branch) + b'\n'
                or not _text(assignment.revision)
                or revision != assignment.revision.encode('utf-8') + b'\n'
                or not permits(assignment, action, session=session, repository=assignment.repository,
                               issue=assignment.issue, branch=assignment.branch, worktree=str(checkout),
                               revision=assignment.revision)):
            raise Invalid('The live assignment, grants, branch or revision do not permit the operation')
        return assignment

    def _ref(self, issue):
        return f'refs/claims/{self.repository.encode("ascii").hex()}/{issue}'

    def _read(self, issue):
        self._verify_store()
        ref = self._ref(issue)
        exists = self._store_git('show-ref', '--exists', ref, allowed=(0, 2))
        if exists.returncode == 2:
            return None, '0' * 40
        symbolic = self._store_git('symbolic-ref', '--quiet', ref, allowed=(0, 1))
        if symbolic.returncode == 0:
            raise Conflict('Claim ref must be a direct object reference')
        oid = self._store_git('rev-parse', '--verify', ref).stdout.strip().decode('ascii')
        if not _REVISION.fullmatch(oid) or self._store_git('cat-file', '-t', oid).stdout != b'blob\n':
            raise Conflict('Invalid claim record object')
        data = self._store_git('cat-file', 'blob', oid).stdout
        try:
            if self._store_git('hash-object', '--stdin', data=data).stdout.strip() != oid.encode('ascii'):
                raise ValueError('Claim contents do not match the referenced object')
            claim = Claim(**json.loads(data))
            if (claim.repository != self.repository or type(claim.issue) is not int
                    or claim.issue != issue
                    or claim.operation not in ('acquire', 'release', 'transfer', 'refresh')
                    or not all(_text(value) for value in
                               (claim.owner, claim.branch, claim.worktree, claim.revision))
                    or not pathlib.Path(claim.worktree).is_absolute()
                    or not _REVISION.fullmatch(claim.revision) or not _generation(claim.generation)
                    or (claim.previous is not None and not _generation(claim.previous))
                    or claim.previous == claim.generation
                    or (claim.operation != 'acquire' and claim.previous is None)
                    or _encode(claim) != data):
                raise ValueError('Invalid claim record')
        except (TypeError, ValueError, RecursionError) as exc:
            raise Conflict('Corrupt or ambiguous claim record. Stop coordinated dispatch.') from exc
        return claim, oid

    def _check_checkout(self, claim):
        # Include active claims made with earlier versions of the same store.
        refs = self._store_git('show-ref', allowed=(0, 1))
        if refs.stderr or (refs.returncode and refs.stdout):
            raise Conflict('Cannot verify existing checkout assignments')
        prefix = self._ref('').encode('ascii')
        for line in refs.stdout.splitlines():
            ref = line.partition(b' ')[2]
            if not ref.startswith(prefix):
                continue
            number = ref[len(prefix):]
            if not number.isdigit() or number.startswith(b'0') or len(number) > 20:
                raise Conflict('Ambiguous Issue reference in the claim authority')
            if int(number) == claim.issue:
                continue
            other, _ = self._read(int(number))
            if other is None:
                raise Conflict('Claim disappeared during checkout verification')
            if other.state == 'active' and (other.worktree == claim.worktree or other.branch == claim.branch):
                raise Conflict('Another Issue owns this worktree or branch. Use a dedicated linked worktree.')

    def _write(self, claim, old_oid):
        if claim.operation not in ('acquire', 'transfer'):
            return self._publish(claim, old_oid)
        # Different Issue refs can race for the same checkout. Serialize only
        # checkout selection and publication. Keep the lock in the publishing
        # Git child too, since it may complete after the parent has exited.
        try:
            import fcntl
            directory = os.open(self.path, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                fcntl.flock(directory, fcntl.LOCK_EX)
                self._check_checkout(claim)
                return self._publish(claim, old_oid, pass_fds=(directory,))
            finally:
                os.close(directory)
        except (ImportError, AttributeError, OSError) as exc:
            raise Conflict('Cannot serialize local checkout selection. Hold dispatch.') from exc

    def _publish(self, claim, old_oid, *, pass_fds=()):
        oid = self._store_git('hash-object', '-w', '--stdin', data=_encode(claim)).stdout.strip().decode('ascii')
        return self._store_git('update-ref', '--no-deref', self._ref(claim.issue), oid,
                               old_oid, allowed=(0, 1, 128), pass_fds=pass_fds).returncode == 0

    def _transition(self, assignment, previous, operation):
        return Claim(self.repository, assignment.issue, assignment.session, assignment.branch,
                     assignment.worktree, assignment.revision, uuid.uuid4().hex, previous, operation)

    @staticmethod
    def _matches(claim, assignment, *, revision=True):
        return (claim is not None and claim.state == 'active'
                and (claim.owner, claim.branch, claim.worktree) ==
                (assignment.session, assignment.branch, assignment.worktree)
                and (not revision or claim.revision == assignment.revision))

    def _replay(self, claim, owner, previous, operation):
        return (self._matches(claim, owner) and claim.previous == previous
                and claim.operation == operation)

    def _owner(self, session):
        return self._target(session, 'edit', ('lead',))

    def acquire(self, session, *, expected=None):
        """Acquire once at an absent or exactly released generation; only changed permits launch."""
        if expected is not None and not _generation(expected):
            raise Invalid('Expected release generation is invalid')
        owner = self._owner(session)
        current, oid = self._read(owner.issue)
        if self._replay(current, owner, expected, 'acquire'):
            return Transition(current, False)
        if (current is None and expected is None) or (
                current is not None and current.state == 'released' and current.generation == expected):
            claim = self._transition(owner, expected, 'acquire')
            if self._write(claim, oid):
                return Transition(claim, True)
            current, _ = self._read(owner.issue)
            if self._replay(current, owner, expected, 'acquire'):
                return Transition(current, False)
        raise Conflict('Issue claim is active, stale or changed concurrently. Do not start a writer.')

    def inspect(self, coordinator):
        """Read the latest generation for a current dispatch coordinator."""
        assignment = self._target(coordinator, 'dispatch', ('coordinator',))
        claim, _ = self._read(assignment.issue)
        return claim

    def require_writer(self, session, generation):
        """Revalidate an already launched writer at the exact live generation."""
        return self._writer_claim(self._owner(session), generation)

    def _writer_claim(self, owner, generation):
        _require_generation(generation)
        claim, _ = self._read(owner.issue)
        if not self._matches(claim, owner) or claim.generation != generation:
            raise Conflict('Writer no longer owns the exact live claim')
        self._check_checkout(claim)
        return claim

    def require_worker(self, lead, worker, generation, *, grants):
        """Revalidate a delegated edit or test worker at the lead's exact live generation."""
        owner = self._owner(lead)
        claim = self._writer_claim(owner, generation)
        delegated = delegate(owner, session=worker, grants=grants)
        action = 'edit' if 'edit' in grants else 'test'
        if action not in delegated.grants or self._target(worker, action, ('worker',)) != delegated:
            raise Invalid('Worker assignment exceeds live lead and subtask grants')
        return claim

    def require_native(self, task, *, handle, attempt, action, paths=frozenset(),
                       fresh=False, report_only=False):
        """Check a cooperative native child against its original launch and live parent."""
        if (type(task) is not NativeTask or type(task.parent) is not Assignment
                or not _text(handle) or handle == task.parent.session or not _text(attempt)
                or (handle, attempt, action) != (task.handle, task.attempt, task.action)
                or type(paths) is not frozenset or type(task.files) is not frozenset):
            raise Invalid('Require the original child handle, launch attempt and scoped action')
        owner = self._owner(task.parent.session)
        if owner != task.parent:
            raise Invalid('The parent assignment changed')
        claim = self._writer_claim(owner, task.generation)
        if action in ('review', 'challenge'):
            grant = 'escalate' if action == 'challenge' else 'delegate'
            if (fresh is not True or report_only is not True or grant not in owner.grants
                    or paths or task.files):
                raise Invalid('Native review requires a fresh report-only context and no write scope')
        elif action in ('edit', 'test'):
            child = delegate(owner, session=handle, grants=frozenset({action}))
            if action not in child.grants or report_only is not False:
                raise Invalid('Native subtask exceeds current delegation rights')
            if action == 'edit':
                if not paths or not paths <= task.files:
                    raise Invalid('Require an explicit subset of approved files')
                root = pathlib.Path(owner.worktree)
                for name in task.files:
                    _check_file(root, name)
            elif paths or task.files:
                raise Invalid('A test task cannot request implementation edits')
        else:
            raise Invalid('Unsupported native subtask action')
        return claim

    def release(self, session, generation, *, stopped, preserved):
        """Retain a released marker and reject operations against earlier generations."""
        _require_generation(generation)
        _confirm(stopped, preserved)
        owner = self._owner(session)
        current, oid = self._read(owner.issue)
        if not self._matches(current, owner) or current.generation != generation:
            raise Conflict('Release requires the exact current writer generation')
        claim = self._transition(owner, generation, 'release')
        if not self._write(claim, oid):
            raise Conflict('Claim changed during release. Stop and reconcile.')
        return claim

    def transfer(self, coordinator, incoming, generation, *, stopped, preserved):
        """Authorized replacement of a stopped writer, even if its assignment has expired."""
        _require_generation(generation)
        _confirm(stopped, preserved)
        authority = self._target(coordinator, 'transfer', ('coordinator',))
        owner = self._owner(incoming)
        if authority.issue != owner.issue or authority.session == owner.session:
            raise Invalid('Transfer requires a distinct coordinator for the same Issue')
        current, oid = self._read(owner.issue)
        if self._replay(current, owner, generation, 'transfer'):
            return Transition(current, False)
        if (current is None or current.state != 'active' or current.generation != generation
                or current.owner == owner.session):
            raise Conflict('Transfer requires the exact active generation and a distinct incoming session')
        claim = self._transition(owner, generation, 'transfer')
        if self._write(claim, oid):
            return Transition(claim, True)
        current, _ = self._read(owner.issue)
        if self._replay(current, owner, generation, 'transfer'):
            return Transition(current, False)
        raise Conflict('Claim changed during transfer. Do not start a writer.')

    def refresh(self, session, generation):
        """Keep the same writer and target after a host-authorized revision change."""
        _require_generation(generation)
        owner = self._owner(session)
        current, oid = self._read(owner.issue)
        if not self._matches(current, owner, revision=False) or current.generation != generation:
            raise Conflict('Refresh requires the exact active writer generation')
        if current.revision == owner.revision:
            return Transition(current, False)
        claim = replace(current, revision=owner.revision, previous=generation,
                        generation=uuid.uuid4().hex, operation='refresh')
        if not self._write(claim, oid):
            raise Conflict('Claim changed during refresh. Stop and reconcile.')
        return Transition(claim, True)

    def review(self, session):
        """Verify a pinned read-only assignment without opening the claim store."""
        assignment = self.live_assignment(session) if _text(session) else None
        if isinstance(assignment, Assignment) and assignment.role == 'escalation-reviewer':
            return self._target(session, 'challenge', ('escalation-reviewer',))
        return self._target(session, 'review', ('reviewer',))
