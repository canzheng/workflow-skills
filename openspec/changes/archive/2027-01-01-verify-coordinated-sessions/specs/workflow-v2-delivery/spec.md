## ADDED Requirements

### Requirement: Host-verified coordinated session eligibility
Before starting a coordinated session the coordinator SHALL reconcile live authorization,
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
