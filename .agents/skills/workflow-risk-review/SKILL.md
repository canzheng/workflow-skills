---
name: workflow-risk-review
description: Review material numerical, migration, permission, filesystem, remote-write or producer/consumer risks with specific proof and contract preservation. Select relevant methods only; ordinary low-risk work needs no separate review ceremony.
---

Resolve documentation from the selected repository's .workflow/config.json
(contract/docs_index), never from the global skills directory. Authored Markdown
links below describe the repo-local layout; a global installation uses the same
project documents in the selected repository. Preserve host instructions.

Read [the contract](../../../docs/workflow/contract.md) and only the pertinent
sections of [risk methods](references/methods.md). Inputs: approved acceptance,
actual diff, implementation/consumer paths, existing evidence and relevant lessons.

Identify the concrete behavior at risk and what a plausible wrong implementation
would do. Require proof that distinguishes it: independent arithmetic/units,
producer-to-consumer execution, denied authorization, missing/ambiguous target,
interrupted apply/rollback, retry after unknown remote outcome, or human-edit race.
Existing fixtures are not automatically strong; inspect expectations and negative
controls. Parsed/emitted metadata without a real downstream consumer is incomplete.
An absent resource must not choose an unrelated current directory.

Compare repair diff with original contract, assertions, inputs and expected values.
Narrowing cases, accepting broken output or disabling failing checks requires an
explicit approved behavior change; never silently accept test weakening as a fix.
Select only relevant review methods. The author can apply these methods; independence
is required only by an actual task/project rule. Do not invent another reviewer.

Report concrete findings with contract/risk, file/behavior, missing proof and exact
remediation. Identify passed/failed/pending checks and residual uncertainty. Separate
fixture-only proof from live integrations and record author/independence honestly.

For native delegation, check the original launcher, child handle, attempt,
Issue worktree, generation, current grants and actual effects. Challenge
the same lead operating in two worktrees and a late report after reacquisition.
Launch native reviewers with a fresh context and a report-only brief. They
inherit tool permissions. Do not claim enforced isolation, make changes,
post a review or approve work through this role.

For independent review, pin the full base and head in a fresh context.
If enforced read-only access blocks coordination and policy permits, use
the standard sandbox with report-only authority. Report actual sandbox,
write and publication permissions and approval limits. Never edit, publish,
approve or claim work. Keep the independent session checks.

For independently launched agents and their recovery, test the
[execution preflight](../../../docs/workflow/contract.md#execution-preflight)
with correct launch arguments but different effective settings. Repeat with
a delayed response to an old probe, a newly blocked route inside the session
and a revoked grant. Verify that no action or replay follows a failed check.

## Optional independent reasoning review

An authorized [coordinated delivery](../../../docs/workflow/contract.md#coordinated-delivery)
lead or standalone author may request one bounded, fresh-context, read-only
review of a consequential unresolved assumption within existing authorization.
Ordinary work and concerns already resolved by evidence follow the usual review
process. The author supplies the precise question, assumptions, full revision,
evidence and limits. An independent reviewer challenges the assumption with a
counterexample and a test that would distinguish the competing conclusions. The
review grants no permission to edit, dispatch implementation, mutate phases or
approve integration.

Project policy may map a review profile to an explicit model and reasoning effort.
The host reports the effective profile or its unavailability. Record unavailability
in PR evidence and avoid silently substituting a profile. Issue annotations do not
authorize a review, its cost or any expansion of authority.

The lead or standalone author records reviewer identity, disposition and residual
uncertainty in PR evidence. Escalate unresolved high-impact disagreements to the
coordinator or, for standalone work, to the user. Refer requests for additional
authority, scope or spend to the user. Keep the affected decision pending while
unrelated authorized work continues. Avoid repeated escalation or self-approval.
Required independent PR review and human approvals still apply.

Follow the [handoff contract](../../../docs/workflow/agent-handoff.md) for
ESCALATION_REQUEST and ESCALATION_RESULT. Check the exact reviewed revision
and distinguish observed evidence from a proposed test. A late result requires
an explicit relevance check. Verify any reported prerequisite failure on the
current target. A reviewer has no [writer claim](../../../docs/workflow/claims.md)
and cannot acquire, refresh, release or transfer one through review. A timeout
changes neither ownership nor phase.
