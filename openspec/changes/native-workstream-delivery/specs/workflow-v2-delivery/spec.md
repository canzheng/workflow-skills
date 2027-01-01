## MODIFIED Requirements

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

#### Scenario: An interrupted session returns
- **WHEN** the coordinator recovers an assignment
- **THEN** verify the exact prior session and assignment against current evidence before reattachment
- **AND** resolve uncertain delivery without replay, automatic transfer or permission changes

## ADDED Requirements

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
