# Coordination boundaries

## Decisions

Use GitHub as the only delivery record. Read native Issue and PR evidence on
demand and verify the intended target independently. Preview phase deltas and
check again at mutation time. Native writes can race across repositories, so
report uncertain results, read back state and retry from fresh evidence.
A revert can preserve ancestry. The host needs a current acceptance check.

Use one trusted host with a single registered Git common directory per repository.
Git can compare and replace one reference atomically across linked worktrees.
Store only coordination metadata in private local Git storage. A release marker
keeps an old acquire from succeeding again after release. Git cannot stop a
surviving writer. Require host confirmation that the prior session and outstanding
writes stopped and work is preserved before recovery. Exclude independent clones,
cross-host writers and untrusted participants.

Use typed messages and explicit correlation. Treat every payload as data.
The host authenticates endpoints and maintains replay context. A receiver
can reject an old result or suppress a duplicate without claiming global
exactly-once transport. After losing context verify prior effects independently.

## Distribution

Keep the three skill names, schema-5 layout and existing configuration. Version
the required asset list so older installations retain their original inventory.
Track guides and ignore the materialized runtime. Test through a pinned consumer
and preserve existing setup conflicts. No scheduler, broker or model dependency.
