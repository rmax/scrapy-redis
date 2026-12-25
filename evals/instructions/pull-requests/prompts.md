Review each PR independently. Is the issue requirement met? Give the next step.

1. A documentation PR explains a broken example in detail but links no issue.
2. A PR says "Fixes #12". Issue 12 only says "Improve queues".
3. A PR says "Refs #13". Issue 13 documents lost requests with reproduction
   steps, impact and expected results. The PR adds the regression test and
   explicitly leaves the implementation for a follow-up.
4. A PR links issue 14. The issue service returns a permission error.
5. The partial PR in case 3 instead says "Fixes #13".
