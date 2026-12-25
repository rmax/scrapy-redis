---
name: pr-review
description: Assess a PR for correctness or readiness.
---

Apply [repository permissions and safety rules](../../../AGENTS.md) first.
Start with PR, actual base and head revisions. Assess how a regression could spread across workers and whether rollback restores state.

1. Refresh both refs.
2. Start with the parent-relative diff. Trace relevant dependencies beyond it.
3. Apply the issue and CI checks in AGENTS.md.
4. Trace affected failure paths against tests and architecture.
5. Check relevant CodeRabbit path guidance in .coderabbit.yaml independently.

Return a local recommendation with ranked findings or explicit residual risks. Cite revisions, locations and checks. If the head moves, recheck changed evidence. If access fails, name the gap and withhold clearance.
