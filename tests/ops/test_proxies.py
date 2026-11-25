from scraper.ops.proxies import ProxyPool


def test_empty_pool_gives_no_identity():
    pool = ProxyPool([])
    assert pool.identity("https://x.com") == {}
    assert pool.rotate("https://x.com") is False


def test_country_tag_is_stripped_and_sets_locale_and_timezone():
    pool = ProxyPool(["http://u:p@1.2.3.4:80#de"])
    assert pool.identity("https://x.com") == {
        "proxy": "http://u:p@1.2.3.4:80", "locale": "de-DE", "timezone_id": "Europe/Berlin"}


def test_untagged_or_unknown_country_gives_proxy_only():
    assert ProxyPool(["http://a"]).identity("https://x.com") == {"proxy": "http://a"}
    assert ProxyPool(["http://a#zz"]).identity("https://x.com") == {"proxy": "http://a"}


def test_same_site_keeps_same_proxy_including_subdomains_and_runs():
    entries = [f"http://p{i}" for i in range(10)]
    a = ProxyPool(entries).identity("https://www.reddit.com/r/x")["proxy"]
    assert ProxyPool(entries).identity("https://reddit.com/other")["proxy"] == a
    assert ProxyPool(entries).identity("https://old.reddit.com/")["proxy"] == a


def test_sites_spread_over_the_pool():
    pool = ProxyPool([f"http://p{i}" for i in range(10)])
    used = {pool.identity(f"https://site{i}.com")["proxy"] for i in range(30)}
    assert len(used) > 3


def test_rotate_moves_only_that_site_to_another_proxy():
    pool = ProxyPool(["http://a", "http://b", "http://c"])
    before = pool.identity("https://x.com")["proxy"]
    other = pool.identity("https://y.com")["proxy"]
    assert pool.rotate("https://x.com") is True
    assert pool.identity("https://x.com")["proxy"] != before
    assert pool.identity("https://y.com")["proxy"] == other


def test_rotate_with_one_proxy_is_pointless():
    assert ProxyPool(["http://a"]).rotate("https://x.com") is False
