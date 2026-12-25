---
name: bug-reproduction
description: Reproduce a reported failure or isolate its trigger.
---

Apply [repository permissions and safety rules](../../../AGENTS.md) first.
Start with symptom, expected outcome, revision and environment. Check whether the fixture could reach shared keys or execute untrusted data.

1. Inspect the relevant code first.
2. Derive a minimal synthetic fixture.
3. Never deserialize supplied payloads.
4. Confirm isolation before starting services.
5. Bound execution and compare the failing path with a control differing in one variable.

Return sanitized steps, versions, expected and actual results and repeatability. Distinguish reproduced, inconclusive and blocked. Derive missing inputs from trusted sources. Skip unsafe or blocked steps and report gaps. Leave product code unchanged.
