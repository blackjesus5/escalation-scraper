"""The standalone skill script (skills/escalation-scraper/scripts/scrape.py) must
judge pages exactly like the package, and fail cleanly."""
import importlib.util
from pathlib import Path

import pytest

from scraper.gate import classify

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "skill_scrape", ROOT / "skills/escalation-scraper/scripts/scrape.py")
skill = importlib.util.module_from_spec(spec)
spec.loader.exec_module(skill)

FIXTURES = sorted((ROOT / "tests/fixtures").glob("*.html"))


@pytest.mark.parametrize("path", FIXTURES, ids=lambda p: p.stem)
@pytest.mark.parametrize("status", [200, 403])
@pytest.mark.parametrize("ran_js", [True, False])
def test_skill_gate_matches_package_on_real_pages(path, status, ran_js):
    html = path.read_text(encoding="utf-8")
    verdict, reason = classify(status, html, ran_js=ran_js)
    assert skill.classify(status, html, ran_js=ran_js) == (verdict.value, reason)


@pytest.mark.parametrize("status,html", [
    (429, ""),
    (403, '<span class="cf-error-code">1006</span>'),
    (403, "error code: 1015"),
    (403, "<p>Error 1020</p>"),
])
def test_skill_gate_matches_package_on_error_codes(status, html):
    verdict, reason = classify(status, html)
    assert skill.classify(status, html) == (verdict.value, reason)


def test_tier0_answers_js_shell_from_embedded_data(monkeypatch):
    shell = ('<html><body><div id="__next"></div><script id="__NEXT_DATA__" type="application/json">'
             '{"props":{"pageProps":{"title":"Hut list"}}}</script></body></html>')
    monkeypatch.setattr(skill, "fetch_http", lambda url, timeout: (200, {}, shell.encode()))
    result, trace = skill.scrape("https://x.com", use_browser=False)
    assert result["tier"] == 0
    assert result["json"]["next_data"]["props"]["pageProps"]["title"] == "Hut list"
    assert trace[0]["reason"] == "embedded page data"


def test_rate_limit_waits_once_then_succeeds(monkeypatch):
    pages = iter([(429, {"Retry-After": "0"}, b""),
                  (200, {}, ("<html><body>" + "real words " * 30 + "</body></html>").encode())])
    monkeypatch.setattr(skill, "fetch_http", lambda url, timeout: next(pages))
    monkeypatch.setattr(skill.time, "sleep", lambda s: None)
    result, trace = skill.scrape("https://x.com", use_browser=False)
    assert result["tier"] == 0 and "real words" in result["markdown"]


def test_ip_ban_does_not_start_the_browser(monkeypatch, capsys):
    ban = '<span class="cf-error-code">1006</span>'
    monkeypatch.setattr(skill, "fetch_http", lambda url, timeout: (403, {}, ban.encode()))
    monkeypatch.setattr(skill, "fetch_browser", lambda url: pytest.fail("browser must not run"))
    assert skill.main(["https://x.com"]) == 1
    assert "tier 0: blocked_ip" in capsys.readouterr().err


def test_network_error_is_a_trace_step(monkeypatch):
    def boom(url, timeout):
        raise OSError("connection timed out")
    monkeypatch.setattr(skill, "fetch_http", boom)
    result, trace = skill.scrape("https://x.com", use_browser=False)
    assert result is None and trace[0]["verdict"] == "error"
