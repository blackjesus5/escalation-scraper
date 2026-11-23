from scraper.result import ScrapeResult, BlockedError
from scraper.gate import Verdict, classify
from scraper.parse import html_to_markdown


class BrowserTier:
    """Tier 2: real Chromium via Crawlee's PlaywrightCrawler. Runs JS,
    rotates fingerprints. Used when tier 1 is blocked or the page is JS-rendered."""

    tier = 2

    def __init__(self, render_fn=None):
        self._render_fn = render_fn

    async def _real_render(self, url: str):
        from crawlee.crawlers import PlaywrightCrawler, PlaywrightCrawlingContext

        captured: dict = {}
        crawler = PlaywrightCrawler(max_requests_per_crawl=1)

        @crawler.router.default_handler
        async def handler(ctx: PlaywrightCrawlingContext):
            captured["status"] = ctx.response.status if ctx.response else 200
            captured["html"] = await ctx.page.content()

        await crawler.run([url])
        return captured.get("status", 200), captured.get("html", "")

    async def fetch(self, url: str) -> ScrapeResult:
        if self._render_fn is not None:
            status, html = self._render_fn(url)
        else:
            status, html = await self._real_render(url)

        verdict, why = classify(status, html)
        if verdict is not Verdict.OK:
            raise BlockedError(f"tier2 {verdict.value}: {why} (status={status})",
                               status=status, verdict=verdict)

        return ScrapeResult(url=url, markdown=html_to_markdown(html),
                            tier=self.tier, status=status, html=html)
