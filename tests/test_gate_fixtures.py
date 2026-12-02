"""The gate against real saved responses (tests/fixtures/, captured 2026-12-02
with tier 0 / tier 1). Refresh them when Cloudflare or a site changes its pages."""
from pathlib import Path

import pytest

from scraper.gate import Verdict, classify

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.mark.parametrize("name,status,ran_js,expected", [
    ("cloudflare_challenge", 403, False, Verdict.CHALLENGE),   # scrapingcourse.com, tier 0
    ("medium_challenge", 403, False, Verdict.CHALLENGE),       # medium.com, tier 0
    ("cloudflare_solved", 200, True, Verdict.OK),              # same page after tier 1 solved it
    ("antibot_solved", 200, True, Verdict.OK),
    ("reddit_subreddit", 200, False, Verdict.OK),              # big real page, scripts trimmed
    ("spa_shell_quotes", 200, False, Verdict.INCOMPLETE),      # data only inside a <script>
    # Header/footer text passes the 100-char check, but the page asks for JavaScript
    # and tier 0 can't run it. After tier 1 renders it the phrase is still there,
    # next to the products, so the rule must not apply to browser tiers.
    ("spa_shell_products", 200, False, Verdict.INCOMPLETE),
    ("spa_rendered_products", 200, True, Verdict.OK),
])
def test_gate_on_real_pages(name, status, ran_js, expected):
    html = (FIXTURES / f"{name}.html").read_text(encoding="utf-8")
    assert classify(status, html, ran_js=ran_js)[0] is expected
