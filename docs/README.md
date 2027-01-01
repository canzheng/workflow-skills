# Documentation index

- [Delivery contract](workflow/contract.md): current repository responsibilities.
- [Approved design](v2/v2-design.md), [capabilities](v2/v2-capability-map.md),
  [feature acceptance](v2/v2-feature-list.md): approved target, not completion claims.
- [Migration baseline](migration-v1-v2.md): history and instruction cutover.
- [Archived rewrite change](../openspec/changes/archive/2026-10-05-workflow-v2-rewrite/proposal.md):
  completed implementation and premerge acceptance record; its tasks retain the
  revision-bound bootstrap evidence.

Current documentation describes implemented branch behavior. Target behavior is
explicitly labeled; v1-only histories are
reachable through the recorded baseline in Git, not copied into the source head.

- [Development](development.md): portable setup and offline verification.
- [Operations](operations.md): bounded setup, conflicts and recovery.
- [GitHub records](workflow/github.md): phases, identity and bounded writes.
- [Specifications](workflow/openspec.md): pinned validation, single-plan and archive ownership.
- [Skill usage](workflow/usage.md) and [evaluation evidence](validation/skill-evaluations.md).
- [Handoff and evidence](workflow/handoff.md): exact targets and same-content continuation.
- [Optional review continuation design](workflow/review-continuation.md): proposed host wake-ups, completion evidence and authorization boundary; not an enabled monitor.
- [Current architecture](architecture.md) and [checks/enforcement](workflow/checks.md).

- [Acceptance evidence and continuation](validation/v2-acceptance.md): tested revisions,
  feature/scenario results and remaining host/administrative gates.
- [v2 release/migration notes](release-notes-v2.md): candidate behavior and adoption.
- [Validated external review findings](validation/reviewer-findings.md): evidence and
  targeted consumer-CI/PR-boundary adjustments.
- [Real F14 consumer pilot](validation/f14-consumer-pilot.md): actual backlog, Ready PR,
  Actions negatives, review fixes, Ubuntu proof and remaining authorization gates.

- [Ubuntu workstation handoff](validation/ubuntu-workstation-handoff.md): required first-release setup, repository-root launch and fresh-session acceptance.
- [Historical Cloud handoff](validation/cloud-bootstrap-handoff.md): deferred setup/discovery experiment; not an F14 release gate.
- [Published Cloud run evidence](validation/f14-published-cloud-run.md): revision mismatch, successful recovery, discovery limits and next preparation diagnosis.

- [Ubuntu workstation session evidence](validation/ubuntu-workstation-session.md): actual initial discovery/use, index proof, backlog reconciliation and reviewed runtime repair.

- [Wider local boundary review](validation/wider-boundary-review.md): reproduced malformed native-input/URL defects, shared preflight repairs and retained concurrency controls.

## Coordinated delivery

- [Manual coordination and native delegation](workflow/contract.md#manual-coordination-and-native-delegation) covers dedicated Issue worktrees, shared leads and inherited permissions.
- [Manual dependency reconciliation](workflow/reconciliation.md) covers evidence, preview and partial writes.
- [Exclusive Issue claims](workflow/claims.md) covers host registration, ownership, takeover and restart.
- [Agent handoffs](workflow/agent-handoff.md) covers event types, acknowledgements, advisory review and replay.
