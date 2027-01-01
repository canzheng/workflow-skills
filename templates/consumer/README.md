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

Use the [authority matrix](contract.md#coordinated-delivery) for multiple
sessions. For example, the user names one coordinator, who assigns Issue 12 to
a lead on its own branch and worktree. A test worker sharing the same login
gets only the test task. It reports a failing interface example directly to
the lead. The coordinator resolves effects on Issue 18 before changing shared
phases. Neither a passing test nor a request from a peer assigns Issue 18.
See [launch and review policy](development.md#launch-and-review-policy) and
[recovery](operations.md#coordination-and-recovery).

For example, when Issue 12 lands, the coordinator checks both 18 and 19.
If 18 also needs an unmerged upstream fix, it stays blocked. An approved 19
with no outstanding requirements can become Ready. Starting it still requires
execution authority and an exclusive writer. A reviewer can inspect 19's
pinned revision without taking ownership.

- [Reconcile dependencies](reconciliation.md) on demand or after a missed event.
- [Claim and recover an assignment](claims.md) on one registered host.
- [Exchange evidence](agent-handoff.md) through the available host transport.
