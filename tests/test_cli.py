import pytest
from scraper.config import Settings
import json
from scraper.cli import render_output, _build_extract_schema, main
from scraper.result import ScrapeResult


def test_render_markdown_default():
    r = ScrapeResult(url="https://x.com", markdown="# hi", tier=1, status=200)
    out = render_output(r, fmt="markdown")
    assert out == "# hi"


def test_build_extract_schema_has_requested_fields():
    Model = _build_extract_schema(["name", "price"])
    inst = Model(name="Widget", price="$9.99")
    assert inst.model_dump() == {"name": "Widget", "price": "$9.99"}


def test_extract_without_agent_tier_errors(capsys):
    # agent disabled -> --extract should refuse with exit code 2 (no network call)
    from scraper.config import Settings
    s = Settings(_env_file=None, enable_agent=False)
    rc = main(["https://x.com", "--extract", "name,price"], settings=s)
    assert rc == 2
    assert "agent tier" in capsys.readouterr().err.lower()


def test_render_json():
    r = ScrapeResult(url="https://x.com", markdown="# hi", tier=2, status=200)
    out = render_output(r, fmt="json")
    data = json.loads(out)
    assert data["tier"] == 2
    assert data["url"] == "https://x.com"
    assert data["markdown"] == "# hi"


from scraper.cli import _parse_css_selectors

def test_parse_css_selectors():
    assert _parse_css_selectors("price=.price,title=#name") == {"price": ".price", "title": "#name"}

def test_parse_css_selectors_skips_malformed():
    assert _parse_css_selectors("price=.price,garbage,x=.y") == {"price": ".price", "x": ".y"}


from scraper.cli import _read_urls

def test_read_urls_from_lines(tmp_path):
    f = tmp_path / "urls.txt"
    f.write_text("https://a.com\n\nhttps://b.com\n# comment\n")
    assert _read_urls(str(f)) == ["https://a.com", "https://b.com"]


from scraper.cli import _safe_filename, _crawl_record

def test_safe_filename_unique_and_safe():
    a = _safe_filename("https://x.com/a?q=1")
    b = _safe_filename("https://x.com/b")
    assert a != b
    assert "/" not in a and "?" not in a
    # deterministic
    assert a == _safe_filename("https://x.com/a?q=1")

def test_crawl_record_without_css():
    r = ScrapeResult(url="https://x.com", markdown="# hi", tier=1, status=200)
    assert _crawl_record(r, None) == {
        "url": "https://x.com", "tier": 1, "status": 200, "markdown": "# hi"}

def test_crawl_record_with_css_extracts_fields():
    html = '<div class="price">$9.99</div>'
    r = ScrapeResult(url="https://x.com", markdown="x", tier=1, status=200, html=html)
    rec = _crawl_record(r, {"price": ".price"})
    assert rec["fields"] == {"price": "$9.99"}

def test_crawl_writes_files(tmp_path, monkeypatch):
    # stub the Crawler so no network runs; verify --out writes md + jsonl
    import scraper.cli as cli
    from scraper.config import Settings

    async def fake_crawl(self, urls):
        for u in urls:
            yield ScrapeResult(url=u, markdown=f"# {u}", tier=1, status=200)

    monkeypatch.setattr("scraper.crawl.Crawler.crawl", fake_crawl)
    monkeypatch.setattr(cli, "build_orchestrator", lambda s: object())

    urls_file = tmp_path / "urls.txt"
    urls_file.write_text("https://x.com/a\nhttps://x.com/b\n")
    out_dir = tmp_path / "out"

    s = Settings(_env_file=None)
    rc = cli.main(["--crawl", str(urls_file), "--out", str(out_dir)], settings=s)
    assert rc == 0
    jsonl = (out_dir / "results.jsonl").read_text().strip().splitlines()
    assert len(jsonl) == 2
    mds = list(out_dir.glob("*.md"))
    assert len(mds) == 2


def test_cli_prints_trace_on_failure(monkeypatch, capsys):
    from scraper import cli
    from scraper.config import Settings
    from scraper.result import BlockedError

    class FailingOrch:
        async def scrape(self, url):
            err = BlockedError("all tiers failed after [0, 1]", status=403)
            err.trace = [
                {"tier": 0, "verdict": "challenge", "reason": "Cloudflare challenge page", "seconds": 1.2},
                {"tier": 1, "verdict": "blocked", "reason": "HTTP 403", "seconds": 14.0},
            ]
            raise err

    monkeypatch.setattr(cli, "build_orchestrator", lambda s: FailingOrch())
    rc = cli.main(["https://x.com"], settings=Settings(_env_file=None))
    err = capsys.readouterr().err
    assert rc == 1
    assert "tier 0: challenge - Cloudflare challenge page (1.2s)" in err
    assert "tier 1: blocked - HTTP 403 (14.0s)" in err


def test_discover_prints_one_url_per_line(monkeypatch, capsys):
    async def fake_discover(site, limit=1000):
        assert site == "x.com" and limit == 5
        return ["https://x.com/a", "https://x.com/b"]
    monkeypatch.setattr("scraper.ops.discover.discover", fake_discover)
    assert main(["--discover", "x.com", "--limit", "5"], settings=Settings(_env_file=None)) == 0
    assert capsys.readouterr().out == "https://x.com/a\nhttps://x.com/b\n"


def test_wayback_flag_turns_on_the_fallback(monkeypatch):
    seen = {}
    def fake_build(settings):
        seen["wayback"] = settings.wayback
        raise SystemExit(0)
    monkeypatch.setattr("scraper.cli.build_orchestrator", fake_build)
    with pytest.raises(SystemExit):
        main(["https://x.com", "--wayback"], settings=Settings(_env_file=None))
    assert seen["wayback"] is True
