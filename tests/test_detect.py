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
