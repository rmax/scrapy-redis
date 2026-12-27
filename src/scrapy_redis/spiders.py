import json
import math
import time
from collections.abc import Iterable

from scrapy import FormRequest, signals
from scrapy import version_info as scrapy_version
from scrapy.exceptions import DontCloseSpider
from scrapy.spiders import CrawlSpider, Spider

from scrapy_redis.utils import TextColor

from . import connection, defaults
from .utils import bytes_to_str, is_dict


class RedisMixin:
    """Mixin class to implement reading urls from a redis queue."""

    redis_key = None
    redis_batch_size = None
    redis_encoding = None
    redis_key_check_interval = None
    redis_idle_backoff = None
    redis_idle_backoff_min = None
    redis_idle_backoff_max = None
    redis_idle_backoff_factor = None

    # Redis client placeholder.
    server = None

    # Idle start time
    spider_idle_start_time = int(time.time())
    max_idle_time = None
    _redis_keys = None
    _last_priority_scan = 0
    _idle_backoff_delay = 0
    _idle_poll_deadline = 0.0

    def start_requests(self):
        """Returns a batch of start requests from redis."""
        return self.next_requests()

    def _setup_idle_backoff(self, crawler):
        settings = crawler.settings

        if self.redis_idle_backoff is None:
            self.redis_idle_backoff = settings.getbool(
                "REDIS_IDLE_BACKOFF_ENABLED",
                defaults.REDIS_IDLE_BACKOFF_ENABLED,
            )

        if not self.redis_idle_backoff:
            return

        backoff_settings = (
            (
                "redis_idle_backoff_min",
                "REDIS_IDLE_BACKOFF_MIN",
                defaults.REDIS_IDLE_BACKOFF_MIN,
            ),
            (
                "redis_idle_backoff_max",
                "REDIS_IDLE_BACKOFF_MAX",
                defaults.REDIS_IDLE_BACKOFF_MAX,
            ),
            (
                "redis_idle_backoff_factor",
                "REDIS_IDLE_BACKOFF_FACTOR",
                defaults.REDIS_IDLE_BACKOFF_FACTOR,
            ),
        )
        for attribute, setting, default in backoff_settings:
            value = getattr(self, attribute)
            if value is None:
                try:
                    value = settings.getfloat(setting, default)
                except (OverflowError, TypeError, ValueError) as exc:
                    raise ValueError(f"{setting} must be a finite number") from exc
            else:
                try:
                    value = float(value)
                except (OverflowError, TypeError, ValueError) as exc:
                    raise ValueError(f"{setting} must be a finite number") from exc
            setattr(self, attribute, value)

        if not all(
            math.isfinite(value)
            for value in (
                self.redis_idle_backoff_min,
                self.redis_idle_backoff_max,
                self.redis_idle_backoff_factor,
            )
        ):
            raise ValueError(
                "REDIS_IDLE_BACKOFF_MIN, REDIS_IDLE_BACKOFF_MAX, and "
                "REDIS_IDLE_BACKOFF_FACTOR must be finite"
            )
        if self.redis_idle_backoff_min < 0:
            raise ValueError("REDIS_IDLE_BACKOFF_MIN must be greater than or equal to 0")
        if self.redis_idle_backoff_max < 0:
            raise ValueError("REDIS_IDLE_BACKOFF_MAX must be greater than or equal to 0")
        if self.redis_idle_backoff_min > self.redis_idle_backoff_max:
            raise ValueError(
                "REDIS_IDLE_BACKOFF_MIN must be less than or equal to REDIS_IDLE_BACKOFF_MAX"
            )
        if self.redis_idle_backoff_factor < 1:
            raise ValueError("REDIS_IDLE_BACKOFF_FACTOR must be greater than or equal to 1")

    def setup_redis(self, crawler=None):
        """Setup redis connection and idle signal.

        This should be called after the spider has set its crawler object.
        """
        if self.server is not None:
            return

        if crawler is None:
            # We allow optional crawler argument to keep backwards
            # compatibility.
            # XXX: Raise a deprecation warning.
            crawler = getattr(self, "crawler", None)

        if crawler is None:
            raise ValueError("crawler is required")

        settings = crawler.settings

        if self.redis_key is None:
            self.redis_key = settings.get(
                "REDIS_START_URLS_KEY",
                defaults.START_URLS_KEY,
            )

        self.redis_key, self._redis_keys = self._normalize_redis_key(self.redis_key)

        if self.redis_batch_size is None:
            self.redis_batch_size = settings.getint(
                "CONCURRENT_REQUESTS", defaults.REDIS_CONCURRENT_REQUESTS
            )

        try:
            self.redis_batch_size = int(self.redis_batch_size)
        except (TypeError, ValueError):
            raise ValueError("redis_batch_size must be an integer")

        if self.redis_encoding is None:
            self.redis_encoding = settings.get(
                "REDIS_ENCODING", defaults.REDIS_ENCODING
            )

        self.server = connection.from_settings(crawler.settings)

        if settings.getbool("REDIS_START_URLS_AS_SET", defaults.START_URLS_AS_SET):
            self.fetch_data = self.server.spop
            self.count_size = self.server.scard
        elif settings.getbool("REDIS_START_URLS_AS_ZSET", defaults.START_URLS_AS_ZSET):
            self.fetch_data = self.pop_priority_queue
            self.count_size = self.server.zcard
        else:
            self.fetch_data = self.pop_list_queue
            self.count_size = self.server.llen

        if self.redis_key_check_interval is None:
            self.redis_key_check_interval = settings.get(
                "REDIS_KEY_CHECK_INTERVAL", defaults.REDIS_KEY_CHECK_INTERVAL
            )

        if self.redis_key_check_interval in (None, 0, "0"):
            self.redis_key_check_interval = 0
        else:
            try:
                self.redis_key_check_interval = int(self.redis_key_check_interval)
            except (TypeError, ValueError):
                raise ValueError("redis_key_check_interval must be an integer or None")

        self._last_priority_scan = 0

        if self._redis_keys:
            self.logger.info(
                "Reading start URLs from redis keys '%(redis_keys)s' "
                "(batch size: %(redis_batch_size)s, encoding: %(redis_encoding)s)",
                {
                    "redis_keys": self._redis_keys,
                    "redis_batch_size": self.redis_batch_size,
                    "redis_encoding": self.redis_encoding,
                },
            )
        else:
            self.logger.info(
                "Reading start URLs from redis key '%(redis_key)s' "
                "(batch size: %(redis_batch_size)s, encoding: %(redis_encoding)s)",
                self.__dict__,
            )

        if self.max_idle_time is None:
            self.max_idle_time = settings.get(
                "MAX_IDLE_TIME_BEFORE_CLOSE", defaults.MAX_IDLE_TIME
            )

        try:
            self.max_idle_time = int(self.max_idle_time)
        except (TypeError, ValueError):
            raise ValueError("max_idle_time must be an integer")

        # The idle signal is called when the spider has no requests left,
        # that's when we will schedule new requests from redis queue
        crawler.signals.connect(self.spider_idle, signal=signals.spider_idle)
        crawler.signals.connect(self.fill_requests_queue, signal=signals.request_left_downloader)

    def _normalize_redis_key(self, redis_key):
        if isinstance(redis_key, str):
            redis_key = redis_key % {"name": self.name}
            if not redis_key.strip():
                raise ValueError("redis_key must not be empty")
            return redis_key, None

        if isinstance(redis_key, list):
            redis_keys = []
            seen = set()
            for key in redis_key:
                formatted_key = key % {"name": self.name}
                stripped_key = formatted_key.strip()
                if not stripped_key:
                    raise ValueError("redis_key must not be empty")
                if stripped_key not in seen:
                    seen.add(stripped_key)
                    redis_keys.append(stripped_key)

            if not redis_keys:
                raise ValueError("redis_key list is empty after normalization")

            return redis_keys[0], redis_keys

        return redis_key, None

    def _is_multi_key_mode(self):
        return bool(self._redis_keys)

    def _any_key_has_items(self):
        if not self._is_multi_key_mode():
            return self.count_size(self.redis_key) > 0
        return sum(self.count_size(key) for key in self._redis_keys) > 0

    def _select_priority_key(self):
        """Return the first non-empty key from _redis_keys in priority order."""
        if not self._redis_keys:
            return self.redis_key
        for key in self._redis_keys:
            if self.count_size(key) > 0:
                return key
        return None

    def _maybe_switch_to_higher_priority_key(self):
        if not self._redis_keys:
            return

        selected_key = self._select_priority_key()
        if selected_key is None:
            return

        try:
            current_index = self._redis_keys.index(self.redis_key)
        except ValueError:
            current_index = len(self._redis_keys)

        selected_index = self._redis_keys.index(selected_key)
        if selected_index < current_index:
            self.redis_key = selected_key

    def _maybe_check_priority_scan(self):
        if not self._redis_keys:
            return

        if self.count_size(self.redis_key) == 0:
            selected_key = self._select_priority_key()
            if selected_key is not None:
                self.redis_key = selected_key

        if not self.redis_key_check_interval:
            return

        current_time = time.time()
        if current_time - self._last_priority_scan >= self.redis_key_check_interval:
            self._maybe_switch_to_higher_priority_key()
            self._last_priority_scan = current_time

    def pop_list_queue(self, redis_key, batch_size):
        with self.server.pipeline() as pipe:
            pipe.lrange(redis_key, 0, batch_size - 1)
            pipe.ltrim(redis_key, batch_size, -1)
            datas, _ = pipe.execute()
        return datas

    def pop_priority_queue(self, redis_key, batch_size):
        with self.server.pipeline() as pipe:
            pipe.zrevrange(redis_key, 0, batch_size - 1)
            pipe.zremrangebyrank(redis_key, -batch_size, -1)
            datas, _ = pipe.execute()
        return datas

    def _engine_crawl(self, request):
        # see https://github.com/scrapy/scrapy/issues/5994
        if scrapy_version >= (2, 6):
            self.crawler.engine.crawl(request)
        else:
            self.crawler.engine.crawl(request, spider=self)

    def fill_requests_queue(self):
        engine = self.crawler.engine
        # Scrapy 2.13 renamed ``engine.slot`` to ``engine._slot``.
        slot = engine._slot if scrapy_version >= (2, 13) else engine.slot
        if slot is None or slot.closing:
            # No running spider: requests popped from redis now would never be crawled.
            return
        need_size = engine.downloader.total_concurrency - \
            len(engine.downloader.active) - len(slot.scheduler)
        if need_size > 0:
            self.logger.debug("Need to fill %i request(s)", need_size)
            for req in self.__next_requests(need_size):
                self._engine_crawl(req)
                self.spider_idle_start_time = int(time.time())

    def next_requests(self):
        return self.__next_requests(self.redis_batch_size)

    def __next_requests(self, redis_batch_size):
        """Returns a request to be scheduled or none."""
        # XXX: Do we need to use a timeout here?
        self._maybe_check_priority_scan()
        found = 0
        datas = self.fetch_data(self.redis_key, redis_batch_size)
        for data in datas:
            reqs = self.make_request_from_data(data)
            if isinstance(reqs, Iterable):
                for req in reqs:
                    yield req
                    # XXX: should be here?
                    found += 1
                    self.logger.info(f"start req url:{req.url}")
            elif reqs:
                yield reqs
                found += 1
            else:
                self.logger.debug(f"Request not made from data: {data}")

        if found:
            self.logger.debug(f"Read {found} requests from '{self.redis_key}'")

    def make_request_from_data(self, data):
        """Returns a `Request` instance for data coming from Redis.

        Overriding this function to support the `json` requested `data` that contains
        `url` ,`meta` and other optional parameters. `meta` is a nested json which contains sub-data.

        Along with:
        After accessing the data, sending the FormRequest with `url`, `meta` and addition `formdata`, `method`

        For example:

        .. code:: json

            {
                "url": "https://example.com",
                "meta": {
                    "job-id":"123xsd",
                    "start-date":"dd/mm/yy",
                },
                "url_cookie_key":"fertxsas",
                "method":"POST",
            }

        If `url` is empty, return `[]`. So you should verify the `url` in the data.
        If `method` is empty, the request object will set method to 'GET', optional.
        If `meta` is empty, the request object will set `meta` to an empty dictionary, optional.

        This json supported data can be accessed from 'scrapy.spider' through response.
        'request.url', 'request.meta', 'request.cookies', 'request.method'

        Parameters
        ----------
        data : bytes
            Message from redis.

        """
        formatted_data = bytes_to_str(data, self.redis_encoding)

        if is_dict(formatted_data):
            parameter = json.loads(formatted_data)
        else:
            self.logger.warning(
                f"{TextColor.WARNING}WARNING: String request is deprecated, please use JSON data format. "
                f"Detail information, please check https://github.com/rmax/scrapy-redis#features{TextColor.ENDC}"
            )
            return FormRequest(formatted_data, dont_filter=True)

        if parameter.get("url", None) is None:
            self.logger.warning(
                f"{TextColor.WARNING}The data from Redis has no url key in push data{TextColor.ENDC}"
            )
            return []

        url = parameter.pop("url")
        method = parameter.pop("method").upper() if "method" in parameter else "GET"
        metadata = parameter.pop("meta") if "meta" in parameter else {}

        return FormRequest(
            url, dont_filter=True, method=method, formdata=parameter, meta=metadata
        )

    def schedule_next_requests(self):
        """Schedules a request if available"""
        # TODO: While there is capacity, schedule a batch of redis requests.
        self._maybe_check_priority_scan()
        scheduled = 0
        for req in self.next_requests():
            self._engine_crawl(req)
            scheduled += 1
        return scheduled

    def spider_idle(self):
        """
        Schedules a request if available, otherwise waits.
        or close spider when waiting seconds > MAX_IDLE_TIME_BEFORE_CLOSE.
        MAX_IDLE_TIME_BEFORE_CLOSE will not affect SCHEDULER_IDLE_BEFORE_CLOSE.
        """
        if self.redis_idle_backoff and time.monotonic() < self._idle_poll_deadline:
            # Gated: perform no Redis calls; still honor the close deadline.
            idle_time = int(time.time()) - self.spider_idle_start_time
            if self.max_idle_time != 0 and idle_time >= self.max_idle_time:
                return
            raise DontCloseSpider

        self._maybe_check_priority_scan()

        has_items = self.server is not None and self._any_key_has_items()
        if has_items:
            self.spider_idle_start_time = int(time.time())

        scheduled = self.schedule_next_requests()
        if self.redis_idle_backoff:
            if scheduled > 0:
                self._idle_backoff_delay = 0
                self._idle_poll_deadline = 0.0
            else:
                if self._idle_backoff_delay <= 0:
                    self._idle_backoff_delay = min(
                        self.redis_idle_backoff_min,
                        self.redis_idle_backoff_max,
                    )
                else:
                    self._idle_backoff_delay = min(
                        self._idle_backoff_delay * self.redis_idle_backoff_factor,
                        self.redis_idle_backoff_max,
                    )
                self._idle_poll_deadline = time.monotonic() + self._idle_backoff_delay
                self.logger.debug(
                    "Redis queue empty; next poll in %.1fs (cap %.1fs)",
                    self._idle_backoff_delay,
                    self.redis_idle_backoff_max,
                )

        idle_time = int(time.time()) - self.spider_idle_start_time
        if self.max_idle_time != 0 and idle_time >= self.max_idle_time:
            return
        raise DontCloseSpider


class RedisSpider(RedisMixin, Spider):
    """Spider that reads urls from redis queue when idle.

    Attributes
    ----------
    redis_key : str (default: REDIS_START_URLS_KEY)
        Redis key where to fetch start URLs from..
    redis_batch_size : int (default: CONCURRENT_REQUESTS)
        Number of messages to fetch from redis on each attempt.
    redis_encoding : str (default: REDIS_ENCODING)
        Encoding to use when decoding messages from redis queue.

    Redis Settings
    --------------
    REDIS_START_URLS_KEY : str (default: "<spider.name>:start_urls")
        Default Redis key where to fetch start URLs from..
    REDIS_START_URLS_BATCH_SIZE : int (deprecated by CONCURRENT_REQUESTS)
        Default number of messages to fetch from redis on each attempt.
    REDIS_START_URLS_AS_SET : bool (default: False)
        Use SET operations to retrieve messages from the redis queue. If False,
        the messages are retrieve using the LPOP command.
    REDIS_ENCODING : str (default: "utf-8")
        Default encoding to use when decoding messages from redis queue.

    """

    @classmethod
    def from_crawler(cls, crawler, *args, **kwargs):
        """Create a spider and initialize its Redis queue and idle backoff."""
        obj = super().from_crawler(crawler, *args, **kwargs)
        obj._setup_idle_backoff(crawler)
        obj.setup_redis(crawler)
        return obj


class RedisCrawlSpider(RedisMixin, CrawlSpider):
    """Spider that reads urls from redis queue when idle.

    Attributes
    ----------
    redis_key : str (default: REDIS_START_URLS_KEY)
        Redis key where to fetch start URLs from..
    redis_batch_size : int (default: CONCURRENT_REQUESTS)
        Number of messages to fetch from redis on each attempt.
    redis_encoding : str (default: REDIS_ENCODING)
        Encoding to use when decoding messages from redis queue.

    Crawl Spider Settings
    ---------------------
    REDIS_START_URLS_KEY : str (default: "<spider.name>:start_urls")
        Default Redis key where to fetch start URLs from..
    REDIS_START_URLS_BATCH_SIZE : int (deprecated by CONCURRENT_REQUESTS)
        Default number of messages to fetch from redis on each attempt.
    REDIS_START_URLS_AS_SET : bool (default: True)
        Use SET operations to retrieve messages from the redis queue.
    REDIS_ENCODING : str (default: "utf-8")
        Default encoding to use when decoding messages from redis queue.

    """

    @classmethod
    def from_crawler(cls, crawler, *args, **kwargs):
        """Create a spider and initialize its Redis queue and idle backoff."""
        obj = super().from_crawler(crawler, *args, **kwargs)
        obj._setup_idle_backoff(crawler)
        obj.setup_redis(crawler)
        return obj
