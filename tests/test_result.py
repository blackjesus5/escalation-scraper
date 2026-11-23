from scraper.result import ScrapeResult, BlockedError

def test_result_holds_markdown_and_tier():
    r = ScrapeResult(url="https://x.com", markdown="# hi", tier=1, status=200)
    assert r.markdown == "# hi"
    assert r.tier == 1
    assert r.ok is True

def test_result_not_ok_when_empty():
    r = ScrapeResult(url="https://x.com", markdown="", tier=1, status=200)
    assert r.ok is False

def test_blocked_error_carries_status():
    err = BlockedError("cloudflare", status=403)
    assert err.status == 403


def test_result_defaults_html_none():
    from scraper.result import ScrapeResult
    r = ScrapeResult(url="u", markdown="m", tier=1, status=200)
    assert r.html is None


from scraper.gate import Verdict


def test_blocked_error_defaults():
    e = BlockedError("nope", status=403)
    assert e.verdict is None
    assert e.retry_after is None
    assert e.trace == []


def test_blocked_error_carries_verdict_and_retry_after():
    e = BlockedError("slow", status=429, verdict=Verdict.RATE_LIMITED, retry_after=7.0)
    assert e.verdict is Verdict.RATE_LIMITED
    assert e.retry_after == 7.0
