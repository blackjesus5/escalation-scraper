import argparse
import asyncio
import json
import sys

from scraper.config import Settings
from scraper.orchestrator import build_orchestrator
from scraper.result import ScrapeResult, BlockedError


def render_output(r: ScrapeResult, fmt: str) -> str:
    if fmt == "json":
        return json.dumps(
            {"url": r.url, "tier": r.tier, "status": r.status,
             "markdown": r.markdown, "json": r.json, "meta": r.meta},
            indent=2,
        )
    return r.markdown


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="scraper", description="Escalation-ladder web scraper")
    p.add_argument("url")
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    args = p.parse_args(argv)

    settings = Settings()
    orch = build_orchestrator(settings)
    try:
        result = asyncio.run(orch.scrape(args.url))
    except BlockedError as e:
        print(f"All tiers failed: {e} (status={e.status})", file=sys.stderr)
        return 1

    print(render_output(result, args.format))
    return 0
