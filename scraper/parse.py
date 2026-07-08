from pathlib import Path

from markitdown import MarkItDown
from scrapling import Selector

_md = MarkItDown()


def html_to_markdown(html: str) -> str:
    """Convert an HTML string to clean Markdown via markitdown (writes a temp .html)."""
    tmp = Path("/tmp/_scrape_page.html")
    tmp.write_text(html, encoding="utf-8")
    return _md.convert(str(tmp)).text_content


def file_to_markdown(path: str) -> str:
    """Convert a binary doc (PDF/DOCX/XLSX/...) to Markdown."""
    return _md.convert(path).text_content


def extract_fields(html: str, selectors: dict[str, str]) -> dict[str, str | None]:
    """Pull named fields using Scrapling adaptive CSS selectors.

    Scrapling's Selector stores selector context so a later re-scrape can
    re-locate the same element after a site redesign (adaptive=True).
    """
    page = Selector(html, url="", adaptive=True)
    out: dict[str, str | None] = {}
    for name, css in selectors.items():
        els = page.css(css)          # Scrapling 0.4.x: .css() returns a list (no .css_first())
        out[name] = els[0].text.strip() if els else None
    return out
