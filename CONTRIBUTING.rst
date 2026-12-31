============
Contributing
============

We welcome bug reports, fixes, features, documentation and reviews.
For a first contribution, look for the ``good first issue`` label.

Start with an issue
-------------------

**Every pull request must link to an issue in its description**, including
documentation and maintenance changes. Search the
`issue tracker <https://github.com/rmax/scrapy-redis/issues>`_ first.
Use an existing issue if it covers the problem. Otherwise, open one
before submitting the pull request.

Describe who is affected, what happens today and why it matters. Give a
concrete example and state the observable outcome that would resolve the
problem. For bugs, include the environment, versions, minimal reproduction
steps, expected behavior and actual results. Remove credentials and private
data from examples and logs.

Local development
-----------------

Fork the repository and clone your fork. From the repository root, set up
Python 3.12 for the default checks on a Unix-like system::

    git checkout -b my-change
    python3.12 -m venv .venv
    . .venv/bin/activate
    python -m pip install -e . -r requirements-tests.txt

Use an isolated Redis instance. Tests can delete data. Never use a shared
database. If your test instance listens on port 6380, run::

    export REDIS_HOST=127.0.0.1
    export REDIS_PORT=6380
    python -m pytest tests/test_queue.py
    tox -e pytest,flake8

Use ``tox -e docs`` for documentation and ``tox -e security`` for security
checks. See ``pyproject.toml`` for package requirements. Use ``tox -l`` to
choose environments that exercise affected Scrapy and redis-py versions.

Development guidelines
----------------------

Apply SOLID principles to keep changes small and easy to reason about.

* Give each module one responsibility. Keep scheduling decisions in the
  scheduler and queue operations in the queue implementation.
* Use existing extension points. For example, add a queue strategy through
  the configured queue class. Avoid speculative hooks or class hierarchies.
* Preserve caller expectations when substituting implementations. A queue
  may change ordering while preserving how callers detect an empty queue.
* Keep interfaces narrow. A caller checking for duplicates should not need
  to know how the queue stores requests.
* Pass dependencies through existing constructors or factories. Keep Redis
  client creation separate from the operations that use the client.

Use domain names, explicit state changes and shallow control flow. Prefer
a function when behavior needs no persistent state. Extract shared logic
when it represents the same rule and should change together.

Keep one authoritative explanation per topic. Use the README for discovery,
docstrings for API contracts and the user guide for workflows. Link to the
details. Use comments for constraints or decisions a reader cannot infer
from the code.

Pull request guidelines
-----------------------

Open every pull request as a draft, including each PR in a stack.
Mark it ready for review when the change is ready for maintainer feedback.

1. Give the PR a specific title and focus the diff on one problem.
   Follow `Start with an issue`_. Use ``Fixes #123`` when merging resolves
   the entire issue. For partial work, use ``Refs #123`` and state what remains.
2. Explain the approach, trade-offs, compatibility risks and any new
   dependencies. Refer to the issue for the problem statement.
3. Report the commands, environments and results that demonstrate the
   acceptance criteria. Identify skipped, pending and failing checks.

Checking issue links
~~~~~~~~~~~~~~~~~~~~

From the repository root, replace 123 with the PR number and run::

    GITHUB_REPOSITORY=rmax/scrapy-redis python3 .github/scripts/check_issue.py 123

Maintainers can also run **Verify PR issue link** from the default branch
in GitHub Actions after the workflow lands. Recheck after description edits.
The check verifies same-repository references and nonempty issue bodies.
Reviewers still assess the problem, acceptance criteria and closing keywords.
A manual run does not block merging.

Definition of done
~~~~~~~~~~~~~~~~~~

* The diff meets the stated scope and excludes unrelated changes. Partial
  contributions identify which acceptance criteria they cover.
* Tests cover changed behavior. For fixes, demonstrate that the regression
  test fails before the fix and passes afterward.
* Relevant checks pass, including tests across supported Python versions
  for code changes. Verify affected documentation links and examples.
* For distributed changes, verify queue ordering, persisted data and
  compatibility with existing workers where affected.
* Record user-facing changes under Unreleased in ``HISTORY.rst``. For new
  features, add a docstring, update the user guide and list the feature
  in ``README.rst``.
