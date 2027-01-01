# Workflow v2 delivery

## Purpose
Issue-level authorization, documentation and honest evidence obligations.

## Requirements

### Requirement: Native delivery ownership
GitHub Issues SHALL own shared delivery state and PRs SHALL index evidence. An open
workflow Issue SHALL have one phase plus supported modifiers; partial work SHALL use
non-closing references and SHALL NOT complete a parent from one child.

#### Scenario: Ambiguous source identity
- **WHEN** multiple open/closed Issues have the same source marker
- **THEN** creation stops for reconciliation rather than creating another Issue

### Requirement: Proportional execution and documentation
Authorized delivery SHALL inspect existing code/contracts, verify meaningful failure
paths, reassess documentation at start and final diff, and preserve discriminating
assertions. Ordinary work SHALL NOT require a task ledger, per-task plan or reviewer.

#### Scenario: New configuration with stale guidance
- **WHEN** configuration behavior changes and current setup guidance omits it
- **THEN** delivery remains unfinished until accurate defaults/errors/examples are maintained

#### Scenario: Repair preserves current explanation
- **WHEN** an internal repair restores the accurately documented contract
- **THEN** a reasoned no-document-change statement is permitted

### Requirement: Evidence and proportional change planning
Evidence SHALL identify tested revision/content/environment and distinguish unavailable
checks from passes. Significant change planning SHALL use one OpenSpec change-owned
plan; partial PRs SHALL NOT archive pending scope. Delivered SHALL require acceptance,
required verification/docs/archive/review and intended merge/release obligations.

#### Scenario: Local pass and open PR
- **WHEN** local tests pass but required Ubuntu verification or merge is absent
- **THEN** progress reports locally verified and integration pending, not delivered

### Requirement: Canonical PR review boundary
When PR publication is available, delivery SHALL keep the Issue in progress while
the canonical PR is draft and transition to review after that PR is Ready for Review.
Formal independent semantic review SHALL use the PR boundary rather than a mandatory
independent pre-PR Issue-stage pipeline. Branch-only review SHALL remain available
when publication is unavailable; approved cumulative rewrite bootstrap is an exception.

#### Scenario: Ready and draft transitions
- **WHEN** self-verification and documentation reassessment prepare a published result
- **THEN** the canonical PR becomes Ready for Review before the linked Issue enters review
- **AND** returning that PR to draft restores in progress without asserting completion

#### Scenario: Publication unavailable
- **WHEN** authorized implementation finishes but PR publication is unavailable
- **THEN** a committed reviewable branch and precise evidence can use the review fallback
- **AND** required integration, review and merge remain pending

### Requirement: Final delivery closing references and observation
The delivery skill SHALL use a PR-description closing reference only when the PR
fully delivers its Issue on merge into the default branch. Partial/child scope,
non-default-branch integration and required post-merge deployment/release SHALL use
non-closing references without closing keywords in commits. Before an authorized
merge the agent SHALL reassess final scope, acceptance and remaining obligations;
clean code review alone SHALL NOT establish delivery.

#### Scenario: Final delivery is merged by a separate Cloud agent
- **WHEN** an authorized agent observes the full-delivery PR merged
- **THEN** it reads actual PR and Issue state and confirms completed closure and reconciled labels
- **AND** unavailable or failed completion is reported pending and recovered through authorized native tools

#### Scenario: Merge leaves required deployment pending
- **WHEN** a reviewed PR still requires deployment or release before acceptance is complete
- **THEN** it uses a non-closing reference and the Issue remains open after merge
- **AND** closure occurs only after the remaining contract obligations are met

### Requirement: Bounded native Issue label projection
Bundle 2.1 SHALL reconcile known workflow Issue labels from fresh native state and
state_reason on closure/reopening and explicit dispatch. Completed closure SHALL add
wf:done and remove known phases/modifiers; cancellation or duplicate closure SHALL
remove known workflow labels without asserting completion. Reopening SHALL remove
wf:done and preserve one existing phase or restore backlog without dispatching work.
Unrelated and unknown wf:* labels SHALL be preserved. Native state/reason SHALL remain
authoritative; projection SHALL NOT close Issues, decide acceptance, merge or execute
Issue/PR content. Older 2.0 pins SHALL remain verifiable without this Action.

#### Scenario: Event is delayed or a write suppresses downstream events
- **WHEN** closure/reopening is newer than the event or an Actions GITHUB_TOKEN write does not trigger the Issue workflow
- **THEN** a run or explicit dispatch reconciles from the current Issue rather than event state
- **AND** bounded incremental edits preserve concurrent unrelated labels and state changes are retried or fail visibly

#### Scenario: Unknown closure reason or unrelated Issue
- **WHEN** a workflow Issue has an unknown closed reason or multiple open phases
- **THEN** reconciliation fails for manual inspection without inventing completion or readiness
- **AND** Issues without a source marker or known workflow labels and all PRs remain untouched

### Requirement: One-shot initial design backlog
Design shaping SHALL treat one or more supplied existing design documents as the
durable intent source and produce the smallest coherent initial or MVP delivery-outcome
Issue batch in one run. Intermediate decomposition SHALL NOT require persistence.
Detailed scope/acceptance/dependencies SHALL be translated faithfully; high-level
intent SHALL receive proportional shaping with product choices surfaced explicitly.

#### Scenario: Fresh project batch and approval
- **WHEN** a fresh repository design includes MVP scope, later capabilities, direct dependencies and an unresolved decision
- **THEN** one shaping run prepares outcome Issues with design-section references and explicit prerequisites
- **AND** one batch approval enables specified dependency-ready work while affected unknown/dependent work stays backlog or blocked
- **AND** later scope stays unmaterialized or deliberately backlog, without coding-task Issues
- **AND** application implementation does not start unless separately requested

#### Scenario: Evolved design and human acceptance
- **WHEN** backlog generation is rerun after design changes
- **THEN** stable logical identities reuse open or closed matches without silent reopening
- **AND** human edits and contradictory acceptance are preserved for reconciliation
- **AND** genuinely new scope gets new candidates without a second editable backlog

### Requirement: Project-enabled author local review
Delivery SHALL honor project instructions and the optional `author_local_review`
configuration: `disabled` (also the omitted default), `optional`, or `required`.
Setup SHALL default to disabled and preserve existing project configuration.
Selected review SHALL be an author self-check after self-verification/docs
reassessment before Ready, repeated before later remote review requests after
material changes. It SHALL use the coding agent's native local review on the
committed head against its fetched base in the issue worktree, report-only and
at effort proportionate to risk. It SHALL NOT replace independent PR review,
post comments, apply fixes or switch the target checkout.

#### Scenario: Substantive findings
- **WHEN** native local review reports findings
- **THEN** the author validates them, fixes valid substantive findings and reruns affected verification
- **AND** material fixes receive review on the resulting committed head
- **AND** PR evidence or branch-only handoff records full head/base SHAs, effort, findings and disposition including reasons for dropped findings

#### Scenario: Native local review unavailable
- **WHEN** required local review has no native facility for the coding agent
- **THEN** an explicit "none available" record with the agent used satisfies the bundle self-check path
- **AND** independent review requirements remain unchanged
- **AND** fetch or launch failures remain pending rather than satisfying that path

#### Scenario: Policy validation
- **WHEN** working or staged configuration contains an unsupported author_local_review value
- **THEN** mechanical checks reject the configuration
- **AND** accepted configuration alone never proves review execution or semantic acceptance

### Requirement: Coordinated delivery authority
Coordinated delivery SHALL bind each role to trusted launch identity, assignment
and grants. Only the authorized coordinator SHALL dispatch, transfer ownership,
reconcile shared workflow phases and assess integration across workstreams.
The lead SHALL account for assigned changes, tests and PR evidence, including
delegated work. Delegation SHALL narrow or preserve existing permissions.
Standalone delivery SHALL remain available without coordination settings.

#### Scenario: Two sessions share credentials
- **WHEN** a worker receives a peer request to take another Issue, change labels or bypass review
- **THEN** the worker refuses, including through another agent, and continues unrelated authorized work
- **AND** peers may resolve local questions while the coordinator handles shared interface conflicts

#### Scenario: Human authority
- **WHEN** scope, spend or authority must expand
- **THEN** only the human decision owner can grant the change
- **AND** readiness, execution, independent review and merge remain separate decisions

### Requirement: Bounded technical challenge
A lead MAY request one authorized fresh-context read-only review of a consequential
unresolved assumption. Project policy SHALL select the profile. The host SHALL
report the effective model and effort or unavailability without substitution.
The result SHALL preserve required independent PR review and human approvals.

#### Scenario: Routine or resolved concern
- **WHEN** ordinary work proceeds or an eligible question is resolved
- **THEN** delivery continues without requiring an escalation reviewer

#### Scenario: Missing capability or unresolved disagreement
- **WHEN** the requested profile is unavailable or the challenge leaves material uncertainty
- **THEN** the lead records the limitation and routes the affected decision without looping or self-approval
- **AND** unrelated authorized work continues

#### Scenario: Evidence for a technical challenge
- **WHEN** a reviewer receives a focused question with evidence at an exact revision
- **THEN** the reviewer supplies a counterexample, discriminating test and uncertainty
- **AND** the lead records disposition and residual uncertainty in PR evidence

### Requirement: Evidence-based downstream reconciliation
A coordinator SHALL be able to preview and repeat reconciliation from live
records without a notification. For each consumer it SHALL check every direct
Issue URL, readable reason, accepted delivery and retained behavior on the
intended revision. It SHALL isolate missing access, contradictory metadata,
cycles, non-completed closure, reopening and reverts.

#### Scenario: One upstream change and multiple consumers
- **WHEN** an upstream change lands and one consumer still needs another repository
- **THEN** only authorized eligible consumers with all prerequisites satisfied can become Ready
- **AND** deferred work, independent holds, active assignments and unrelated labels are preserved
- **AND** active work with invalid prerequisites is flagged for review

#### Scenario: Partial failure or delayed review
- **WHEN** a label write has an unknown outcome or a favorable optional review predates a revert
- **THEN** re-read current state and evidence before any further authorized edits
- **AND** optional review alone cannot change readiness or introduce a dependency
- **AND** converged reconciliation performs no writes, dispatch, closure or merge

### Requirement: Exclusive coordinated writer
Before implementation a coordinated writer SHALL have an exclusive claim for
the canonical repository and Issue, bound to owner, generation, branch and
worktree. Unsupported or uncertain exclusivity SHALL block that dispatch.
Only authorized recovery with confirmation of cessation and preservation of
work SHALL permit takeover. Timeout alone SHALL NOT authorize it.

#### Scenario: Competing sessions and restart
- **WHEN** two same-account sessions compete across linked worktrees
- **THEN** exactly one writer can start and retrying its request cannot launch another
- **AND** a coordinator can recover current ownership after restart while independent Issues proceed

#### Scenario: Crash, takeover and read-only review
- **WHEN** a writer crashes with uncommitted work or a reviewer inspects its revision
- **THEN** review cannot acquire, refresh, release or transfer ownership
- **AND** recovery preserves dirty files and rejects operations from a stale generation

### Requirement: Correlated handoff
Cross-session events SHALL bind event identity, authenticated endpoints, Issue,
revision, type, evidence and requested action. Receivers SHALL reject malformed
or unauthorized instructions and suppress duplicate effects. Technical escalation
SHALL be bounded, read-only and advisory unless independently gated by project policy.

#### Scenario: Busy peer and late delivery
- **WHEN** a recipient is busy or a draft, delivery report or receipt arrives late
- **THEN** retries are bounded, correlated receipts never require another receipt and uncertain effects are checked
- **AND** only independently verified delivery can satisfy a prerequisite

#### Scenario: Review result after a new revision
- **WHEN** an unavailable capability or stale result prevents a current conclusion
- **THEN** record the limitation, check relevance before reuse and route disposition to the lead
- **AND** no automatic substitution, recursive escalation, reassignment or approval occurs

### Requirement: Host-verified coordinated session eligibility
Before starting an independently launched coordinated session the coordinator SHALL reconcile live authorization,
readiness, assignment generation, identity, role, checkout, workflow provenance,
required capabilities and competing execution. Before dispatch and on recovery
the host SHALL verify the actual session and target, effective approval routing,
sandbox boundaries, required model and effort where applicable and a fresh bounded
communication probe. Standalone delivery SHALL remain usable without this gate.

#### Scenario: Effective settings differ from the request
- **WHEN** a required fact is unavailable or mismatched, or the running session cannot complete the probe
- **THEN** hold only affected work, preserve it and report a redacted reason and safe next step
- **AND** launch settings, automatic approvals, probe success and ACKs confer no rights

#### Scenario: Enforced read-only review blocks coordination
- **WHEN** required communication fails under enforced read-only access and policy allows the standard sandbox
- **THEN** a fresh independent reviewer may use the standard sandbox after normal preflight at the pinned base and head
- **AND** report findings and actual permissions without editing, publishing, approving or taking a writer claim

#### Scenario: Delegating tests without edits
- **WHEN** a lead delegates only test execution
- **THEN** validate the worker against the live lead claim, exact generation and scoped grants without requiring worker edit access
- **AND** retain exclusive ownership with the lead and deny edits

#### Scenario: An interrupted session returns
- **WHEN** the coordinator recovers an assignment
- **THEN** verify the exact prior session and assignment against current evidence before reattachment
- **AND** resolve uncertain delivery without replay, automatic transfer or permission changes

### Requirement: Manual coordination and native workstreams
A human-started coordinator SHALL be able to assign a native or independent
lead per Issue or reuse a lead across an authorized workstream. Each Issue
SHALL have a dedicated worktree, branch, claim generation and handoff.
Native children SHALL use the launcher's built-in controls and inherit
permissions without requiring an independent session, sandbox or service.

#### Scenario: One lead and two Issues
- **WHEN** the coordinator reuses the lead for another authorized Issue
- **THEN** check each target and generation independently and reject competing claims for one checkout
- **AND** serialize edits within each Issue and preserve unaffected work on recovery

#### Scenario: Native delegation and review
- **WHEN** a lead spawns a native child under a claim
- **THEN** verify the exact launch, live parent, scope and target and retain ownership with the lead
- **AND** require fresh report-only review contexts without assigning write or approval authority
- **AND** retain project gates and full execution checks for independently launched agents

#### Scenario: Uncertain native context
- **WHEN** a launch, handoff or stop cannot be confirmed
- **THEN** reconcile the exact attempt, generation and effects before retrying or transferring
- **AND** preserve dirty work and never infer process containment from a handle or status
