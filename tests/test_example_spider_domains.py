import sys
from importlib import import_module
from pathlib import Path

import pytest
from scrapy.utils.test import get_crawler

try:
    from scrapy.downloadermiddlewares.offsite import OffsiteMiddleware
except ImportError:  # Scrapy < 2.11.2
    from scrapy.spidermiddlewares.offsite import OffsiteMiddleware


@pytest.mark.parametrize(
    "module, name",
    [("mycrawler_redis", "MyCrawler"), ("myspider_redis", "MySpider")],
)
def test_example_spider_domains(monkeypatch, module, name):
    examples = Path(__file__).resolve().parents[1] / "example-project"
    monkeypatch.setattr(sys, "path", [str(examples), *sys.path])
    spider_cls = getattr(import_module(f"example.spiders.{module}"), name)
    middleware = OffsiteMiddleware.from_crawler(get_crawler())

    assert middleware.get_host_regex(spider_cls()).search("example.org")

    spider = spider_cls(domain="example.org,,example.net")
    for _ in range(2):
        pattern = middleware.get_host_regex(spider)
        assert pattern.search("sub.example.org")
        assert pattern.search("example.net")
        assert not pattern.search("unlisted.example")
