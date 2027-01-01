## ADDED Requirements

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
