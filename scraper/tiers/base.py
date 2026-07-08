from typing import Protocol
from scraper.result import ScrapeResult


class Fetcher(Protocol):
    tier: int
    async def fetch(self, url: str) -> ScrapeResult: ...
