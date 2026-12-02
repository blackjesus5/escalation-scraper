from datetime import datetime, timedelta, timezone
from email.utils import format_datetime

from scraper.gate import Verdict, classify, cloudflare_error_code, header, parse_retry_after

ARTICLE = "<p>" + "Real article text about mountain huts. " * 60 + "</p>"


def test_real_page_is_ok():
    v, _ = classify(200, "<html><body>" + ARTICLE + "</body></html>")
    assert v is Verdict.OK


def test_recaptcha_badge_page_is_ok():
    html = "<style>.grecaptcha-badge{visibility:hidden}</style><body>" + ARTICLE + "</body>"
    assert classify(200, html)[0] is Verdict.OK


def test_http_429_is_rate_limited():
    v, reason = classify(429, "<html><body>slow down</body></html>")
    assert v is Verdict.RATE_LIMITED
    assert "429" in reason


def test_cloudflare_1015_is_rate_limited():
    html = "<html><body><h1>Error 1015</h1><p>You are being rate limited.</p></body></html>"
    assert classify(403, html)[0] is Verdict.RATE_LIMITED


def test_cloudflare_1006_is_ip_block():
    html = '<html><body><span class="cf-error-code">1006</span> Access denied</body></html>'
    v, reason = classify(403, html)
    assert v is Verdict.BLOCKED_IP
    assert "1006" in reason


def test_cloudflare_1020_is_generic_block():
    html = "<html><body>Error 1020 Access denied. The site owner set a firewall rule.</body></html>"
    assert classify(403, html)[0] is Verdict.BLOCKED


def test_article_mentioning_error_code_is_ok():
    # A long 200 page that merely talks about "Error 1015" is not a block page.
    html = "<html><body>" + ARTICLE + "<p>Cloudflare Error 1015 means rate limited.</p></body></html>"
    assert classify(200, html)[0] is Verdict.OK


def test_challenge_page_is_challenge():
    html = "<html><head><title>Just a moment...</title></head><body></body></html>"
    assert classify(403, html)[0] is Verdict.CHALLENGE


def test_cf_chl_opt_on_200_is_challenge():
    html = "<html><body>" + ARTICLE + "<script>window._cf_chl_opt={}</script></body></html>"
    assert classify(200, html)[0] is Verdict.CHALLENGE


def test_plain_403_is_blocked():
    assert classify(403, "<html></html>")[0] is Verdict.BLOCKED


def test_spa_shell_is_incomplete():
    html = "<html><body><div id=root></div><script>" + "x=1;" * 3000 + "</script></body></html>"
    v, reason = classify(200, html)
    assert v is Verdict.INCOMPLETE
    assert "visible" in reason


def test_short_verify_human_page_is_challenge():
    html = "<html><body><p>Verify you are human by completing the action below. " + "x" * 250 + "</p></body></html>"
    assert classify(200, html)[0] is Verdict.CHALLENGE


def test_cloudflare_error_code_reads_span_and_text():
    assert cloudflare_error_code('<span class="cf-error-code">1009</span>') == 1009
    assert cloudflare_error_code("error code: 1015") == 1015
    assert cloudflare_error_code("no code here") is None


def test_retry_after_seconds():
    assert parse_retry_after("30") == 30.0


def test_retry_after_is_capped():
    assert parse_retry_after("9999") == 300.0


def test_retry_after_negative_is_zero():
    assert parse_retry_after("-5") == 0.0


def test_retry_after_http_date():
    now = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    when = format_datetime(now + timedelta(seconds=40), usegmt=True)
    assert parse_retry_after(when, now=now) == 40.0


def test_retry_after_missing_or_garbage():
    assert parse_retry_after(None) is None
    assert parse_retry_after("soon") is None


def test_header_is_case_insensitive():
    assert header({"Retry-After": "5"}, "retry-after") == "5"
    assert header({}, "retry-after") is None
    assert header(None, "retry-after") is None


def _page(body):
    return f"<html><body><header>Shop Home About Contact</header>{body}</body></html>"


def test_short_page_asking_for_javascript_is_incomplete_without_js():
    html = _page("<main><h1>Products</h1><p>Please enable JavaScript to see products. "
                 + "Store hours and shipping info here. " * 3 + "</p></main>")
    assert classify(200, html, ran_js=False)[0] is Verdict.INCOMPLETE


def test_browser_tier_ignores_the_javascript_phrase():
    html = _page("<p>Please enable JavaScript to see products.</p>" + "<p>Hoodie $29</p>" * 10)
    assert classify(200, html)[0] is Verdict.OK                    # ran_js defaults to True


def test_long_page_mentioning_javascript_is_ok_without_js():
    html = _page("<p>" + "An article on why sites ask you to enable JavaScript. " * 40 + "</p>")
    assert classify(200, html, ran_js=False)[0] is Verdict.OK


def test_noscript_notice_alone_still_counts_as_empty():
    html = "<html><body><noscript>You need to enable JavaScript to run this app.</noscript><div id=root></div></body></html>"
    assert classify(200, html, ran_js=False)[0] is Verdict.INCOMPLETE
