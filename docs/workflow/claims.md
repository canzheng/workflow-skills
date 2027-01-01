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

The trusted host owns registration, authenticated session identities, live
assignments, process launch and child supervision. It prevents writes outside the
authorized writer run and serializes subordinate edits through that writer.
Serialize assignment and grant changes (including revocation) with validation,
claim mutation, launch and authorized effects for that assignment across host
processes. Revalidate before launch, before mutations and after resuming. A generation check is a momentary
observation. A host must quiesce the writer and children before transferring or
releasing authority, including when several host processes can act. The local
Git primitive arbitrates concurrent claim updates. It does not fence arbitrary
processes that bypass the host or already have direct filesystem access.

The private bare Git store lives at `<git-common-dir>/workflow-claims.git`. The
authority ID, host ID and canonical repository must match the host registration. The
store keeps immutable Git blobs and direct refs updated with an exact expected-old
object ID. A release leaves a marker with a fresh generation. A consumer Git
push or mirror does not include objects or refs from this separate Git store.
Keep the store private. Never edit its refs by hand, delete release markers, push
it separately or use its refs as delivery history. Git must support
`git show-ref --exists` (Git 2.43 or later) to distinguish a missing ref from an
error. Read errors, corrupt records and unavailable storage block dispatch.

## Trusted host integration

Import `claims` and `records` from `tools/workflow` in the source checkout or
`.agents/tools/workflow` in an installed consumer. Call the following from the
trusted host process with the host's own registry and assignment lookup. The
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
A worker cannot acquire a separate writer. After an authorized revision change,
update the live assignment and call `claims.refresh(lead_session, generation)`.
Use the returned generation for subsequent checks. Refresh does not grant
another launch.

After the lead and all children have stopped writing, including publication,
and committed and uncommitted work is preserved, the host may call
`claims.release(lead_session, generation, stopped=True, preserved=True)`.
Use a current coordinator with the `transfer` grant for replacement, including
where the prior session cannot release. Confirm the old session and all
children have stopped and its dirty work is preserved, bound to that exact
generation. Call
`claims.transfer(coordinator_session, incoming_lead_session, generation, stopped=True, preserved=True)`.
On `changed=True`, bind the new generation, complete the pre-start checks
and start the incoming lead once without work. Repeat the running session
preflight before dispatch. An elapsed timeout, unresponsive session or
revoked grant gives no evidence that processes
have stopped. If stop or preservation is uncertain, hold the affected dispatch.
None of these operations switches branches, resets an index, removes untracked
files or cleans a worktree.

For read-only review, `claims.review(reviewer_session)` verifies the live role,
grant and pinned checkout without touching the claim store. Inspect the pinned
revision read-only. Starting, finishing or timing out a review leaves the
writer's claim in place. Review sessions cannot acquire, transfer, refresh or
release writer claims.
