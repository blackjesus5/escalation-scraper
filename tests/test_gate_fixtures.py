"""The gate against real saved responses (tests/fixtures/, captured 2026-12-02
with tier 0 / tier 1). Refresh them when Cloudflare or a site changes its pages."""
from pathlib import Path

import pytest

from scraper.gate import Verdict, classify

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize("name,status,expected", [
    ("cloudflare_challenge", 403, Verdict.CHALLENGE),   # scrapingcourse.com, tier 0
    ("medium_challenge", 403, Verdict.CHALLENGE),       # medium.com, tier 0
    ("cloudflare_solved", 200, Verdict.OK),             # same page after tier 1 solved it
    ("antibot_solved", 200, Verdict.OK),
    ("reddit_subreddit", 200, Verdict.OK),              # big real page, scripts trimmed
    ("spa_shell_quotes", 200, Verdict.INCOMPLETE),      # data only inside a <script>
    pytest.param("spa_shell_products", 200, Verdict.INCOMPLETE, marks=pytest.mark.xfail(
        strict=True, reason="known gate miss: header/footer text passes the 100-char check, "
                            "products are rendered by JS")),
])
def test_gate_on_real_pages(name, status, expected):
    html = (FIXTURES / f"{name}.html").read_text(encoding="utf-8")
    assert classify(status, html)[0] is expected
