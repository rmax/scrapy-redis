---
name: bug-reproduction
description: Reproduce a reported failure or isolate its trigger. Use only when requested.
---

Apply [repository permissions and safety rules](../../../AGENTS.md) first.
Start with symptom, expected outcome, revision and environment. Identify missing inputs before drawing conclusions.

1. Inspect the relevant code first.
2. Derive a minimal synthetic fixture.
3. Never deserialize supplied payloads.
4. Confirm isolation before starting services.
5. Bound execution and compare the failing path with a control differing in one variable.

Return sanitized steps, versions, expected and actual results and repeatability. Distinguish reproduced, inconclusive and blocked. If isolation or inputs are missing, stop execution and specify what is needed. Leave product code unchanged.
