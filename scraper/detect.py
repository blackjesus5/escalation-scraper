import re

BLOCK_STATUSES = {401, 403, 407, 429, 503}
# Only Cloudflare's challenge/block pages carry these, so they block on any page.
CHALLENGE_MARKERS = (
    "cf_chl_opt",                                # window._cf_chl_opt on challenge pages
    "cf-browser-verification",
    "<title>just a moment",
    "<title>attention required! | cloudflare",   # 1020-style block page
)
# Matched against visible text only, and only on pages with little of it: in raw
# HTML they also appear on normal pages (reCAPTCHA badges, Turnstile/jsd scripts
# left on a solved page, articles about bot protection).
WEAK_MARKERS = (
    "captcha",
    "access denied",
    "checking your browser",
    "verify you are human",
)
WEAK_MARKER_MAX_TEXT = 1500
BINARY_TYPES = ("application/pdf", "application/msword",
                "application/vnd.openxmlformats", "application/vnd.ms-")
BINARY_EXTS = (".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx")
# Visible text on a short page that only means something to a client that did NOT
# run JavaScript (tier 0). Browser-rendered pages may keep the notice next to the
# real content, so browser tiers ignore these.
JS_REQUIRED_MARKERS = ("enable javascript", "javascript is required", "requires javascript",
                       "javascript is disabled", "javascript must be enabled",
                       "turn on javascript")
MIN_BODY_CHARS = 100  # visible chars; real tiny pages (example.com ~170) pass, JS shells score ~0

_NON_VISIBLE = re.compile(r"<(script|style|noscript|template)\b.*?</\1\s*>", re.S | re.I)
_TAG = re.compile(r"<[^>]+>")


def visible_text(html: str) -> str:
    """The text a reader would see: scripts/styles and tags removed, whitespace
    collapsed. An SPA shell or challenge page is near empty."""
    return " ".join(_TAG.sub(" ", _NON_VISIBLE.sub(" ", html)).split())


def is_blocked(status: int, html: str) -> bool:
    """True for anything the gate does not call OK. Kept for callers that only
    need yes/no; tiers use gate.classify() directly."""
    # No cf-mitigated header check: browser fetches report the first (challenge)
    # response's headers even after the challenge is solved.
    from scraper.gate import Verdict, classify  # local import: gate imports this module
    return classify(status, html)[0] is not Verdict.OK


def is_binary(content_type: str, url: str) -> bool:
    ct = content_type.lower()
    if any(ct.startswith(t) for t in BINARY_TYPES):
        return True
    path = url.split("?")[0].lower()
    return path.endswith(BINARY_EXTS)
