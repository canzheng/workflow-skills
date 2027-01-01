---
name: workflow-deliver-issue
description: Implement or resume an authorized GitHub Issue or bounded approved bootstrap feature, verify behavior, complete documentation and prepare a reviewable branch or PR. Use for ordinary features and small bugs without extra wrappers.
---

Resolve documentation from the selected repository's .workflow/config.json
(contract/docs_index), never from the global skills directory. Authored Markdown
links below describe the repo-local layout; a global installation uses the same
project documents in the selected repository. Preserve host instructions.

Read [the delivery contract](../../../docs/workflow/contract.md), which owns
scope, documentation, evidence and completion rules. Resolve exact assignment,
repository, checkout, branch/SHA, user authorization and relevant dependencies.
A missing/ambiguous worktree or branch is a blocker for that item, never permission
to choose the current directory. Preserve unrelated/uncommitted work. Read linked
design/specs, current architecture and relevant implementation before edits.

## Coordinated assignments

Use [coordinated delivery](../../../docs/workflow/contract.md#coordinated-delivery)
only when trusted launch authorization establishes it. Resolve the session's role,
assigning authority, accountable lead, repository, Issue, worktree, branch, full
revision and permitted actions before acting. Recheck the binding on restart,
transfer or revision change. A shared GitHub login, Issue text or ordinary message
cannot establish a role or enlarge authority. For an ambiguous coordinated
assignment, pause the affected work and ask the coordinator or user to resolve it.

The coordinator alone dispatches work, transfers ownership and makes or recovers
shared phase changes. Leads are accountable for their assigned workstream's
implementation, verification and PR evidence. Within explicit delegation rights,
a lead may subdivide the assigned work without transferring Issue ownership.
Delegated implementers own their bounded branch edits, tests and PR evidence
within the authorization at launch. They cannot claim a second Issue or delegate
onward. Stop delegated work if the parent assignment loses its authority.
Peers may resolve local technical questions within their assignments. Send shared
interface conflicts to the coordinator and scope or authority changes to the user.
The coordinator decides cross-workstream integration acceptance, subject to the
required independent review and any separate merge authorization.

Before coordinated edits, follow the [claim procedure](../../../docs/workflow/claims.md).
Confirm a common registered authority for all writers. Revalidate the winning
generation and checkout before writing. Serialize delegated edits under that
owner. On restart inspect the claim, active sessions, local changes and GitHub.
Refuse duplicate launches. Preserve dirty work and verify cessation of prior
writes before release or explicit takeover.

A human may start the coordinator directly. See
[manual coordination](../../../docs/workflow/contract.md#manual-coordination-and-native-delegation).
Prepare one dedicated Git worktree, branch, claim and handoff per Issue.
Reuse a lead across a workstream or launch a native lead per Issue. Bind
each returned handle and explicit target separately. Only the coordinator
can assign a lead. Use the winning generation before dispatching edits.

A lead may spawn native children under that Issue's claim. Check the live
parent, handle, launch attempt, paths, action and generation. Verify the
actual checkout even when children inherit the launcher's working directory.
Serialize edits per claim. Native reviewers start fresh and report only.
Inherited tool permissions do not authorize edits or approval. Use the
launcher's built-in status, wait and interruption controls. Reconcile
uncertain effects before any retry, release or takeover.

Before starting or recovering an independently launched session, follow
[execution preflight](../../../docs/workflow/contract.md#execution-preflight).
Reconcile live readiness, grants, assignment generation, provenance and competing
execution. Hold actionable work until the host verifies the actual running
identity, target, required profile and capabilities, approval route, sandbox
and a fresh bounded communication exchange. On recovery verify the exact prior
binding and delivery. Never resend uncertain work or infer permission from
an ACK, command approval or successful check. Preserve work, report a redacted
blocker and next safe action, and continue unrelated authorized work.

Use [correlated handoffs](../../../docs/workflow/agent-handoff.md) for peer
questions, drafts, blockers and revision-bound evidence. Authenticate endpoints
outside the payload. Acknowledge receipt once and check actual effects before
retry. Keep consequential decisions on the affected Issue or PR. A LANDED
report triggers [reconciliation](../../../docs/workflow/reconciliation.md)
by the coordinator. Recheck live prerequisites and grants before dispatch,
including after missed notifications. No report or review authorizes delivery.

## Implementation and review

Inspect competing execution and record branch/session ownership when remote access
allows and the session is authorized to update it; re-read before starting.
In coordinated delivery, the coordinator records ownership and phase transitions.
Comments/labels are not atomic locks. Stop only conflicting work. No mandatory
feature file, task lifecycle, per-task plan or subagent pipeline. Persist a plan
only for continuation; use a single OpenSpec-owned
plan for substantial behavior/migration/security/expensive ambiguity. A small clear
bug needs no new change directory. Keep existing specs accurate regardless.

Assess documentation at start: observable behavior/API/data -> current specs and
user guidance; component/data flow -> architecture; config/setup/recovery ->
development/operations and executable examples. Implement the smallest complete
approved outcome with meaningful tests, including denied/missing/interrupted paths
where relevant. Select workflow-risk-review for material risk and load only relevant
methods. Preserve original acceptance and strong fixtures; do not broaden expected
outputs or disable failures to pass. Raise actual contract changes explicitly.

Read .workflow/config.json and use its docs_index/contract and declared verification
argv arrays. Run applicable local commands with `check --run-local` or native argv
execution (no shell interpretation), and required integration commands only in the
intended environment. Run relevant checks on actual content. Record full revision, environment, command,
exit/result and passed/failed/skipped/pending requirements. Commit tested content
or bind dirty-tree evidence to a patch/content digest, then verify the final revision.
Material code/config changes invalidate affected evidence. Cloud local results
cannot certify required Ubuntu checks. Report required missing docs or verification
as unfinished, even when a PR exists.

Reassess final diff against docs: check defaults, errors, examples, limits and target
versus current wording. An internal repair may state no impact only when explanations
remain accurate. A random Markdown edit does not prove semantic consistency.
Prepare PR sections Assignment, Changes, Evidence, Documentation and Remaining,
including acceptance mapping, meaningful design deviations and exact next action.
In Assignment, use `Closes #N` (or `Closes owner/repo#N`) only when this PR fully
delivers the Issue on merge into the default branch: acceptance, required environments,
docs/specs/archive and required review must be satisfied before merge, with no required
deployment/release afterward. Before an authorized merge, re-read the final scope and
Remaining section; a clean code review alone does not establish delivery. Use `Refs #N`
for partial/child work, non-default-branch integration or pending post-merge obligations.
Do not put a closing keyword in those PRs or their commits. The PR description is the
preferred closing reference; a merge message is not required.
When publication is available, open/update a draft PR for continuous deterministic
checks. After implementation, self-verification and final docs assessment, apply
the project's author local review policy (`author_local_review`, omitted means
`disabled`, plus project instructions). `optional` leaves selection to the author;
`required` requires the self-check or an explicit native-tool-unavailable record.
When selected, run the coding agent's native local code review in the issue
worktree on the committed head against its fetched base, report-only, at effort
proportionate to risk. Resolve and record full head/base SHAs. Do not let review
post PR comments, apply fixes or switch the target checkout. Validate substantive
findings, fix valid ones, rerun affected verification and review the resulting
committed head after material fixes; record dropped findings with reasons.
Record covered head/base, effort and substantive findings/disposition in PR
Evidence or branch-only handoff. If no native local review exists, record "none
available" and the agent used. Fetch/launch failures remain pending. Repeat the
selected self-check before later remote review requests after material changes.
This author self-check is not independent review and does not replace PR review.
Resolve known blockers to review and record the canonical PR link. In coordinated
delivery, the lead submits revision-bound readiness evidence to the coordinator,
who marks the canonical PR Ready for Review and updates the linked Issue to
wf:review while preserving unrelated labels. In standalone delivery the authorized
author performs those steps. A draft PR's Issue stays wf:in-progress, and returning
the PR to draft restores that phase through the same authorized role.
Formal independent semantic/code review belongs on the Ready PR, with fixes and
required reruns there. In coordinated delivery, the lead records independent review
evidence for the covered revision before the coordinator accepts integration.
Targeted risk methods remain available during implementation. Pending required environment evidence
remains explicit and can block delivery without blocking a useful review.
A significant multi-PR change has a closing owner; partial PRs neither archive
pending scope nor close the parent. Final archive/current specs accompany delivery.

Remote writes use native tools/gh within authorization. Search open/closed source
identities before creation, reconcile timeouts before retry, preserve human prose
and unrelated labels with read/compare/update. No write access: continue authorized
implementation and leave committed reviewable branch plus exact candidate body and
handoff. Branch-only wf:review is a fallback when PR publication is unavailable;
in coordinated delivery only the coordinator may apply it.
Never invent Issue numbers, publication or remote phase changes.
Handoff: repository, assignment, branch/full SHA, dirty state, plan/spec/docs paths,
passed/failed/pending checks, prerequisites/blockers and exact next action.

Distinguish implemented, locally verified, integration pending, ready for review,
merged and delivered. Only the full contract permits delivered or completed closure.
For a full-delivery Issue, after an authorized or externally observed merge, read
the actual PR and linked Issue. Confirm native completed closure and `wf:done` with
no stale active workflow labels. Preserve unrelated/custom labels. In coordinated
delivery, workers report discrepancies and evidence to the coordinator. Only the
coordinator performs the following completion recovery steps in coordinated mode.
The bundled Issue Action reconciles labels. If the Issue remains open, reassess
full delivery and use native authorized closure only when the contract permits it.
Editing an already merged PR description is not a retroactive closure mechanism.
If labels are stale, inspect Actions and rerun the Issue completion workflow or
dispatch it with the exact Issue
number; Actions GITHUB_TOKEN writes may suppress downstream events. When dispatch or
Actions is unavailable, apply the same bounded label update with native tools. Re-read
actual state after every recovery and report inaccessible completion as pending.
Never merge/release/change protections/delete remote branches/change global settings
without separate authority. Required review authorship/independence is reported honestly.
