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
    """Raised by a tier when the site refused it. Signals the orchestrator to escalate."""

    def __init__(self, reason: str, status: int = 0):
        super().__init__(reason)
        self.reason = reason
        self.status = status
