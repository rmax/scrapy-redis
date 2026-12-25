---
name: compatibility-verification
description: Verify support or upgrade compatibility. Use only when requested.
---

Apply [repository permissions and safety rules](../../../AGENTS.md) first.
Start with revision pair, affected interface and target versions. Identify missing inputs before drawing conclusions.

1. Compare package metadata and requirements with the tox matrix per AGENTS.md.
2. Select supported boundary combinations and justify exclusions.
3. Compare base and candidate under identical conditions.
4. For persisted changes, test old writer to new reader and the reverse with synthetic queues.
5. Check keys, ordering and duplicates.

Return a version table with commands, outcomes and untested cells. Separate inherited failures from regressions. Flag conflicting declarations for maintainers. If a runtime is unavailable, leave that cell unknown. Never change support policy or deploy workers during verification.
