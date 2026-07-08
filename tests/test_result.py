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
