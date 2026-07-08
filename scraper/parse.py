import os
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from markitdown import MarkItDown
from scrapling import Selector

_md = MarkItDown()


def bytes_to_markdown(data: bytes, filename_hint: str) -> str:
    """Convert raw document bytes (PDF/DOCX/XLSX/...) to Markdown via markitdown.
    filename_hint supplies the extension markitdown uses to pick a converter."""
    ext = Path(urlparse(filename_hint).path).suffix or ".bin"
    tmp = tempfile.NamedTemporaryFile(suffix=ext, delete=False)
    try:
        tmp.write(data)
        tmp.close()
        return _md.convert(tmp.name).text_content
    finally:
        try:
            os.unlink(tmp.name)
        except OSError:
            pass


def html_to_markdown(html: str) -> str:
    """Convert an HTML string to clean Markdown via markitdown (via a unique temp .html)."""
    return bytes_to_markdown(html.encode("utf-8"), "page.html")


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
