# Exclusive claims for coordinated delivery

A coordinated lead needs an exclusive claim before starting edits. Its key is
the case-normalized GitHub repository and Issue number. The claim binds the
authenticated session to an exact branch, worktree, revision and generation.
GitHub Issues continue to own scope, status and dependencies. Standalone delivery
continues through the ordinary workflow.

## Supported hosts

Dispatch requires one positively registered host and one Git common directory on
a local filesystem for **all** coordinated writers for the repository. Linked
worktrees share that directory, including worktrees whose sessions use the same
GitHub credentials. Independent clones, separate hosts, shared network
filesystems and unknown authority block coordinated dispatch. The operator
verifies this topology and enrolls it in the host's trusted configuration. A
locally observed checkout path, Issue comment, login, proposed grant or tool
message cannot establish authority.

The coordinator and direct launchers use built-in session handles, status,
messages, wait and interruption where available. Cooperating participants
serialize grant changes, claim updates and authorized effects per assignment.
Revalidate before mutations and after resuming. The coordinator confirms
the prior writer and its children have stopped writing to this Issue before
transfer or release. A stop request, idle status or a clean diff alone cannot
prove that detached commands or pending publication stopped. Hold uncertain
recovery. The Git claim cannot fence a process with direct filesystem access.

The private bare Git store lives at `<git-common-dir>/workflow-claims.git`. The
authority ID, host ID and canonical repository must match the host registration. The
store keeps immutable Git blobs and direct refs updated with an exact expected-old
object ID. A release leaves a marker with a fresh generation. A consumer Git
push or mirror does not include objects or refs from this separate Git store.
Keep the store private. Never edit its refs by hand, delete release markers, push
it separately or use its refs as delivery history. Git must support
`git show-ref --exists` (Git 2.43 or later) to distinguish a missing ref from an
error. Read errors, corrupt records and unavailable storage block dispatch.

Use the same updated helper for all coordinated writers. On acquisition or
transfer it briefly locks the private directory with local `flock`, checks
other Issue refs and publishes the Git update. This prevents two Issues
racing for one checkout or branch. The publishing Git process inherits the
lock so an interrupted caller cannot leave a pending update unprotected.
The lock ends when both close their descriptors. It is never held for edits. The claim remains the only
ownership record. A missing directory lock capability blocks acquisition and
transfer. Before upgrading, quiesce older claim writers and reconcile existing
assignments. Older helpers do not participate in checkout serialization.

## Trusted host integration

Import `claims` and `records` from `tools/workflow` in the source checkout or
`.agents/tools/workflow` in an installed consumer. Call the following from the
coordinator or launcher using its trusted registration and assignment lookup. The
module provides an API for host adapters and does not launch tools or agents.
Start a fresh `python3 -I -B` process at the verified consumer root to prevent
shadow imports and unowned bytecode. In a source checkout replace the path
below with `tools/workflow`.

```python
import sys
sys.path.insert(0, ".agents/tools/workflow")
from claims import ClaimStore, Registration

# Values come from the authenticated host and its operator-owned registration.
registration = Registration(repository, enrolled_host_id, git_common_dir, authority_id)
claims = ClaimStore(registration, host_id=current_host_id, live_assignment=lookup_assignment)
```

For first enrollment only, the operator allocates a unique authority ID (for
example `uuid.uuid4().hex`) and calls `claims.provision()`. Record the enrollment
in trusted host configuration. Reconstruct the store using the same registration
after restart. If the operational store is missing, stop coordinated dispatch
until the operator reconciles authority and writer state. Do not re-provision on
that path.

## Running a workstream from the harness

The user designates the coordinator and confirms that all writers cooperate
on the same host. The operator can keep registration in the existing trusted
launch instructions. The coordinator verifies the common directory with
`git rev-parse --path-format=absolute --git-common-dir`. For each approved
Issue, prepare its own branch and linked checkout from the intended base,
for example `git worktree add -b work/issue-12 "$ISSUE_WORKTREE" "$BASE_SHA"`.
Bootstrap and check the pinned workflow in **each** checkout. A sibling's
ignored runtime and skills do not follow a new worktree. Keep uncommitted
work in place. Never repurpose a live assignment's checkout.

Use the built-in launcher to start a native lead with a hold instruction if
its handle is only known after spawning. A held context can report its
identity and inspect the assigned checkout. It has no implementation task.
The coordinator can instead select an already running lead. Obtain the
Issue claim before sending work in either case. Only an authorized
coordinator can designate a lead. An ordinary worker cannot promote itself.

In a verified consumer root run the following helper in a fresh
`python3 -I -B -` invocation. Supply registration and current bindings from
the trusted operator and harness. The bindings can be reconstructed for
each invocation. No resident process or additional registry is needed.

```python
import sys
sys.path.insert(0, ".agents/tools/workflow")
from claims import ClaimStore, NativeTask

def for_issue(registration, host, bindings, number):
    return ClaimStore(registration, host_id=host, issue=number,
                      live_assignment=lambda handle: bindings.get((handle, number)))

def claim_issue(registration, host, bindings, lead, number, released=None):
    store = for_issue(registration, host, bindings, number)
    result = store.acquire(lead, expected=released)
    if not result.changed:
        return None  # Inspect prior delivery. Never launch or resend on replay.
    return store.require_writer(lead, result.claim.generation)
```

Pass a mapping from `(handle, Issue number)` to current `records.Assignment`
values for this repository. For example, call `claim_issue` separately for
Issues 12 and 19 with the same lead handle and distinct worktree bindings.
Keep each returned generation with its own handoff. A conflict on 19 never
grants another launch on 12. If the coordinator cannot track parallel
operations, work sequentially while retaining distinct Issue checkouts.

### Native children under a lead

The launcher checks current grants and `store.require_writer(lead, generation)`
before spawning. It assigns one action and generates a unique attempt ID.
Record the handle returned by the harness. Before edits, verify that the child
targets the approved checkout, regardless of its initial directory. Use
explicit paths for every file tool and a specific working directory for
commands. If the child starts immediately, instruct it to wait for binding
confirmation or to perform these checks before acting. Do not base the
binding on a child's description of its own rights.

Keep the original `NativeTask(parent, generation, handle, attempt, action, files)`
with the launcher. Here `parent` is the exact lead assignment. Supply the
actual handle, attempt and intended action to
`store.require_native(task, handle=handle, attempt=attempt, action=action, ...)`.
For `edit`, provide `paths` as a nonempty frozen subset of approved
checkout-relative file names. Avoid redirects, nested checkouts and hard
links. Recheck before writing because validation cannot freeze a path.
For `test`, use an empty file set and restrict
commands to the authorized tests. For `review` or `challenge`, use empty
file sets and pass `fresh=True, report_only=True` only after confirming the
fresh launch and report-only brief. A challenge requires the escalation
grant and existing profile checks. The ordinary review helper covers a
lead's delegated technical review. A coordinator may independently appoint
a fresh reviewer under project policy without borrowing the lead's claim.

Revalidate at each effect and when consuming results. The helper checks
scope and current ownership, never intercepts tool calls or authenticates a
handle. Children must never publish using inherited credentials. Return evidence
to the lead. Pause editing while another child edits the same Issue.
Revoke stale subtasks after a commit, refresh, transfer or release. Never
replace the original generation on a late report. On recovery check each
Issue separately, even if the same parent or child name appears elsewhere.

## Independently launched leads and workers

The coordinator first authorizes claim acquisition and held startup for a
specific lead. Reserve its unique session identity and register the proposed
binding without sending actionable work. For a first claim, the host calls
`claims.acquire(lead_session)`. For a new claim after
a release, the coordinator reads the exact released generation with
`claims.inspect(coordinator_session)` and the host supplies it as
`expected=released_generation`. Only a successful acquisition with
`changed=True` permits starting the held lead once. Bind the assignment to
that generation and complete the pre-start checks before startup. Dispatch
work only after [execution preflight](contract.md#execution-preflight)
verifies the running session and its communication path. If the check fails,
keep the assignment on hold and preserve the claim.

A replay returns the existing claim generation with `changed=False`. Never
launch a second session. Reconcile uncertain process and delivery state.
Repeat preflight before reattaching to the confirmed original session without
resending work. There is no lease expiry.

Call `claims.require_writer(lead_session, generation)` to revalidate an already
launched writer. For a worker, the host records an explicit scoped subtask,
limits its use to the approved files/actions, and registers the current
`records.delegate` assignment. Verify it using
`claims.require_worker(lead_session, worker_session, generation, grants=subtask_grants)`.
Apply the same held startup and preflight before sending the subtask.
For a test-only assignment, pass `grants=frozenset({"test"})`. The lead
must still own the current claim and have test and delegation rights. The
worker may run the assigned tests without edit rights. Editing tests needs
an explicit edit grant. A worker cannot acquire a separate writer.

## Revision changes for all leads

After an authorized revision change,
update the live assignment and call `claims.refresh(lead_session, generation)`.
Use the returned generation for subsequent checks. Refresh does not grant
another launch.

## Release and transfer

After the lead and all children have stopped writing **for this Issue**, including publication,
and committed and uncommitted work is preserved, the host may call
`claims.release(lead_session, generation, stopped=True, preserved=True)`.
Use a current coordinator with the `transfer` grant for replacement, including
where the prior session cannot release. Confirm the old session and all
children have stopped and its dirty work is preserved, bound to that exact
generation. Call
`claims.transfer(coordinator_session, incoming_lead_session, generation, stopped=True, preserved=True)`.
On `changed=True`, bind the incoming lead to the new generation without
sending work. Use the applicable native checks or independent session
preflight before dispatch. An elapsed timeout, unresponsive session or
revoked grant gives no evidence that processes have stopped. If stop or preservation is uncertain, hold the affected dispatch.
None of these operations switches branches, resets an index, removes untracked
files or cleans a worktree.

For independently launched report-only review, `claims.review(reviewer_session)` verifies the live role,
grant and pinned checkout without touching the claim store. Inspect the pinned
revision read-only. Starting, finishing or timing out a review leaves the
writer's claim in place. Review sessions cannot acquire, transfer, refresh or
release writer claims.
