# Security policy

## Report a vulnerability

[Report a vulnerability privately on GitHub](https://github.com/rmax/scrapy-redis/security/advisories/new).
If you cannot use GitHub, email the project lead at [hey@rmax.dev](mailto:hey@rmax.dev).

Please keep vulnerability details out of public issues and pull requests
until maintainers have had a chance to investigate and coordinate disclosure.

Include what you know about the following.

- Affected scrapy-redis version or commit and relevant Python, Scrapy,
  redis-py and Redis versions
- Component, settings and access an attacker needs, including which Redis
  keys they can read or write
- Expected and observed behavior, impact and minimal steps to reproduce
  in an isolated environment

Remove credentials, private URLs, cookies and personal data. Use synthetic
examples in place of production queue dumps or logs.

## Deploy securely

**Only trusted workers should write to scheduler queues.** The default
serializer uses Python pickle. Reading a tampered request can execute code
with the worker's privileges.

Keep Redis private and restrict each client to the keys and commands it
needs. A service that submits start URLs should have no access to scheduler
queues. Validate submissions and limit which destinations workers can reach.

See the [threat model](docs/threat-model.md) for deployment guidance and
steps to take if queue integrity is in doubt.
