# Workflow development

Installer mutations require Linux renameat2 and inotify directory creation
observation. Unsupported atomic operations or lost observation fail closed; see
operations for retained recovery copies and same-filesystem storage requirements.

Python >=3.10 and Git run the installed utilities without Conda or global skills.
Run `python3 .agents/tools/workflow/workflow.py check --repo .` for bundle/config/link
checks, and the application verification commands declared in .workflow/config.json.
The generated default checks only the workflow bundle; add real application test
commands before accepting application delivery. Arguments are arrays, never shell
strings. Node/OpenSpec are optional until a relevant spec check is required.

Setup also installs workflow-v2-verify.yml and workflow-v2-pr-metadata.yml under
.github/workflows/. Verification runs on push/PR head changes, bootstraps the pinned shared skills, then uses the declared
local argv commands and mechanical checks. Python 3.12 runs workflow utilities;
project runtimes/dependency preparation belong in reviewed application commands
(e.g. a repository script invoked by an argv array), or an explicitly reviewed
workflow customization. Missing prerequisites fail rather than selecting another
runtime. Default config proves only workflow integrity, not application acceptance.
Required integration commands are run separately in their intended environment;
they are not assumed safe for the generic Ubuntu job.

Trusted-base PR metadata runs on body/head changes with read-only permissions and
never executes head code or config commands. It becomes active only after adoption
onto the base branch. Setup installs files but does not enable Actions, change rulesets
or configure branch protection. An authorized administrator must observe check
contexts and require v2 verification/v2 PR contract where appropriate, then read back
settings and observe blocking. Merge protection and skill discovery remain separate
acceptance. Existing workflow name collisions are conflicts; modified owned workflows
are preserved on update/uninstall. Bundle 2.1 also installs
workflow-v2-issue-completion.yml for bounded Issue label reconciliation after native closure/reopening. It requests issues:write, executes
no checkout/head code and never closes Issues or decides delivery. See operations
for default-branch activation, event suppression and explicit recovery.

## Ubuntu preparation

Commit project policy/config/CI/docs/project skills and schema-5 provenance.
The three shared skill directories/references and .agents/tools/workflow runtime
are ignored, not committed. Fresh clones fetch the manifest pin and run its
source-owned environment-setup.sh before using the installed CLI. Bootstrap their
exact source pin before starting Codex from the repository root:

```sh
python3 .agents/tools/workflow/workflow.py bootstrap --repo . --apply --json
python3 .agents/tools/workflow/workflow.py check --repo . --run-local --json
python3 .agents/tools/workflow/workflow.py doctor --repo . --json
```

Fresh clones require source read access for missing dependency bytes; complete reruns
are offline/no-op and preserve project files/index. Consumer CI bootstraps that same
pin before verification. Modified dependencies fail without overwrite. See
[operations](operations.md) for explicit migration, conflicts and optional global
shared-skills-only installation. Capture initial native catalog separately from
actual use; files/hash checks do not prove either. Required Ubuntu discovery/use and
GitHub enforcement remain separate acceptance. Cloud discovery is deferred for this
first release; no published Cloud environment is needed for workstation use.

## Author local review policy

Project-owned `.workflow/config.json` may set `"author_local_review": "optional"`
or `"author_local_review": "required"`. New setup uses `"disabled"`; omission in
existing configurations has the same default. Updates preserve project settings.
Project instructions may also enable this self-check. Required means run the
agent's native report-only local review, or record "none available" if it has no
such facility; it does not require installing another agent. Failed fetches or
review launches remain pending. See the delivery contract for timing, exact
head/base evidence, findings and reruns. `check` validates the policy value in
working and staged configuration; it does not prove a local review took place.

The outcome is agent-neutral. Codex can use `codex review --base <base>` or its
TUI `/review`; these are commands, not workflow skills. Claude Code may use its
native `code-review` skill only in a mode that reports locally without posting
comments, applying fixes or changing the issue checkout. Verify the selected
tool's behavior and availability in the issue worktree before running it. Other
agents without native local review use the explicit unavailability record.

## Launch and review policy

Solo delivery requires no changes. For coordinated work, keep local policy in
project instructions outside the managed block. For example, specify that a
contract review uses the project profile `interface-review`, with an explicit
project-selected model and reasoning effort, a report-only brief and a limit
of one challenge. Define required independent PR approvals separately. The
host must confirm the effective settings. An unavailable profile must be
reported, even if another setting is available.

### Native child agents

The coordinator can use the runtime's built-in launcher and parent controls to
start one lead per Issue or reuse a lead across a workstream. Before dispatching
an Issue, check its readiness, grants, pinned workflow provenance and competing
execution. Give the Issue its own Git worktree and branch under the registered
common Git directory. Start a new native lead without actionable work. Bind
the returned handle to the coordinator, role and exact Issue assignment,
including the worktree, branch, full HEAD, grants and budget. The coordinator
explicitly binds that handle as the claim owner and uses the winning Issue
claim's generation before sending work. For a reused lead, establish and
verify a separate binding and claim for each Issue in the same session. A
lead can hold multiple claims in separate worktrees. Each mutation uses one
current Issue binding and generation.

The launcher supplies the child handle and whatever status and controls the
runtime exposes. The coordinator or authorized launcher checks the actual
checkout from the child's execution context. Verify the inherited working
directory and the paths of commands and file operations against the assigned
worktree. Use an explicit working directory or worktree paths when the
launcher starts the child elsewhere. For example, with `ISSUE_WORKTREE` set
to the assigned root, compare the resulting root, branch and full HEAD with
the assignment.

```sh
git -C "$ISSUE_WORKTREE" rev-parse --show-toplevel
git -C "$ISSUE_WORKTREE" branch --show-current
git -C "$ISSUE_WORKTREE" rev-parse HEAD
```

Record only observed controls and settings. Native children use the parent's
launch and handoff controls without a separate session preflight or channel
probe. A child handle establishes which launch the parent controls. It cannot
prove an effective model, a sandbox boundary, approval routing or process
termination. If a project gate requires evidence the runtime cannot supply,
hold the affected operation. The native path uses the existing claim procedure
and requires no separate launch service or supervisor. See
the exclusive Issue claims guide in the workflow index.

An authorized lead can launch a native worker for a narrow subtask with the
same Issue and claim generation. Verify the live authorization and intended
target before launch, bind the returned handle to that lead and task, and have
the child check the actual paths and assignment before edits. Serialize edits
within each claim. Workers on separate Issues can run in parallel with separate
worktrees and explicit bindings. If the available controls cannot reliably
target the Issue or track its children in parallel, serialize work or hold
the affected assignment.

Launch a native reviewer in a fresh context with the exact review target and
a report-only assignment. Require independent review when project policy
calls for it, and keep review and approval gates separate. The reviewer
inherits the tool and sandbox permissions the runtime supplies. Report-only
limits are instructions to the reviewer, including no edits, publication or
approval. Enforced read-only access requires an observed runtime restriction.

### Independently launched sessions

Before starting an independent coordinated session, the host reconciles the
unique session identity, role, accountable lead, current authorization and assignment
generation, canonical repository and Issue, branch, worktree, full revision,
workflow provenance, file limits, grants and budget. Check readiness,
required host capabilities and competing execution through the existing
coordinator and claim procedures. Start the session without its assignment
payload and dispatch only after the host verifies the running context.
Follow the [delivery contract](contract.md) under Coordinated delivery.

#### Example independent profiles

| Profile | Requested scope | Required live evidence before dispatch |
| --- | --- | --- |
| Scoped writer | A worker may edit assigned test files and run the approved tests under the lead's current writer claim. It sends evidence to the lead. | The running worker has the assigned identity, role and exact checkout. The current writer claim and delegated scope match. Inspect the sandbox's write and command restrictions for the task and confirm that any required approvals reach the designated approver. Check the effective model and reasoning effort when project policy requires them. |
| Report-only reviewer | A fresh independent context inspects the pinned Ready PR base and head. No edits, publication, approvals or writer claim. | Confirm independence, access to the pinned evidence, the actual sandbox and approval route, and any required model and effort. Report findings and effective permissions to the coordinator. |

If enforced read-only access blocks coordination, use the standard sandbox
where project policy permits. Select it explicitly for the fresh assignment
and verify it against the live session. Keep the grant limited to `review`
(or `challenge` for an escalation). For example, report "Standard sandbox,
checkout writes available, publication requires approval. Report only.
No changes or publication." Adapt the report to observed permissions.

For a worker that only runs approved tests, delegate `test` alone and pass
the same frozen grant set to `require_worker`. Check the lead's current
claim and generation before running tests. Editing test files requires
a separate edit grant.

For either profile, run a bounded communication check from the actual runtime
under the assignment's approved sandbox and approval policy. Use the intended
route and authenticated endpoints for each required direction. Exchange a
harmless test message with a correlated receipt, within a fixed deadline and
attempt limit. Use fixture content and avoid Issue or PR writes. A launcher
success or an idle status leaves the route unverified. A pending approval or
missing receipt leaves the affected direction unverified.

Compare requested settings with host-observed settings and record unavailable
or mismatched required values explicitly. Hold dispatch until all required
facts match. A confirmed preflight and a communication receipt carry evidence
only. Implementation, scope, merge and spending authority come from the
trusted assignment and applicable project approvals.

### Optional host adapter helpers

For all host imports, start a fresh `python3 -I -B` process at the verified
consumer root. Before importing runtime modules, use `import sys` and
`sys.path.insert(0, ".agents/tools/workflow")`. Isolation avoids project module
collisions and `-B` prevents unowned bytecode. If a previous import created a
cache, inspect and preserve unexpected files outside the managed directory
before rechecking the installation. Never add them to the manifest.

Hosts may import the installed runtime's `records` module for a read-only check.
Build `Assignment(session, role, repository, issue, branch, worktree, revision,
grants)` from trusted launch data with a positive Issue number, full commit
SHA and a frozen set of granted actions. Pass the live session and the same
target fields as keywords to `permits(assignment, action, ...)`. For a verified
lead with `delegate`, use `delegate(lead, session=child_id, grants=allowed)` to
narrow the same assignment. Never construct a child from role defaults.
The host must separately verify identity, currency, file limits, independence,
exclusive access and project gates. The helper cannot enforce credentials.

| Role key | Possible actions within grants |
| --- | --- |
| coordinator | dispatch, transfer, phase, integrate |
| lead | edit, test, evidence, delegate, escalate |
| worker | edit, test, evidence |
| reviewer | review |
| escalation-reviewer | challenge |
| standalone | edit, test, evidence, phase, escalate |

After checking escalation authority, call `review_route` with keyword flags
`consequential`, `unresolved`, `attempted` and the `requested` and `effective`
(model, effort) tuples or None. The result is `ordinary` for routine or resolved
work, `request` for an eligible first challenge with a matching profile,
`unavailable` for a missing or mismatched profile, or `refer` for a remaining
disagreement after an attempt. Nothing is launched or approved by these checks.

#### Optional execution check in records.py

Use the import precautions above. The host constructs two
`Execution(assignment, generation, workflow_revision, approval_route, sandbox,
channel, capabilities, profile)` values. Take the expected binding from the
authorized assignment (the exact prior binding on recovery). Build the observed
one independently from live host and checkout evidence. Use an opaque assignment
generation bound to the current claim for writers, the full workflow source SHA,
policy identifiers for the effective approval path, sandbox boundaries and route,
a frozen set of capabilities, and a (model, effort) tuple. Use an expected
profile of `None` only if policy requires no pair. Escalation reviewers always
require a pair. Use `None` for unavailable
observations. Verify actual restrictions behind identifiers before comparing.

Call `preflight(expected, observed, ...)` with these keyword arguments.

- `action` names the operation to check against the live assignment.
  `authorized` needs current dispatch and task authorization, including parent
  grants and any separate review requirements. `ready` needs live reconciliation
  for that operation. `ownership_verified` needs the applicable writer or
  report-only reviewer checks and no conflicting execution. `provenance_verified` needs
  verified managed assets against the approved pin. Supply true only for
  independently established facts.
- Generate a unique `attempt` per check. Bind it to both endpoints, the exact
  target and the deadline. Pass `probe=Probe(attempt, session, generation,
  channel, status, timely)` from actual observations, with status `confirmed`
  and `timely=True` only after a matching exchange within budget. Check every
  required route and hold the assignment if any check fails.
- Use `recovery=False` and `delivery="unsent"` only for a verified first
  dispatch. Use `recovery=True` and `delivery="confirmed"` only for the
  confirmed existing assignment with no unresolved effects. Otherwise report
  the actual state, for example `busy` or `uncertain`.

The result contains `outcome`, `reason` and `next_action`. Treat `eligible`
as a check for first dispatch and `reattach` as recovery without sending work.
A `hold` affects only this assignment. The helper never performs a probe or
grants rights. Use it for independently launched sessions. The host verifies
currency and serializes the final check with any authorized action.

## Optional coordination helpers

Bundle 2.2 includes `reconcile.py`, `claims.py` and `handoff.py` in the pinned
runtime. Import them only from the verified runtime directory in a trusted
host process. The three guides in the workflow index describe the adapter
inputs. Coordinated claiming requires a single trusted host, local storage,
a registered common Git directory and Git with `show-ref --exists` support
(Git 2.43 or newer). Keep each Issue in its own worktree and branch.
Standalone delivery needs no registration, message transport or role configuration.
