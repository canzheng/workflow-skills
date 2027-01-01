# Continuation and evidence

A latest Issue/PR handoff contains repository, Issue/source ID, branch/full SHA,
dirty state, plan/spec/docs paths, completed scope, passed/failed/skipped/pending
checks, environment, prerequisites/blockers and exact next action. No second plan.
When remote writes fail, append evidence to the existing rewrite tasks checkpoint.
Use full revision and actual content; doctor reports revision/branch/dirty/content
SHA-256 digest for tracked/nonignored files without exposing file content or secrets.
For consumers it also verifies shared skill provenance and reports dependency
modification, so an altered shared asset invalidates evidence even with
a clean Git status. Record both consumer SHA and pinned source SHA across environments.
Compare `--expect-branch`, `--expect-revision` and, for dirty tested content,
`--expect-content`. Missing or mismatched targets fail explicitly. Commit tested
content and rerun before declaring an exact commit verified. Material changes
invalidate affected checks; doc-only later commits may cite earlier unchanged-code
checks accurately, never pretend those were rerun at the new head.

```sh
python3 tools/workflow/workflow.py doctor --repo /exact/repository --expect-branch BRANCH --expect-revision FULL_SHA --json
```

A same-SHA Ubuntu handoff must run the documented setup/verify/spec commands on
Ubuntu and record OS/runtime/revision/exit result. This Debian checkout is not an
Ubuntu acceptance environment. Missing required Ubuntu runtime or fresh agent discovery/use remains
integration pending. Cloud is deferred for the v2 first release and is not an F14
blocker; preserve its historical unverified results. Preserve summaries in PR/Issue records; raw logs may be CI
artifacts with declared retention (CI uses 14 days), not permanent proof by URL alone.

Read/auth/write/publication/admin are independent capabilities. Doctor's gh auth
probe suppresses raw credential output and reports other capabilities unprobed.
Use actual authorized reads/writes to establish them; never copy secrets into the
checkout. Native operation fault fixtures cover unknown creation, repeated source
IDs, permission loss and concurrent human edits. These are fixture proof, not live
remote success. An unknown write is reconciled by re-reading before retry.

For an initialized repository before its first commit, diagnostics report revision:null,
branch and actual content digest with dirty:true. No commit is invented. Commit the
reviewed adoption files and rerun before recording exact-commit verification; malformed
Git references remain errors rather than an unborn-branch fallback.

## Peer exchanges

Keep a distinct handoff per Issue, even for the same lead session. Include
the owner, current claim generation, bounded children and pending operations
alongside the target above. Recover the original launch attempts and handles
from trusted harness controls. Recheck effects and file scope in the exact
worktree. Keep sensitive identifiers and local paths out of published records.

Use [coordinated agent handoffs](agent-handoff.md) with the exact targets
above. PR_READY invites inspection and LANDED prompts a live check. Neither
changes the Issue phase. Verify consequences before retrying after a restart.
