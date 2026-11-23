from dataclasses import dataclass, field


@dataclass
class ScrapeResult:
    url: str
    markdown: str
    tier: int
    status: int
    json: dict | None = None
    meta: dict = field(default_factory=dict)
    html: str | None = None

    @property
    def ok(self) -> bool:
        return bool(self.markdown.strip())


class BlockedError(Exception):
    """Raised by a tier when the site refused it. `verdict` (a gate.Verdict, or
    None for 'generic block') tells the orchestrator which fix to apply;
    `retry_after` is seconds from a Retry-After header; `trace` is filled by the
    orchestrator when every tier failed."""

    def __init__(self, reason: str, status: int = 0, verdict=None, retry_after: float | None = None):
        super().__init__(reason)
        self.reason = reason
        self.status = status
        self.verdict = verdict
        self.retry_after = retry_after
        self.trace: list[dict] = []
