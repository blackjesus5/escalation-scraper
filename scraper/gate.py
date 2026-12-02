"""Classify a fetched response into a Verdict, so the orchestrator can pick the
fix for the layer that failed instead of always escalating."""
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from enum import Enum

from scraper.detect import (BLOCK_STATUSES, CHALLENGE_MARKERS, JS_REQUIRED_MARKERS,
                            MIN_BODY_CHARS, WEAK_MARKER_MAX_TEXT, WEAK_MARKERS, visible_text)


class Verdict(str, Enum):
    OK = "ok"
    INCOMPLETE = "incomplete"      # JS shell / too little text: try embedded data, then a browser
    CHALLENGE = "challenge"        # Cloudflare interstitial / Turnstile: needs a JS tier
    RATE_LIMITED = "rate_limited"  # 429 / 1015: wait, retry the same tier
    BLOCKED_IP = "blocked_ip"      # 1005-1009: the IP or network is banned
    BLOCKED = "blocked"            # any other refusal (403, 1010, 1020, ...)


RATE_LIMIT_CODES = {1015}
IP_BLOCK_CODES = {1005, 1006, 1007, 1008, 1009}
MAX_RETRY_AFTER_S = 300.0
_CF_CODE = re.compile(r'cf-error-code">\s*(\d{4})|error(?:\s+code)?\s*:?\s*(1\d{3})\b')


def cloudflare_error_code(html_lower: str) -> int | None:
    """The Cloudflare 1xxx code on a block page, from the cf-error-code span or
    'Error 1020' / 'error code: 1015' text. Expects lowercased HTML."""
    m = _CF_CODE.search(html_lower)
    if not m:
        return None
    return int(m.group(1) or m.group(2))


def header(headers, name: str):
    """Case-insensitive header lookup that tolerates None."""
    if not headers:
        return None
    for key, value in headers.items():
        if key.lower() == name.lower():
            return value
    return None


def parse_retry_after(value, now: datetime | None = None) -> float | None:
    """Seconds to wait from a Retry-After header (delta-seconds or HTTP date),
    clamped to [0, MAX_RETRY_AFTER_S]. None if absent or unparseable."""
    if value is None:
        return None
    text = str(value).strip()
    try:
        seconds = float(text)
    except ValueError:
        try:
            when = parsedate_to_datetime(text)
        except (TypeError, ValueError):
            return None
        if when.tzinfo is None:
            when = when.replace(tzinfo=timezone.utc)
        seconds = (when - (now or datetime.now(timezone.utc))).total_seconds()
    return max(0.0, min(seconds, MAX_RETRY_AFTER_S))


def classify(status: int, html: str, ran_js: bool = True) -> tuple[Verdict, str]:
    """ran_js=False for tier 0 (no browser): a short page that asks for JavaScript
    is then an unrendered shell, even when its header/footer pass the length check."""
    low = html.lower()
    text = visible_text(html).lower()
    # Only trust a 1xxx code on an error status or a short page: long articles
    # about Cloudflare mention codes too.
    code = cloudflare_error_code(low) if (status >= 400 or len(text) < WEAK_MARKER_MAX_TEXT) else None
    if status == 429 or code in RATE_LIMIT_CODES:
        return Verdict.RATE_LIMITED, f"rate limited (HTTP {status}{f', Cloudflare {code}' if code else ''})"
    if code in IP_BLOCK_CODES:
        return Verdict.BLOCKED_IP, f"Cloudflare error {code}: IP or network banned"
    if code is not None:
        return Verdict.BLOCKED, f"Cloudflare error {code}"
    if any(m in low for m in CHALLENGE_MARKERS):
        return Verdict.CHALLENGE, "Cloudflare challenge page"
    if status in BLOCK_STATUSES:
        return Verdict.BLOCKED, f"HTTP {status}"
    if len(text) < MIN_BODY_CHARS:
        return Verdict.INCOMPLETE, f"only {len(text)} visible characters"
    if len(text) < WEAK_MARKER_MAX_TEXT:
        if not ran_js:
            for marker in JS_REQUIRED_MARKERS:
                if marker in text:
                    return Verdict.INCOMPLETE, f"short page asking to '{marker}'"
        for marker in WEAK_MARKERS:
            if marker in text:
                return Verdict.CHALLENGE, f"short page mentioning '{marker}'"
    return Verdict.OK, "real page"
