import json
import os
import re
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


_NEXT_DATA = re.compile(r'<script[^>]*\bid="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S | re.I)
_NUXT_DATA = re.compile(r'<script[^>]*\bid="__NUXT_DATA__"[^>]*>(.*?)</script>', re.S | re.I)
_JSON_LD = re.compile(r'<script[^>]*type="application/ld\+json"[^>]*>(.*?)</script>', re.S | re.I)
_INITIAL_STATE = re.compile(r'window\.__INITIAL_STATE__\s*=\s*')

# Keys that carry an app's real page data; JSON-LD alone does not count.
APP_DATA_KEYS = ("next_data", "nuxt_data", "initial_state")


def _json_or_none(text: str):
    try:
        return json.loads(text)
    except ValueError:
        return None


def extract_embedded(html: str) -> dict | None:
    """Data that JS frameworks ship inside the HTML: Next.js __NEXT_DATA__,
    Nuxt 3 __NUXT_DATA__, window.__INITIAL_STATE__, and JSON-LD blocks.
    Returns only the keys found, or None if nothing parsed."""
    found: dict = {}
    for key, rx in (("next_data", _NEXT_DATA), ("nuxt_data", _NUXT_DATA)):
        m = rx.search(html)
        if m:
            data = _json_or_none(m.group(1).strip())
            if data is not None:
                found[key] = data
    ld = [d for d in (_json_or_none(m.group(1).strip()) for m in _JSON_LD.finditer(html))
          if d is not None]
    if ld:
        found["json_ld"] = ld
    m = _INITIAL_STATE.search(html)
    if m:
        try:
            found["initial_state"], _ = json.JSONDecoder().raw_decode(html, m.end())
        except ValueError:
            pass
    return found or None


def embedded_to_markdown(data: dict) -> str:
    return ("# Embedded page data\n\n```json\n"
            + json.dumps(data, indent=2, ensure_ascii=False) + "\n```\n")
