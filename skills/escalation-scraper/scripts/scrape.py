#!/usr/bin/env python3
"""Fetch a web page as clean Markdown or JSON, getting through bot protection.

Standalone core of escalation-scraper (https://github.com/blackjesus5/escalation-scraper,
MIT license), packaged as one file for AI agent skills:

  tier 0  HTTP with Chrome's TLS/HTTP2 fingerprint (curl_cffi). Fast, no browser.
          Reads the data JavaScript sites embed in their HTML (__NEXT_DATA__ ...).
  tier 1  Stealth Chromium with Cloudflare's challenge solver (Scrapling), used only
          when tier 0 is refused and Scrapling is installed.

Every response gets a verdict: ok, incomplete, challenge, rate_limited, blocked_ip,
blocked. A rate limit waits and retries; anything else moves to the next tier.

Usage:
  python scrape.py URL                    # Markdown to stdout
  python scrape.py URL --format json      # url, tier, status, markdown, json, trace
  python scrape.py URL --no-browser       # tier 0 only

Install:  pip install curl_cffi "markitdown[pdf]"
Optional: pip install "scrapling[fetchers]" && scrapling install   (enables tier 1)
Exit codes: 0 page returned, 1 every tier refused (trace on stderr), 2 missing package.
"""
import argparse
import json
import os
import re
import sys
import tempfile
import time

# ---- the gate (same rules as scraper/gate.py and scraper/detect.py) ----------

BLOCK_STATUSES = {401, 403, 407, 429, 503}
CHALLENGE_MARKERS = ("cf_chl_opt", "cf-browser-verification", "<title>just a moment",
                     "<title>attention required! | cloudflare")
WEAK_MARKERS = ("captcha", "access denied", "checking your browser", "verify you are human")
JS_REQUIRED_MARKERS = ("enable javascript", "javascript is required", "requires javascript",
                       "javascript is disabled", "javascript must be enabled",
                       "turn on javascript")
WEAK_MARKER_MAX_TEXT = 1500
MIN_BODY_CHARS = 100
RATE_LIMIT_CODES = {1015}
IP_BLOCK_CODES = {1005, 1006, 1007, 1008, 1009}
MAX_WAIT_S = 60          # longest Retry-After this script honours
BINARY_TYPES = ("application/pdf", "application/msword",
                "application/vnd.openxmlformats", "application/vnd.ms-")
BINARY_EXTS = (".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx")

_NON_VISIBLE = re.compile(r"<(script|style|noscript|template)\b.*?</\1\s*>", re.S | re.I)
_TAG = re.compile(r"<[^>]+>")
_CF_CODE = re.compile(r'cf-error-code">\s*(\d{4})|error(?:\s+code)?\s*:?\s*(1\d{3})\b')


def visible_text(html: str) -> str:
    return " ".join(_TAG.sub(" ", _NON_VISIBLE.sub(" ", html)).split())


def classify(status: int, html: str, ran_js: bool = True) -> tuple[str, str]:
    """(verdict, reason). ran_js=False for plain HTTP, where a short page asking
    for JavaScript is an unrendered shell."""
    low = html.lower()
    text = visible_text(html).lower()
    code = None
    if status >= 400 or len(text) < WEAK_MARKER_MAX_TEXT:
        m = _CF_CODE.search(low)
        code = int(m.group(1) or m.group(2)) if m else None
    if status == 429 or code in RATE_LIMIT_CODES:
        return "rate_limited", f"rate limited (HTTP {status}{f', Cloudflare {code}' if code else ''})"
    if code in IP_BLOCK_CODES:
        return "blocked_ip", f"Cloudflare error {code}: IP or network banned"
    if code is not None:
        return "blocked", f"Cloudflare error {code}"
    if any(m in low for m in CHALLENGE_MARKERS):
        return "challenge", "Cloudflare challenge page"
    if status in BLOCK_STATUSES:
        return "blocked", f"HTTP {status}"
    if len(text) < MIN_BODY_CHARS:
        return "incomplete", f"only {len(text)} visible characters"
    if len(text) < WEAK_MARKER_MAX_TEXT:
        if not ran_js:
            for marker in JS_REQUIRED_MARKERS:
                if marker in text:
                    return "incomplete", f"short page asking to '{marker}'"
        for marker in WEAK_MARKERS:
            if marker in text:
                return "challenge", f"short page mentioning '{marker}'"
    return "ok", "real page"


def is_binary(content_type: str, url: str) -> bool:
    ct = (content_type or "").lower()
    return any(ct.startswith(t) for t in BINARY_TYPES) or url.split("?")[0].lower().endswith(BINARY_EXTS)


# ---- embedded data (same rules as scraper/parse.py) ---------------------------

_NEXT = re.compile(r'<script[^>]*\bid="__NEXT_DATA__"[^>]*>(.*?)</script>', re.S | re.I)
_NUXT = re.compile(r'<script[^>]*\bid="__NUXT_DATA__"[^>]*>(.*?)</script>', re.S | re.I)
_STATE = re.compile(r'window\.__INITIAL_STATE__\s*=\s*')
APP_DATA_KEYS = ("next_data", "nuxt_data", "initial_state")


def extract_embedded(html: str) -> dict | None:
    found = {}
    for key, rx in (("next_data", _NEXT), ("nuxt_data", _NUXT)):
        m = rx.search(html)
        if m:
            try:
                found[key] = json.loads(m.group(1).strip())
            except ValueError:
                pass
    m = _STATE.search(html)
    if m:
        try:
            found["initial_state"], _ = json.JSONDecoder().raw_decode(html, m.end())
        except ValueError:
            pass
    return found or None


# ---- conversion and fetching -------------------------------------------------

def to_markdown(data: bytes, ext: str) -> str:
    from markitdown import MarkItDown
    tmp = tempfile.NamedTemporaryFile(suffix=ext, delete=False)
    try:
        tmp.write(data)
        tmp.close()
        return MarkItDown().convert(tmp.name).text_content
    finally:
        os.unlink(tmp.name)


def fetch_http(url: str, timeout: float):
    from curl_cffi import requests
    r = requests.get(url, impersonate="chrome", timeout=timeout, allow_redirects=True)
    return r.status_code, dict(r.headers), r.content


def fetch_browser(url: str):
    from scrapling.fetchers import StealthyFetcher
    r = StealthyFetcher.fetch(url, solve_cloudflare=True, headless=True)
    return r.status, dict(r.headers or {}), (r.html_content or "").encode("utf-8")


def _retry_after(headers: dict) -> float:
    for k, v in headers.items():
        if k.lower() == "retry-after":
            try:
                return max(0.0, min(float(v), MAX_WAIT_S))
            except ValueError:
                return 5.0
    return 5.0


def attempt(tier: int, url: str, timeout: float) -> tuple[dict | None, dict]:
    """One tier, with one wait-and-retry on a rate limit. Returns (result, step)."""
    for waited in (False, True):
        started = time.monotonic()
        try:
            status, headers, body = fetch_http(url, timeout) if tier == 0 else fetch_browser(url)
        except ImportError:
            raise
        except Exception as e:  # network error, browser crash: this tier failed
            return None, {"tier": tier, "verdict": "error", "reason": f"{type(e).__name__}: {e}"[:200],
                          "seconds": round(time.monotonic() - started, 1)}
        step = {"tier": tier, "seconds": round(time.monotonic() - started, 1)}
        ct = next((v for k, v in headers.items() if k.lower() == "content-type"), "")
        if tier == 0 and status < 400 and is_binary(ct, url):
            ext = os.path.splitext(url.split("?")[0])[1] or ".pdf"
            return ({"url": url, "tier": 0, "status": status, "markdown": to_markdown(body, ext),
                     "json": None}, {**step, "verdict": "ok", "reason": "document"})
        html = body.decode("utf-8", "replace")
        verdict, why = classify(status, html, ran_js=(tier != 0))
        step.update(verdict=verdict, reason=why)
        if verdict == "ok":
            return ({"url": url, "tier": tier, "status": status,
                     "markdown": to_markdown(body, ".html"), "json": None}, step)
        if verdict == "incomplete" and tier == 0:
            data = extract_embedded(html)
            if data and any(k in data for k in APP_DATA_KEYS):
                md = "# Embedded page data\n\n```json\n" + json.dumps(data, indent=2, ensure_ascii=False) + "\n```\n"
                return ({"url": url, "tier": 0, "status": status, "markdown": md, "json": data},
                        {**step, "verdict": "ok", "reason": "embedded page data"})
        if verdict == "rate_limited" and not waited:
            time.sleep(_retry_after(headers))
            continue
        return None, step
    return None, step


def scrape(url: str, use_browser: bool = True, timeout: float = 30.0) -> tuple[dict | None, list]:
    trace = []
    for tier in (0, 1) if use_browser else (0,):
        if tier == 1:
            try:
                import scrapling.fetchers  # noqa: F401
            except ImportError:
                trace.append({"tier": 1, "verdict": "skipped", "seconds": 0,
                              "reason": 'Scrapling not installed: pip install "scrapling[fetchers]" && scrapling install'})
                break
        result, step = attempt(tier, url, timeout)
        trace.append(step)
        if result:
            result["trace"] = trace
            return result, trace
        if step["verdict"] == "blocked_ip":
            break       # the browser tier uses the same IP; it would be banned too
    return None, trace


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("url")
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p.add_argument("--no-browser", action="store_true", help="tier 0 only (no stealth browser)")
    p.add_argument("--timeout", type=float, default=30.0, help="seconds per HTTP request")
    args = p.parse_args(argv)
    try:
        result, trace = scrape(args.url, use_browser=not args.no_browser, timeout=args.timeout)
    except ImportError as e:
        print(f"Missing package ({e.name}). Install: pip install curl_cffi \"markitdown[pdf]\"", file=sys.stderr)
        return 2
    if result is None:
        print(f"Could not fetch {args.url}. Attempts:", file=sys.stderr)
        for s in trace:
            print(f"  tier {s['tier']}: {s['verdict']} - {s['reason']} ({s['seconds']}s)", file=sys.stderr)
        return 1
    if args.format == "json":
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(result["markdown"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
