from scraper.ops.proxies import ProxyPool


def test_empty_pool_returns_none():
    assert ProxyPool([]).next() is None


def test_round_robin_cycles():
    pool = ProxyPool(["http://a", "http://b"])
    assert [pool.next() for _ in range(4)] == ["http://a", "http://b", "http://a", "http://b"]
