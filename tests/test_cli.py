import json
from scraper.cli import render_output
from scraper.result import ScrapeResult


def test_render_markdown_default():
    r = ScrapeResult(url="https://x.com", markdown="# hi", tier=1, status=200)
    out = render_output(r, fmt="markdown")
    assert out == "# hi"


def test_render_json():
    r = ScrapeResult(url="https://x.com", markdown="# hi", tier=2, status=200)
    out = render_output(r, fmt="json")
    data = json.loads(out)
    assert data["tier"] == 2
    assert data["url"] == "https://x.com"
    assert data["markdown"] == "# hi"
