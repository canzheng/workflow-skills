# Worktree ownership and launch boundaries

Keep one active writer per Issue and use an Issue-scoped lookup for shared
lead identities. Two different Issue refs can both win an expected-old update.
Serialize checkout selection and publication under a short local directory
lock shared with the publishing Git child. If the caller crashes, an outstanding
publication retains the lock until it exits. The Git claim remains authoritative
for ownership. No task database or supervision service is needed.

Native children inherit tool settings. The launcher checks their original
binding and verifies effects. A fresh report-only reviewer has no authority
to write. Built-in controls cannot fence arbitrary processes. Uncertain
cessation prevents takeover. Independently launched agents retain the
existing execution preflight and project-specific gates.
