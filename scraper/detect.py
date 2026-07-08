BLOCK_STATUSES = {401, 403, 407, 429, 503}
CHALLENGE_MARKERS = (
    "just a moment",
    "checking your browser",
    "cf-challenge",
    "captcha",
    "access denied",
)
BINARY_TYPES = ("application/pdf", "application/msword",
                "application/vnd.openxmlformats", "application/vnd.ms-")
BINARY_EXTS = (".pdf", ".doc", ".docx", ".ppt", ".pptx", ".xls", ".xlsx")
MIN_BODY_CHARS = 200


def is_blocked(status: int, html: str) -> bool:
    if status in BLOCK_STATUSES:
        return True
    low = html.lower()
    if any(m in low for m in CHALLENGE_MARKERS):
        return True
    # strip tags cheaply; near-empty body means JS-rendered or blocked
    text = "".join(c for c in html if c not in "<>").strip()
    if len(text) < MIN_BODY_CHARS:
        return True
    return False


def is_binary(content_type: str, url: str) -> bool:
    ct = content_type.lower()
    if any(ct.startswith(t) for t in BINARY_TYPES):
        return True
    path = url.split("?")[0].lower()
    return path.endswith(BINARY_EXTS)
