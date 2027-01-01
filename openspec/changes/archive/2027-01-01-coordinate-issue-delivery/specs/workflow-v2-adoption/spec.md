## ADDED Requirements

### Requirement: Pinned coordination assets
From bundle 2.2 the managed inventory SHALL require the reconciliation, claim
and handoff guides and runtime modules. Existing 2.0 and 2.1 pins SHALL remain
verifiable without these assets. An explicit update SHALL preserve project
configuration, instructions outside managed blocks and host selection.

#### Scenario: Upgrade or incomplete installation
- **WHEN** a previous consumer adopts a new exact pin
- **THEN** setup includes the new assets and reports user-owned collisions before writing
- **AND** a missing required inventory entry cannot pass verification
- **AND** a clean clone can materialize missing ignored modules from the selected pin
