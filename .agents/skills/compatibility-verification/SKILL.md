---
name: compatibility-verification
description: Verify support or upgrade compatibility.
---

Apply [repository permissions and safety rules](../../../AGENTS.md) first.
Start with revision pair, affected interface and target versions. Identify irreversible format changes and check whether rollback can read new data.

1. Compare package metadata and requirements with the tox matrix per AGENTS.md.
2. Select supported boundary combinations and justify exclusions.
3. Compare base and candidate under identical conditions.
4. For persisted changes, test old writer to new reader and the reverse with synthetic queues.
5. Check keys, ordering and duplicates.

Return a version table with commands, outcomes and untested cells. Separate inherited failures from regressions. Flag conflicting declarations for maintainers. Continue available checks and mark missing runtimes unknown. Never change support policy or deploy workers during verification.
