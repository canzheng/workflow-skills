## ADDED Requirements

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
