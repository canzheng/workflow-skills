# Operations

To change author local review policy, edit project-owned `.workflow/config.json`
`author_local_review` to `disabled`, `optional`, or `required`; run `check`, then
review/commit the policy. Setup updates preserve the value. Adopt an exact source
pin supporting this policy through normal setup preview/apply before enabling it
on older consumers. See development guidance and the contract for the agent-neutral
self-check and explicit unavailable-tool path; `check` does not execute review.

## One-time adoption and explicit updates

Use the source checkout at an exact full commit, explicit consumer Git root and
owner/name. Preview before apply:

```sh
python3 /pinned/source/tools/workflow/workflow.py setup --source /pinned/source --revision FULL_40_CHAR_SHA --target /absolute/consumer --repository owner/repo --json
```

Repeat with `--apply` for authorized adoption/update. Setup installs tracked project
policy/config/docs/CI/templates and materializes shared skills plus the Python
runtime as ignored dependencies. Schema-5 .workflow/install-manifest.json tracks
the full source commit, credential-free URL, asset hashes and owned ignore-block hash.
It is provenance, not task state. For the default Codex host only these anchored
root rules are added:

```gitignore
# workflow-v2-dependency:start
/.agents/skills/workflow-design-to-backlog/
/.agents/skills/workflow-deliver-issue/
/.agents/skills/workflow-risk-review/
/.agents/tools/workflow/
# workflow-v2-dependency:end
```

### Skill hosts

Add `--host codex|claude|both` to choose where the shared skills are installed.
`codex`, the default for a fresh adoption, uses `.agents/skills/`, which Codex
discovers. `claude` uses `.claude/skills/`, which Claude Code discovers, and creates
no `.agents/skills/` copies. `both` installs identical copies in each folder. The
Python runtime always stays in `.agents/tools/workflow/`, because configuration, CI
and these commands call it by that path. The manifest records a non-default choice as
`hosts`. Omitting `--host` keeps the recorded choice, so an upgrade never switches
hosts; changing it needs an explicit `--host`, which adds or removes only unmodified
installed copies and their ignore lines. With `claude` the ignore block lists
`/.claude/skills/<skill>/` lines instead of the `.agents/skills` lines, and with `both`
it lists both. Project skills in `.claude/skills/` must stay trackable, so a
repository that ignores all of `.claude/` must narrow that rule first, for example to
`/.claude/settings.local.json`.

If `.claude/skills` is a link to this repository's `.agents/skills`, setup writes the
skills once there, records those real paths, and Claude Code finds them through the
link. Commit the link as a relative link, such as `../.agents/skills`: once the adoption
is staged or committed, check, doctor and bootstrap validate the link in the commit
candidate, not only the one on disk, because a fresh clone gets only the committed
link. A link to anywhere else, a `.claude/skills` that is not a folder, or a file in a
shared skill folder that setup did not install is refused before any write. Setup
never creates or removes links. To replace such a link with real copies, remove it with
`git rm --cached .claude/skills`, delete the link, commit, and rerun setup. Check,
doctor and bootstrap fail when a recorded host has lost its skill folder from the
manifest or its link; rerunning setup restores it. Claude Code reads `CLAUDE.md`, not `AGENTS.md`, so a
Claude-only repository should route `CLAUDE.md` to `AGENTS.md` (for example with
`@AGENTS.md`).

Project skills/tools remain trackable. Never ignore all of .agents or force-add shared
files around this policy. Existing unrelated rules/config/skills are preserved.
Modified managed bytes or instruction/ignore blocks, unmanaged collisions, unsafe
paths and symlinks conflict before writes. Initial adoption also rejects destinations
owned by the Git index or HEAD, including deleted working copies and deleted policy
files and file/gitlink ancestors of every destination; it never recreates an
unrelated deletion or repurposes a deleted indexed file as a directory. Multi-file apply stages backups and
restores only unchanged installer writes on failure. Concurrent edits, deletions,
permission changes or symlink replacements are preserved and reported as recoverable
residuals with original backups. Newly created directories are removed only when
their inode/mode still match and they remain empty; changed directories are retained
and reported with creation metadata in recovery-index.json. Staging files are created exclusively, with writes/permissions bound to the opened
file descriptor. A symlink introduced at creation is rejected without writing its
external target. Cleanup removes only unchanged installer staging files; changed
bytes/modes/replacements or symlinks remain residuals with staging creation metadata.
Replacement and rollback use Linux renameat2: existing entries are exchanged
with staged files so the actual displaced bytes/mode/inode can be checked;
absent destinations require atomic no-replace. Rollback stages originals instead
of opening/truncating a live destination. Deletion first captures the actual entry
under a reserved .wf2-removed name, validates it and restores a mismatched entry
when the destination remains absent. Concurrent entries remain at their original
path or are reported as recovery residuals. Unsupported atomic operations fail;
there is no ordinary overwrite fallback. .wf2-staged, .wf2-restore and .wf2-removed
collisions require manual review. A displaced inode edited during cleanup is copied
to a concurrent_backup with concurrent_mode in recovery-index.json; inspect these
alongside original backups before retrying. This is best-effort recovery, not a
multi-process lock or an atomic multi-file transaction. Review residuals before retrying. Setup never stages/commits or changes repository administration.

Directory creation starts a short-lived Linux inotify watch on the opened parent
before mkdir. Only one creation event for the requested basename is accepted;
rename, deletion, permission changes, watch invalidation or queue overflow reject
the directory before it can receive captures or be published. The opened inode
must still match the path and effective user; private storage must have mode0700.
The final path/descriptor comparison follows event draining and defines the end
of observation; a cached pre-drain pathname lookup is insufficient.
This also rejects same-mode replacements between mkdir and open. Missing observation
support fails closed; no permission-only ownership fallback is used. The watch ends
after binding and is not an installer lock or a persistent workflow monitor.

Cleanup captures shared staging/removal names and newly created directories in
exclusive mode-0700 private storage on the same filesystem before validating actual
identities. New directories are created/opened there first, then published with
no-replace; ownership comes from the held descriptor rather than a post-mkdir public
lookup. Mismatches restore with no-replace; a recreated public path retains both
entries and records the quarantine location in recovery-index.json.

Linux has no conditional unlink/rmdir by an opened inode. Private storage, captured
files and empty created directories are retained rather than removed through a
checked basename. Repository transactions use .git/.wf2-private-*; these recovery
artifacts do not change the project worktree, index, configuration or ignore policy.
Explicit shared-only installation uses TMPDIR (default system temporary directory).
Its storage must share the target filesystem; choose a suitable same-filesystem
TMPDIR when necessary. Cross-device storage fails before project writes. Matching
no-op reruns allocate no new storage. Review retained storage and recovery records
before any manual cleanup; the installer does not automatically delete these
private files/directories. Retained files include displaced/deleted managed bytes;
uninstall removes their project namespace, not these recovery copies. Observed
captured-descriptor changes still receive
concurrent_backup recovery. This is filesystem recovery storage, not workflow state.

Fresh ignored adoption rejects shared namespaces present in the Git index, including
deleted working copies and indexed files at a namespace root, before preview/apply.
An existing schema-4/5 update preflights dependency/index policy before any writes.
Force-tracked shared files, incomplete project staging or invalid staged policy are
conflicts preserving files/manifest/raw index. Resolve the reviewed index conflict
explicitly; setup never untracks a file for you. Schema-3 migration below remains
an explicit storage change, distinct from updating an already ignored adoption.

Plain-text diagnostics escape characters unsupported by the output encoding rather
than raising a traceback. JSON keeps its standard escaped representation. This also
applies to malformed/untrusted PR links; neither output mode executes PR content.

## Migrate a tracked adoption

Existing schema-3 snapshots remain verifiable. Use the new source's setup preview
and explicit apply to migrate to schema 5, preserving the index. Then review and
untrack only the dependency namespaces without deleting working files:

```sh
git rm --cached -r --ignore-unmatch -- .agents/skills/workflow-design-to-backlog .agents/skills/workflow-deliver-issue .agents/skills/workflow-risk-review .agents/tools/workflow
```

This is a caller-authorized Git change, not an installer side effect. Stage reviewed
project/provenance/.gitignore changes and commit. Older schema-3/4 consumers with
the runtime in tools/workflow instead review the installer's removal of those
owned files, stage those deletions, untrack any remaining shared skills, and
update only workflow CLI references in project-owned config/docs to the new path.
The command tolerates dependency paths already untracked or absent from older
layouts. Stage the owned legacy runtime deletions as well; an indexed old shared
Python file cannot pass a new-layout commit check. The seven canonical legacy
filenames are reserved in the new-layout index, while unrelated project tools
remain untouched. Bundles and provenance cannot mix old/new canonical runtimes. Then commit. Until untracking/staging is complete,
checks can fail because the working adoption and staged commit are inconsistent.
Old schema-1/2 consumers also require explicit reviewed setup; startup does not migrate.
`--dependency-storage tracked` (legacy alias `--skill-storage tracked`) preserves schema-3 behavior for compatibility, not the default.

All non-dependency manifest assets, provenance/config, AGENTS and .gitignore must remain
indexed after any adoption is staged/committed. Removing provenance cannot bypass
verification. Canonical staged hashes, schemas, configured docs and instruction/ignore
blocks must agree with regular files/no merge stages; good working bytes cannot hide
broken staged content. Applicable nested ignore rules and new project-skill paths
come from the same index snapshot, never from restored/missing working-tree copies.
Valid differing project rules are preserved. Shared files must be absent from the index. Checks preserve
both snapshots and never repair/stage. Newly staged policy/config or newly introduced managed routing/ignore blocks
count as adoption and require the complete commit candidate. Pre-existing human
policy alone does not. Initial completely unstaged adoption is
reviewable only with trackable project files; commit it before host acceptance.

## Bootstrap before Ubuntu Codex startup

From the exact consumer Git root, before starting a fresh agent:

```sh
python3 .agents/tools/workflow/workflow.py bootstrap --repo . --apply --json
python3 .agents/tools/workflow/workflow.py check --repo . --run-local --json
python3 .agents/tools/workflow/workflow.py doctor --repo . --json
git --no-optional-locks status --short --untracked-files=all
```

A fresh clone lacks both dependency directories. Fetch the tracked source URL/full
SHA and run its source-owned environment-setup.sh as documented in the source
README before running the commands above; never expect an absent consumer CLI to
bootstrap itself. The source entrypoint preserves existing pins and tracked files,
materializes missing dependency files, then runs the installed checker/doctor.
Set `WF2_HOST=codex|claude|both` to choose skill hosts for a fresh adoption; for an
existing adoption the entrypoint fails if `WF2_HOST` differs from the recorded hosts,
because hosts change only through a reviewed setup.

Bootstrap fetches only the manifest's full commit when ignored files are missing,
verifies canonical pinned skill bytes/hashes and writes only missing shared skill/runtime files.
`--source /pinned/source` permits offline materialization. Omit --apply to preview;
preview may fetch source into a temporary directory but does not change the consumer.
A complete matching rerun is offline and returns changes:[]. Modified/extra/symlinked
skills, policy/project edits, wrong source or unavailable pins fail without overwrite
or main/latest fallback. Project files/pin/index remain unchanged. Schema-3 compatibility
bootstrap verifies only and never recreates missing tracked files.

Require exit0/ok:true; default local config proves workflow integrity, not application
acceptance. Application argv arrays run with shell disabled; required integration
commands run only in their intended environment. Empty integration arrays are not
an environmental pass. Missing runtimes fail without selecting another interpreter.

Consumer verification CI performs the same exact-pin bootstrap before configured
local commands/mechanical checks. Trusted-base metadata treats PR content as data;
base adoption and observed required-check enforcement remain separate from YAML
installation. Setup never configures protections or performs merge/Issue closure.


PR metadata checks check out the trusted base with `persist-credentials: false`.
Before loading the checker, a dedicated step validates the event head SHA and
fetches missing head objects from the trusted base repository URL. Only that step
receives `github.token`; only its fetch process tree receives the Basic header
through `git --config-env`. No header is placed in argv, a credential helper,
Git config, or `GITHUB_ENV`. Authentication remains readable to the fetch process
and its children while it runs; it is not a sandbox against concurrent processes
on a compromised runner. Subsequent checker steps receive neither token variable
nor header and read head blobs without checking out/executing head code. A fetch
failure stops the job rather than retrying with broader privileges. Keep
`contents: read` and `pull-requests: read`. The CLI's existing missing-head fetch
fallback remains available outside CI; this workflow prefetches so it is unused.
Existing consumers must adopt a reviewed exact source pin through setup; do not
hand-edit hash-owned workflows in installed consumers. Local authenticated-HTTP
regression tests do not replace a real private-repository Actions acceptance run.

## Optional global shared-skills installation

Explicit source-owned `install-skills --host codex|claude|both` installs into
~/.agents/skills (Codex, the default), ~/.claude/skills (Claude Code) or both;
--target chooses an absolute alternate skills root for one host and is refused with
`both`. A linked target is written at its real location. With `both`, every target
is checked before any is written, and changes are reported as absolute paths.
If writing a later target is interrupted, earlier targets stay installed and the
interrupted one is rolled back; rerun the same command to finish. It installs only three skills/references plus
.workflow-skills-install.json provenance, never AGENTS/project config/helpers.
Preview, then repeat with --apply:

```sh
python3 /pinned/source/tools/workflow/workflow.py install-skills --source /pinned/source --revision FULL_40_CHAR_SHA --json
```

Reruns are no-ops; updates preserve edited/unmanaged skills and unrelated names.
`install-skills --uninstall --apply` removes only unmodified owned files and reports
modified residuals. No repository setup/bootstrap implicitly writes global skills.
Use one active discovery location per name and host; doctor reports duplicates within
each host (Codex: repository and home `.agents/skills`, `~/.codex/skills` and
`--skill-root`; Claude Code: repository and home `.claude/skills`) rather than
assuming repo-local precedence. A linked skill folder counts like a copy: doctor reads
its `SKILL.md` at the real location, but does not follow a `SKILL.md` that is itself a
link, and skips links that lead nowhere. A global skill resolves documents/policy from the
selected project, not a global docs tree. Global installation alone does not adopt
project policy or satisfy the repo-local dependency checks; test its host catalog/use
separately in a project without local shared copies. Do not change authentication.

## Removing v1 workflow skills

Setup, install-skills and doctor report likely v1 skills as `discovery.legacy`
warnings: a v1 skill name whose files mention `docs/planning`, `_workflow` or
`audit-workflow`, or a dangling link with a v1 name. They never remove them; a
repository or user that still sees v1 skills gets both versions. Remove them as
below. Each command moves entries into a dated backup instead of deleting them,
checks file content and not only names, and runs in bash or zsh.

Global skills, from any directory:

```sh
backup="$HOME/.workflow-v1-backup-$(date +%Y%m%d%H%M%S)"
for root in "$HOME/.agents/skills" "$HOME/.claude/skills" "$HOME/.codex/skills"; do
  for name in _workflow audit-workflow autonomous-backlog-loop complete-task defer-feature diagnose-workflow fastlane finish-feature initialize-workflow-artifacts prioritize-backlog ready-feature repair-drift shape-backlog-item start-task; do
    entry="$root/$name"
    if [ -L "$entry" ] && [ ! -e "$entry" ]; then :
    elif [ -e "$entry" ] && grep -rqsE 'docs/planning|_workflow|audit-workflow' "$entry"; then :
    else continue; fi
    mkdir -p "$backup${root#"$HOME"}" && mv "$entry" "$backup${root#"$HOME"}/" && echo "moved $entry"
  done
done
for file in "$HOME/.agents/AGENTS.md" "$HOME/.codex/AGENTS.md" "$HOME/.claude/CLAUDE.md"; do
  if [ -f "$file" ] && grep -q '<!-- Beginning of Workflow Section -->' "$file"; then
    mkdir -p "$backup" && cp "$file" "$backup/$(basename "$(dirname "$file")")-$(basename "$file")"
    awk '/<!-- Beginning of Workflow Section -->/{skip=1} !skip{print} /<!-- End of Workflow Section -->/{skip=0}' "$file" > "$file.wf2-tmp" && cat "$file.wf2-tmp" > "$file" && rm "$file.wf2-tmp" && echo "cleaned $file"
  fi
done
```

Repository-local copies, from the repository root:

```sh
backup="$(git rev-parse --git-dir)/workflow-v1-backup-$(date +%Y%m%d%H%M%S)"
for root in .agents/skills .claude/skills; do
  for name in _workflow audit-workflow autonomous-backlog-loop complete-task defer-feature diagnose-workflow fastlane finish-feature initialize-workflow-artifacts prioritize-backlog ready-feature repair-drift shape-backlog-item start-task; do
    entry="$root/$name"
    if [ -L "$entry" ] && [ ! -e "$entry" ]; then :
    elif [ -e "$entry" ] && grep -rqsE 'docs/planning|_workflow|audit-workflow' "$entry"; then :
    else continue; fi
    mkdir -p "$backup/$root" && mv "$entry" "$backup/$root/" && echo "moved $entry"
  done
done
for file in AGENTS.md CLAUDE.md; do
  if [ -f "$file" ] && grep -q '<!-- Beginning of Workflow Section -->' "$file"; then
    mkdir -p "$backup" && cp "$file" "$backup/$file"
    awk '/<!-- Beginning of Workflow Section -->/{skip=1} !skip{print} /<!-- End of Workflow Section -->/{skip=0}' "$file" > "$file.wf2-tmp" && cat "$file.wf2-tmp" > "$file" && rm "$file.wf2-tmp" && echo "cleaned $file"
  fi
done
```

The global backup is `~/.workflow-v1-backup-<time>`; the repository backup is under
Git's private directory, so it never appears in `git status`. Review `git status` and
commit the removal of any tracked v1 entries. Other v1 routing, such as instructions
to run `bash install.sh` or to invoke `start-task`, is reported by setup and doctor and
must be edited by hand. Planning ledgers are separate; see the v1-to-v2 migration
inventory (`migrate inspect`).

To hide a v1 skill instead of removing it: Claude Code can deny it per user or per
project in `.claude/settings.json`, for example
`{"permissions": {"deny": ["Skill(start-task)"]}}`. Codex can disable a skill only in
the user-level `~/.codex/config.toml` (`[[skills.config]]` entries with
`enabled = false`, as reported in canzheng/workflow-skills#19); project configuration had no effect.

## Recovery and evidence

Uninstall via setup --target /absolute/consumer --uninstall --apply removes only
unmodified owned assets/blocks and preserves project config and modified residuals.
It never changes the index. Rollback residuals include a recovery-index.json mapping
original paths to backup bytes/modes (null means newly created). Resolve deliberately.
Return codes: 0 success, 1 conflict/failed check, 2 invalid invocation/configuration.
Doctor is read-only; inaccessible host catalogs and unperformed remote capabilities
remain unprobed. Record consumer/source SHAs, OS/runtime, initial catalog and actual
skill use independently. A file/hash check, explicit file reading or green CI alone
cannot establish automatic discovery, semantic review, merge or delivery.

The source-owned tools/workflow/environment-setup.sh can adopt a new Git root
without existing tools/first commit. Resolve its README and Ubuntu handoff from
the tracked manifest source_url/source_revision, never an implicit latest branch.
Cloud is optional/deferred for this release.

Doctor reports timed-out (ten-second deadline) or unexecutable tool/auth probes as warnings,
marks that result unavailable and continues other diagnostics. Invalid version
output is likewise unavailable, including empty output or an empty/whitespace-only
first line. A later nonblank line does not substitute for the missing version header.
Probe/authentication exception details and captured
failure output are never emitted; a probe failure does not change credentials.
Tool availability, successful local verification and native GitHub access remain
separate evidence.
Doctor reports a cyclic or inaccessible discovery root as a per-root warning,
including resolution/stat/read failures or an existing nondirectory, and continues
other catalogs and diagnostics. Missing optional catalogs remain silently absent.
It preserves the inaccessible root and any symlinks; it does not repair global paths.
Repository commands do not require a resolvable home directory. Doctor warns if
home catalogs cannot be located and still inspects repository/explicit catalogs
and tools. Only install-skills without --target resolves the home skills folders; an
unavailable default returns structured invalid-input JSON asking for --target.
Check rejects enumerated Markdown symlinks before reading their content, including
dangling/cyclic links. It reports the repository-relative path without disclosing
external document text; regular repository documents still receive link diagnostics.

Read-only file consumers bind each directory and the final file with no-follow
handles, open nonblocking and require a regular file before reading from that
descriptor. This prevents pathname substitutions and FIFOs from redirecting or
blocking Markdown, skill, JSON/policy/integrity and legacy-inventory reads. It
requires POSIX directory-descriptor/no-follow/nonblocking support; unavailable
support fails rather than falling back to an unsafe pathname read. Unsupported
optional catalog entries warn and do not stop other catalogs/tools. Migration
reports unsafe ledger/feature reads without copying substituted external records.
Selected OpenSpec checks bound the version probe to 10 seconds and validation to
120 seconds. Timeout/launch failure is a structured required-check error, never a
skip/pass; partial timeout output is suppressed. Declared project verification
commands keep their own intended execution requirements.

Doctor reports an unreadable/undecodable discovery file as a per-file warning and
continues scanning other entries, including duplicate-name checks. It preserves
the file; this filesystem scan does not prove native host discovery. Invalid UTF-8
project text is a structured invalid-input error, not permission to rewrite it.


Schema-5 ignored dependencies require the runtime at `.agents/tools/workflow/`.
Ignored setup from an old runtime-layout bundle fails before writes; existing
schema-3/4 pins remain supported and tracked legacy setup stays explicit. CI
selects consumer provenance before any unrelated `.workflow/bundle.json`, fetches
that exact pin, and verification chooses the runtime recorded in its manifest.
PR metadata makes the same selection from the trusted base checkout only.

Existing parent and ancestor directory identities are recorded before apply and
revalidated before writes and rollback. Apply deletion, staging/replacement/cleanup,
restoration and created-directory operations use verified directory descriptors
and relative names. Component-by-component no-follow opening binds each operation
to the recorded parent inode even if its pathname is swapped during the call.
A replaced namespace is reported as a recoverable residual; human files in its
replacement directory are preserved. This requires the supported POSIX/Ubuntu
directory-descriptor and no-follow operations. A missing deleted file is restored only
through its unchanged parent chain; replaced, missing or symlinked parents remain
recoverable residuals. Recovery records include expected parent directory devices
and inodes beside original file bytes/modes. Permission changes on the same parent
are preserved; created-directory cleanup retains its separate inode/mode checks.

After replacement, the destination bytes/mode/device/inode must match the staged
file identity. A swapped staging entry or a changed/missing destination is a
recoverable conflict, not successful setup. Foreign destination content is retained
and original bytes/mode are backed up for explicit recovery.

Doctor resolves present skill catalogs strictly across supported Python versions.
Self, mutual and ancestor symlink cycles or dangling catalog components produce
per-root warnings and do not block other catalogs/tools. Genuinely absent optional
roots remain silent. This explicitly handles Python3.14's changed non-strict
resolution behavior. Source CI verifies Python3.12 and3.14 sequentially under the
same required-check name; generic consumer CI retains its declared Python3.12 runtime.

## Issue completion and reopening

Bundle 2.1 installs `.github/workflows/workflow-v2-issue-completion.yml`.
GitHub native closing keywords close Issues: put `Closes #N` in the PR description
before merging into the default branch only when merge fully delivers the contract.
Use `Refs #N` for partial work, non-default-branch integration or required post-merge
deployment/release. Clean code review alone is not full acceptance. If a PR is
already merged, editing its description does not retroactively close an Issue;
inspect acceptance and close it explicitly as completed when authorized.

The Action does not close Issues. On closed/reopened events it reads current native
state/reason, not the old event's state, and changes only these known labels:
`wf:backlog`, `wf:ready`, `wf:in-progress`, `wf:review`, `wf:blocked`, `wf:deferred`,
`wf:done`. Completed closure removes active labels and adds wf:done; not_planned or
duplicate closure removes these labels without asserting delivery. Unknown/null
closed reasons fail for manual inspection. Reopening removes wf:done, preserves a
single existing phase and its modifiers, or adds wf:backlog. Multiple phases require
manual reconciliation; reopening never authorizes implementation. Custom labels,
including other wf:* names, are preserved. Missing wf:done/backlog labels are created
only when needed; existing label definitions are preserved.

Workflow Issues carry a stable `<!-- workflow-source: ID -->` body marker or a known
workflow label. Keep the source marker to recognize them after cancellation removes
all workflow labels. Other Issues and PRs are left alone. A completed label is a
projection of native state, not proof of acceptance, review, release or delivery.

Commit the workflow on the repository's default branch and permit Actions and
`actions/github-script@v7` under Settings -> Actions -> General. The job requests
only issues:write, checks out no code and never executes Issue/PR text. Installation
does not enable Actions, change organization restrictions/protections, create live
labels or repair existing Issues. Older 2.0 pins remain supported; explicitly update
to a tested 2.1 source pin through setup preview/apply to install this Action.

A Cloud agent merging via native tools or a user/GitHub App token normally produces
Issue events. Writes made with an Actions GITHUB_TOKEN generally do not start another
workflow. After an authorized merge, verify actual Issue closure and labels.
In coordinated delivery workers report discrepancies to the coordinator. Only
the coordinator or the authorized standalone developer performs recovery.
For suppressed events, missing runs or stale labels, inspect the workflow and
dispatch reconciliation with the exact Issue number.

```sh
gh workflow run workflow-v2-issue-completion.yml --repo OWNER/REPO -f issue_number=N
```

Use the source workflow name `issue-completion.yml` in this source repository.
workflow_dispatch is supported even when triggered with GITHUB_TOKEN; that token
needs actions:write to dispatch, separately from the reconciliation job's issues:write.
If dispatch access is missing, the same authorized role may apply the bounded
label edits through native tools. Read back the result after either operation.
A failed job can be rerun safely because it re-reads current Issue state, preserving
unrelated labels. Concurrent state changes are retried up to three times; continuing
changes fail visibly and require another run. This is not an atomic remote transaction.
Existing closed Issues are not swept automatically. Install first, then dispatch
individual reconciliation or perform native recovery; no close/reopen cycle is needed.

## Coordination and recovery

Use the same pinned setup preview and apply for an upgrade. Preserve project
policy outside managed blocks, review changed skills and guidance against
provenance, and verify the staged update with the installed checker. Bootstrap
restores the recorded pin. It cannot select a new one.

### Diagnose an independent session preflight hold

Hold only the affected dispatch or operation and preserve existing work. Report
the unmet requirement, whether evidence is unavailable or mismatched, the
impact and the next safe action. Omit credentials, raw probe output and
private host details. Continue unrelated authorized work.

| Condition | Safe next action |
| --- | --- |
| The launcher reports success but the running identity, checkout or profile differs or is unavailable | Inspect the running session through trusted host controls. Compare its identity, role, repository, worktree, branch, full revision and workflow provenance with the current assignment. Verify its effective model and effort if required. Hold for reconciliation of any mismatch or missing observation, including when the launch arguments match the request. |
| A required capability is missing, or the probe reaches an unexpected approval or sandbox restriction | Verify the effective approval route and sandbox in the running session. Use the designated approver for a required review. Ask the decision owner to resolve any required change to scope, access or spending. Preserve the approved profile and permission limits throughout diagnosis. |
| Enforced read-only review blocks the coordination channel | If policy permits, start a fresh report-only reviewer in the standard sandbox at the pinned base and head. Repeat preflight and the communication check. Report actual permissions. Keep the hold if enforced read-only access is required. |
| The runtime is busy or the authenticated route is blocked or gives no receipt | Check the intended endpoints, route and approval state. Apply the bounded retry policy to the identical harmless probe where allowed. If delivery is uncertain, reconcile available evidence and keep dispatch held until all required directions are verified. |
| There is a competing writer or the previous session is stale, interrupted or unreachable | Compare the live assignment, claim generation, process and child state, Issue, PR head and local work with the authorized target. Preserve uncommitted work. Use explicit coordinator recovery, including verified quiescence and preservation before an authorized transfer. |

### Revalidate an independent session before resuming

Recover the exact prior session and assignment from trusted host records and
verify them against live authorization, readiness, ownership, GitHub and Git.
Confirm the current generation and verify the actual environment again,
including the effective profile where required, approval routing, sandbox and
each required communication direction. Changes since launch require fresh
evidence. If a session or owner cannot be recovered, keep the affected work
held and have the decision owner resolve missing authority.

Before repeating any consequential operation with an uncertain response,
check its native records and reconcile what already happened. Resume only
pending authorized work. Silence, a timeout or a lost acknowledgement provides
no basis for replaying work, releasing a claim or transferring ownership. A
receipt, successful preflight or automatic approval of a command establishes
only its own result. Use the current grants for implementation, scope, merge
and spending decisions. Record the effect of an unavailable review profile in
PR evidence and keep required review gates in force. See the
[delivery contract](contract.md) under Coordinated delivery.

### Recover native child work

Use the coordinator's bindings and the launcher's available status and parent
controls to recover the returned handle and its parent. For each affected
Issue, match the assignment and grants, claim owner and generation, worktree,
branch, full HEAD and outstanding child tasks. Check the actual Git and PR
state before acting on an interrupted edit, commit or publication. A lead
handle may cover several Issues. A problem on one Issue holds that Issue and
any other assignment whose ownership or outstanding effects are uncertain.

Require handoffs and results to identify the sending child, target Issue,
assignment generation, worktree, branch and full revision. For review results
record the reviewed revision and the findings. Verify results against the
current binding and relevant Git or PR evidence before acting. If a result
belongs to an earlier generation, another Issue or an outdated revision, keep
it as history and request current evidence if needed. Completion of the child
task establishes only the reported outcome. Readiness, review, phase updates
and integration still require their own evidence and authority. See
the agent handoff guide in the workflow index.

Before resuming, reconcile work already sent and effects already applied.
Recheck the current Issue binding and actual paths before another write.
Refresh the claim after an authorized revision change and use its returned
generation. If native controls cannot show that a child and its outstanding
writes have stopped, hold the affected claim. Before release or explicit
transfer, verify quiescence for that Issue and preserve its index, unstaged
and untracked work. A stopped child status alone cannot establish that a
command it launched or a publication has settled. The coordinator can proceed
on other verified Issues. See the exclusive Issue claims guide in the workflow index.

### Upgrade and restart with bundle 2.2

Use the approved full commit with the source-owned setup preview and apply
above. Preserve the recorded skill hosts and project verification policy.
Review and stage the three new tracked guides in `docs/workflow/`
(`reconciliation.md`, `claims.md`, `agent-handoff.md`) alongside the other
changed managed assets and manifest before checking the staged installation.
Keep the new runtime modules ignored for schema 5. A collision with a local
guide or module needs explicit resolution. Setup never takes over such files.
Bootstrap alone preserves the old version. Use bootstrap with the pinned
`--source` to compare the installed coordination guides with source hashes,
then run installed check with `--run-local`, doctor and a repeat setup preview.
Confirm no changes on rerun and verify a clean clone before adoption.

On restart identify the existing private claim store through trusted host
registration. Never provision a replacement to bypass an unknown owner or
a failed read. If a writer crashed, preserve its index, unstaged and untracked
files before explicit takeover. Rescan the authorized consumer set and
preview current prerequisites. Use current readiness evidence for dispatch.
Preserve independent holds and recover interrupted label edits through the
coordinator.
