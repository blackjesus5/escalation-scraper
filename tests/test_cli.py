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
