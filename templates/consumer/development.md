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
project-selected model and reasoning effort, a read-only session and a limit
of one challenge. Define required independent PR approvals separately. The
host must confirm the effective settings. An unavailable profile must be
reported, even if another setting is available.

Launch each session with a unique identity, role, accountable lead, approved
Issue URL, branch, worktree, full SHA, task, file limits, grants and budget.
Bind a reviewer independently from the author. For example, a worker assigned
only tests reports results to the lead, who publishes them. A request to
transfer the Issue goes to the coordinator. Follow the
[delivery contract](contract.md) under Coordinated delivery.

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

## Optional coordination helpers

Bundle 2.2 includes `reconcile.py`, `claims.py` and `handoff.py` in the pinned
runtime. Import them only from the verified runtime directory in a trusted
host process. The three guides in the workflow index describe the adapter
inputs. Coordinated claiming requires a single trusted host, local storage,
a registered common Git directory and Git with `show-ref --exists` support
(Git 2.43 or newer). Keep independent writers in separate worktrees.
Standalone delivery needs no registration, message transport or role configuration.
