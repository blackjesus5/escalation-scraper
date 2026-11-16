from scraper.detect import is_blocked, is_binary

def test_blocked_on_403():
    assert is_blocked(status=403, html="<html></html>") is True

def test_blocked_on_cloudflare_challenge_text():
    html = "<title>Just a moment...</title>"
    assert is_blocked(status=200, html=html) is True

def test_blocked_on_near_empty_body():
    assert is_blocked(status=200, html="<html><body></body></html>") is True

def test_not_blocked_on_real_page():
    html = "<html><body>" + "content " * 200 + "</body></html>"
    assert is_blocked(status=200, html=html) is False

def test_binary_by_content_type():
    assert is_binary("application/pdf", "https://x.com/a") is True

def test_binary_by_extension():
    assert is_binary("", "https://x.com/report.docx") is True

def test_not_binary_html():
    assert is_binary("text/html", "https://x.com/page") is False


ARTICLE = "<p>" + "Real article text about mountain huts. " * 60 + "</p>"

def test_recaptcha_badge_on_real_page_not_blocked():
    # Medium ships .grecaptcha-badge CSS on every article page.
    html = ("<html><head><style>.grecaptcha-badge{visibility:hidden}</style></head>"
            "<body>" + ARTICLE + "</body></html>")
    assert is_blocked(status=200, html=html) is False

def test_recaptcha_script_on_real_page_not_blocked():
    # Reddit loads gstatic recaptcha on normal thread pages.
    html = ('<html><head><script src="https://www.gstatic.com/recaptcha/releases/x/recaptcha__en.js">'
            "</script></head><body>" + ARTICLE + "</body></html>")
    assert is_blocked(status=200, html=html) is False

def test_article_mentioning_access_denied_not_blocked():
    html = "<html><body>" + ARTICLE + "<p>Cloudflare shows Access denied (1020).</p></body></html>"
    assert is_blocked(status=200, html=html) is False

def test_article_quoting_just_a_moment_in_body_not_blocked():
    html = "<html><body>" + ARTICLE + "<p>You get a 'Just a moment...' page.</p></body></html>"
    assert is_blocked(status=200, html=html) is False

def test_cloudflare_jsd_script_on_real_page_not_blocked():
    html = ('<html><body>' + ARTICLE +
            '<script src="/cdn-cgi/challenge-platform/scripts/jsd/main.js"></script></body></html>')
    assert is_blocked(status=200, html=html) is False

def test_short_access_denied_page_blocked():
    html = "<html><body><h1>Access denied</h1><p>" + "x" * 300 + "</p></body></html>"
    assert is_blocked(status=200, html=html) is True

def test_short_turnstile_page_blocked():
    html = ('<html><body><p>Verify you are human by completing the action below. ' + "x" * 250 +
            '</p><script src="https://challenges.cloudflare.com/turnstile/v0/api.js"></script></body></html>')
    assert is_blocked(status=200, html=html) is True

def test_cf_chl_opt_blocks_even_with_text():
    html = "<html><body>" + ARTICLE + "<script>window._cf_chl_opt={cType:'managed'}</script></body></html>"
    assert is_blocked(status=200, html=html) is True

def test_attention_required_title_blocked():
    html = "<html><head><title>Attention Required! | Cloudflare</title></head><body>" + ARTICLE + "</body></html>"
    assert is_blocked(status=200, html=html) is True

def test_spa_shell_with_big_script_blocked():
    # lots of bytes, almost no visible text: JS-rendered shell
    html = "<html><body><div id=root></div><script>" + "var a=1;" * 2000 + "</script></body></html>"
    assert is_blocked(status=200, html=html) is True

def test_tiny_real_page_not_blocked():
    # example.com / a solved-challenge landing page: ~120-170 visible chars
    html = ("<html><head><title>Example Domain</title></head><body><h1>Example Domain</h1>"
            "<p>This domain is for use in documentation examples without needing permission. "
            "Avoid use in operations.</p><a href='https://iana.org'>Learn more</a></body></html>")
    assert is_blocked(status=200, html=html) is False

def test_solved_challenge_page_with_leftover_turnstile_script_not_blocked():
    # scrapingcourse.com after solve_cloudflare: ~120 visible chars + turnstile script tag
    html = ('<html><head><title>Cloudflare Challenge - ScrapingCourse.com</title>'
            '<script src="https://challenges.cloudflare.com/turnstile/v0/api.js"></script></head>'
            "<body><h1>Cloudflare Challenge</h1><p>You bypassed the Cloudflare challenge! "
            "This page is protected for scraping practice and test runs.</p></body></html>")
    assert is_blocked(status=200, html=html) is False
