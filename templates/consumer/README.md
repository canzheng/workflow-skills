# Workflow documentation

Read [the contract](contract.md), [development](development.md) and
[operations](operations.md). This repository's own design, current specs and
architecture remain user-owned. GitHub owns delivery records; historical
planning directories cannot activate obsolete wrappers.

For a new project, supply the existing design and say "Create the initial backlog
from this design" or "Create the MVP backlog from the current design". The design
skill prepares the whole selected release as one coherent Issue batch, with design
section links and explicit dependencies. Approve the batch once to make eligible
work Ready; readiness approval alone never starts implementation. Ask to execute
separately. Keep later scope and unresolved choices bounded; no per-capability calls,
engineering-task Issue explosion or duplicate backlog document is required.

Project policy/config, CI/templates, docs/specs, project skills and the
exact dependency manifest are tracked. Shared workflow skills and Python runtime are ignored repo-local
dependencies in three skill directories per selected skill host (.agents/skills for
Codex, .claude/skills for Claude Code) and .agents/tools/workflow. Fresh clones
fetch the manifest pin and run its source-owned initializer before invoking
.agents/tools/workflow/workflow.py; neither main/latest nor global tools supply it. Bootstrap the full source pin before
Codex or Claude Code starts on Ubuntu; never fetch main/latest implicitly. Repeat matching bootstrap
is offline/no-op and preserves project files/index. See [operations](operations.md)
for adoption, migration, safe bootstrap and optional explicit global installation.
The workstation/environment is not a hidden workflow version source.

Full-delivery PRs use `Closes #N`; partial work or post-merge obligations use `Refs #N`.
Bundle 2.1 includes Issue completion label reconciliation. See
[activation and recovery](operations.md#issue-completion-and-reopening), including
agent merges and explicit reconciliation when Actions events do not fire.

## Optional coordinated delivery

The user can start one coordinator and authorize it to launch a native lead
per Issue or reuse a lead for a workstream of related Issues. Each Issue has
its own Git worktree, branch and exclusive claim. A workstream lead can reuse
its session and sandbox across Issues. The coordinator binds each assignment
and retains authority over dispatch, transfers, shared phases and integration.
Standalone delivery remains the default. See the
[authority matrix](contract.md#coordinated-delivery).

For example, tell the coordinator to deliver Issues 12 and 18 as one workstream
with one native lead. Put each Issue in its own worktree and branch. If 18
depends on 12 landing, start 12 and recheck 18 when 12 lands. The coordinator
can then dispatch 18 to the same lead once it verifies readiness and binds
that lead to 18's claim. A delegated test worker gets only its assigned tests
under the relevant Issue's claim. Review and merge still follow project policy.

See [launch and review policy](development.md#launch-and-review-policy) and
[recovery](operations.md#coordination-and-recovery).

- [Reconcile dependencies](reconciliation.md) on demand or after a missed event.
- [Claim and recover an assignment](claims.md) on one registered host.
- [Exchange evidence](agent-handoff.md) through the available host transport.
