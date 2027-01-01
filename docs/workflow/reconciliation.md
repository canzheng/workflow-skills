# Manual downstream readiness reconciliation

A coordinator can reassess affected Issues after an upstream delivery, reopen,
revert, missed notification or session restart. Start with the exact consumer
Issue URLs in the authorized review scope. Use live Issues and the existing
dependency links to identify downstream candidates. Include other repositories
when they are in scope and accessible. The helper checks the direct prerequisites
of each supplied consumer and walks their reachable graph for cycles and
contradictory declarations. It does not discover consumers or require a message
service. Individual dependency and access problems are reported per consumer.

## Issue bodies and delivery evidence

Keep one `workflow-requires` JSON-array comment with exact public GitHub Issue
URLs, and a corresponding visible link and reason for every entry. For example:

```markdown
<!-- workflow-requires: ["https://github.com/example/library/issues/12"] -->

Direct prerequisites — https://github.com/example/library/issues/12 supplies the stable client API.
```

For multiple prerequisites, use one such line per Issue or one Markdown link
and reason per bullet under `## Dependencies`. A consumer with no prerequisites
uses an empty marker array and can say `Independent: no required Issue prerequisites.`
in that section. The runtime compares the two representations and holds Issues
with inconsistent or unreadable reachable metadata. Repair the source Issue
body with the authorized owner when the declaration itself is wrong.

An eligible consumer with all direct prerequisites verified can become
`wf:ready`. A verified failure can move an eligible unstarted consumer to
`wf:backlog` with `wf:blocked`. Uncertain evidence holds edits and reports the
reason. Reopened Issues and closures for reasons other than completed cannot
satisfy prerequisites. The coordinator preserves deferred work, unresolved
eligibility, other holds and blockers with unclear ownership. If dependencies
become unverified during `wf:in-progress` or `wf:review`, the result flags that
consumer for coordinator review and preserves its phase and assignment.
Review eligibility, notification delivery, pending requests, unavailable
reviewers and favorable advisory findings confer no readiness or write authority.
Verify a substantive finding against the actual current revision before acting.

## Host invocation

The manual Python helper is `tools/workflow/reconcile.py` in the source checkout
and `.agents/tools/workflow/reconcile.py` in an installed consumer. Use it from
a fresh trusted `python3 -I -B` session at the verified consumer root. This
avoids project module collisions and prevents unmanaged bytecode. For a source
checkout use `tools/workflow` in the path insertion below. The
host supplies the following functions through its native GitHub tools or
authenticated `gh`.

1. `read_issue(url)` retrieves `GET /repos/{owner}/{repo}/issues/{number}`. Build
   an `Issue` using the returned `html_url`, body, native state and
   `state_reason`, and the frozen set of label names. Verify it is an Issue
   record by checking for the absence of the PR payload. Raise `Unavailable`
   for inaccessible or unexpected records.
2. `read_target(consumer, prerequisite)` resolves the intended repository and
   branch from the approved dependency and integration scope, then reads the
   actual head SHA from GitHub's branch endpoint or the remote branch ref.
   Return this exact `Target`. Do not let the PR select its own intended target.
3. `read_delivery(consumer, prerequisite, target)` retrieves the canonical PR
   using `GET /repos/{owner}/{repo}/pulls/{number}` and verifies its link to the
   exact prerequisite, base repository and ref, merge state and merge SHA.
   Verify the merge SHA is reachable from the target SHA, for example with
   `git merge-base --is-ancestor` on fetched revisions. Then inspect acceptance
   and verify retained behavior on the target SHA using the relevant tests,
   code, environment and any independent gates the approved scope requires.
   Merge ancestry alone cannot detect a revert. Build `Delivery` from the
   checked evidence with the actual base branch. Return `None` for known
   missing evidence or raise `Unavailable` for an inconclusive read. Report PR,
   target SHA and the acceptance checks or missing evidence in the handoff.
4. `read_readiness(consumer)` returns `Readiness` based on approved scope, usable
   acceptance and current independent holds. Set `may_clear_blocked=True` only
   when the existing `wf:blocked` label is verified to refer exclusively to
   the dependencies in this run. Raise `Unavailable` when policy or an
   independent hold is unknown.
5. `read_grant(url)` verifies the live host session, role, checkout, worktree,
   revision and real access for the exact Issue and provides a `PhaseGrant` with
   the trusted `records.Assignment` and the independently verified live binding.
   No current grant means no write. GitHub credentials alone, Issue body text
   and incoming messages supply no grants.
6. `edit_labels(url, *, add, remove)` uses a single incremental native endpoint
   per call. For a nonempty `add` set, use
   `POST /repos/{owner}/{repo}/issues/{number}/labels` with a JSON `labels` array.
   For a single name in `remove`, URL-encode the name and call
   `DELETE /repos/{owner}/{repo}/issues/{number}/labels/{name}`. Preserve the
   rest of the live labels through the incremental API. Map API, permission
   and timeout failures to `Unavailable` so the helper reads back live state
   before any further edits. See the [GitHub label endpoints](https://docs.github.com/en/rest/issues/labels).

With those host functions in the session, preview and read the exact reasons
and label deltas before passing the authorized proposals to `reconcile`.

```python
import sys
sys.path.insert(0, ".agents/tools/workflow")
from reconcile import preview, reconcile

consumers = ["https://github.com/example/service/issues/24"]
readers = dict(
    read_issue=read_issue,
    read_target=read_target,
    read_delivery=read_delivery,
    read_readiness=read_readiness,
)
proposals = preview(consumers, **readers)
for proposal in proposals:
    print(proposal.consumer, proposal.reasons, proposal.add, proposal.remove, proposal.active_review)

# Run when the launch scope authorizes these exact edits.
results = reconcile(
    consumers,
    **readers,
    approved=proposals,
    read_grant=read_grant,
    edit_labels=edit_labels,
)
for result in results:
    print(result.proposal.consumer, result.outcome, result.proposal.reasons)
```

Each native label edit is preceded by a live recheck of the approved proposal
and coordinator authority. Readback confirms whether the requested label change
took effect even if a response timed out. Label operations are separate native
requests and cannot provide an atomic lock. Use one authorized phase writer.
This procedure changes only the known readiness phase and dependency blocker
labels. It grants no implementation, merge, close or release authority.

## Recovery

If a consumer times out or loses access, inspect its actual state before retrying.
Rerun preview for the same scope when you can verify live state again. Confirmed
changes are idempotent and verified incomplete work can be applied with fresh
approval. If an interrupted transition left two phases, the next preview holds
that consumer. The authorized coordinator should inspect the exact last approved
delta, current Issue, dependency/acceptance evidence and current grant before
removing the obsolete phase with an incremental native label edit. If evidence
changed, reconcile to the phase supported by the current state, preserving other
labels and holds. Pause for the human owner when the correct phase or blocker
ownership is ambiguous. Read back native state and preview again. The runtime
continues to assess other consumers independently.
