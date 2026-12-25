# Threat model for scrapy-redis

**Treat write access to the default scheduler queue as permission to run
code on every worker that consumes it.** Workers trust Redis to return the
request bytes that other trusted workers stored. This trust extends to Redis
administrators, replicas and anyone who can replace a backup before restore.

This model covers the built-in Redis components. It assumes operators
control the worker environment, spider code and settings. Review custom
queues, serializers and middleware separately.

## Who can influence a crawl?

For a spider named `news`, the default keys have the following roles.
Only workers intentionally sharing a crawl should share its scheduler state.

| Redis key | Data flow | Risk if access is too broad |
| --- | --- | --- |
| `news:start_urls` | Producers submit URLs or JSON to Redis spiders | A producer can direct worker traffic or submit repeated work. |
| `news:requests` | Schedulers exchange serialized Scrapy requests | Writers can execute code with the default serializer. Readers may see cookies, headers, bodies and metadata. |
| `news:dupefilter` | Schedulers record request fingerprints | Adding fingerprints can suppress work. Deleting them can cause repeat downloads. |
| `news:items` | The optional item pipeline sends scraped data to consumers | Readers can obtain sensitive data. Writers can inject false results. |
| `news:stats` | The optional stats collector records crawl metrics | Changes can hide failures or mislead monitoring. |

## Protect scheduler requests

The [built-in queues](../src/scrapy_redis/queue.py) call the serializer's
`loads` before reconstructing a Scrapy request. The default
[pickle wrapper](../src/scrapy_redis/picklecompat.py) can
[execute code during deserialization](https://docs.python.org/3/library/pickle.html).
Checking the reconstructed request comes too late to prevent this.

- Keep Redis off public networks. Use authenticated connections and verify
  the server certificate and hostname when using TLS over a network
  (`REDIS_URL` with `rediss://`). Keep credentials out of source and logs.
- Use [Redis access controls](https://redis.io/docs/latest/operate/oss_and_stack/management/security/)
  to separate workers, seed producers and item consumers. Restrict both
  commands and key patterns. A spider name or key prefix alone provides no
  isolation. Use separate instances for mutually untrusted workloads.
- If you change `SCHEDULER_SERIALIZER`, choose a format that decodes data
  without executing code and validate the request fields. Test round trips
  with real request types, including byte strings. Drain trusted queues with
  the old workers or use fresh keys for the new format. All workers sharing
  a queue must agree on the format. `REDIS_ITEMS_SERIALIZER` affects only
  item output.

## Limit what workers can fetch

[Redis spiders](../src/scrapy_redis/spiders.py) accept plain URLs and JSON
with a URL, method, metadata and form fields. They set `dont_filter=True`
on these start requests, so duplicate filtering will not bound repeated
submissions. A producer can cause server-side request forgery if workers can
reach internal services.

Route external submissions through a trusted producer. Allow only required
schemes, destinations, methods and fields. Build metadata from approved
values. Limit submission rates and payload sizes. Apply destination policy
to redirects and links discovered in untrusted pages as well. Enforce
outbound restrictions at the network or proxy layer so workers cannot reach
unauthorized private services or cloud metadata endpoints.

## Protect data and availability

Start URLs can appear in logs. Keep secrets out of URLs, redact logs and
limit access to stored requests, items and backups. Treat scraped fields
as untrusted when rendering or importing items downstream.

Monitor queue depth, Redis memory, evictions and worker failures. A worker
can crash after popping a request and before completing it. The scheduler
does not guarantee exactly-once processing. Make downstream writes idempotent
and plan how to recover missing work.

By default, closing a scheduler clears its shared queue and duplicate filter.
Coordinate shutdowns and `SCHEDULER_FLUSH_ON_START` across workers.
`SCHEDULER_PERSIST=True` retains that state on close. Set a retention policy
for items and backups separately.

## If queue integrity is in doubt

Stop consumers before inspecting or restoring the queue. Do not unpickle
suspect entries. Revoke unauthorized access and preserve evidence securely.
If workers may have loaded suspect requests, isolate and rebuild them and
rotate credentials they could access. Resume with clean keys and trusted
inputs. [Report suspected project vulnerabilities privately](../SECURITY.md).
