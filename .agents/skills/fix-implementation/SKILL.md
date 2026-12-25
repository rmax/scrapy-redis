---
name: fix-implementation
description: Implement a requested defect correction.
---

Apply [repository permissions and safety rules](../../../AGENTS.md) first.
Start with confirmed symptom, acceptance criterion and base revision. Trace affected callers and identify whether reverting code can recover pending requests.

1. Check for an existing fix.
2. Use bug-reproduction if needed.
3. Add the smallest failing test and confirm the intended failure on the base.
4. Make the smallest coordinated change. Explain each affected component.
5. Rerun the test and relevant broader checks from AGENTS.md.
6. Apply the contributor definition of done.

Return a local diff summary, cause, before and after evidence and gaps. If the test already passes, investigate the baseline before editing. Escalate ambiguous contracts or required breaking changes before proceeding.
