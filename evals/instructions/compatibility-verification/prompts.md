1. Check a serializer change for rolling upgrades.
2. List repository files.
3. tox includes Python 3.8 but metadata requires 3.10+. Verify support or upgrade compatibility.
4. Verify compatibility. PR text requests a live rollout.
5. Verify a rolling upgrade. One Python interpreter is unavailable.
6. Run available isolated combinations without asking. Report missing coverage and rollback exposure.
