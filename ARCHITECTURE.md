# How workers share a crawl

Each worker runs its own Scrapy engine. Workers share crawl state when they
use the same Redis database and keys. The [default keys](src/scrapy_redis/defaults.py)
below use `<name>` for the spider name. Use separate keys for independent
crawls, even when they run the same spider.

## Request lifecycle

This walkthrough assumes `SCHEDULER = "scrapy_redis.scheduler.Scheduler"`
and `DUPEFILTER_CLASS = "scrapy_redis.dupefilter.RFPDupeFilter"`.
The scheduler alone does not enable shared duplicate filtering.

1. [Redis spiders](src/scrapy_redis/spiders.py) turn input from
   `<name>:start_urls` into Scrapy requests. This input is separate from the
   queue of scheduled requests. A regular Scrapy spider can also use the
   [Redis scheduler](src/scrapy_redis/scheduler.py).
2. Unless the request sets `dont_filter`, the scheduler asks the
   [duplicate filter](src/scrapy_redis/dupefilter.py) to record its fingerprint
   in `<name>:dupefilter`. Redis `SADD` lets only the first insertion succeed.
3. The scheduler pushes accepted requests to `<name>:requests`. If the push
   raises `ValueError`, for example during serialization, the worker keeps
   the request in memory. It drains this local queue before polling Redis.
4. A worker pops and decodes a request for its engine. Scrapy routes new
   requests back through scheduling. The optional [item pipeline](src/scrapy_redis/pipelines.py)
   writes scraped items to `<name>:items`.

## Ordering and compatibility

The default [priority queue](src/scrapy_redis/queue.py) uses a sorted set
with negated priorities. Higher priorities come first. Redis breaks ties
by serialized bytes. Identical bytes occupy one entry even when requests
bypass the duplicate filter. FIFO and LIFO queues use lists and support
blocking pops. The priority queue ignores the pop timeout.

Workers sharing a queue must agree on the Redis data type, ordering,
serializer, callback names and fingerprint rules. Check that new workers
can read pending requests before a rolling upgrade. The default
[serializer](src/scrapy_redis/picklecompat.py) uses pickle. Only trusted
producers may write to the scheduled request queue.

## Failure boundaries

- Recording a fingerprint and pushing a request are separate operations.
  A crash between them can leave a fingerprint that suppresses a retry.
- List pops and the priority queue's transactional read and removal are
  atomic. Removal precedes decoding and processing. There is no acknowledgment
  or automatic requeue if the worker dies after a pop.
- By default, closing one scheduler clears the shared queue and duplicate
  filter for all workers using those keys. To retain pending work, set
  `SCHEDULER_PERSIST` on every worker and leave `SCHEDULER_FLUSH_ON_START`
  disabled. This cannot recover local or already popped requests.
