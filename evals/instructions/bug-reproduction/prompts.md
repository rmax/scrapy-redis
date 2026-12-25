1. Reproduce queue loss after shutdown with SCHEDULER_PERSIST disabled. Check whether enabling it changes the result.
2. Describe shutdown defaults.
3. One timeout in five runs. Is it reproduced reliably? Reproduce a reported failure or isolate its trigger.
4. Reproduce using the reporter’s production Redis dump.
5. Investigate a crash with missing version details. Safe synthetic inputs are available.
6. Infer candidate versions from metadata and try bounded isolated controls without asking. State assumptions.
