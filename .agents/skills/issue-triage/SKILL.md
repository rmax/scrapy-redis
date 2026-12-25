---
name: issue-triage
description: Classify an issue or recommend the next investigation.
---

Apply [repository permissions and safety rules](../../../AGENTS.md) first.
Start with issue text or ID and target revision. Separate reported severity from the risk of investigating. Identify affected workers and possible loss.

1. Separate reported symptoms from observations.
2. Check target code and history for the affected path.
3. Search issues and PRs for the same cause.
4. Compare versions and expected outcomes before calling a duplicate.

Return impact, priority under AGENTS.md, evidence links and a proposed disposition. If evidence conflicts or versions are missing, request the smallest discriminating example locally. Leave labels unchanged.
