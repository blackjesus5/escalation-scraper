import argparse
import asyncio
import json
import os
import sys

from pydantic import create_model

from scraper.config import Settings
from scraper.orchestrator import build_orchestrator
from scraper.result import ScrapeResult, BlockedError
from scraper.tiers.tier3_agent import AgentTier


def render_output(r: ScrapeResult, fmt: str) -> str:
    if fmt == "json":
        return json.dumps(
            {"url": r.url, "tier": r.tier, "status": r.status,
             "markdown": r.markdown, "json": r.json, "meta": r.meta},
            indent=2,
        )
    return r.markdown


def _build_extract_schema(fields: list[str]):
    """Dynamic Pydantic model with one string field per requested name.
    Field names become the extraction targets the agent fills in."""
    return create_model("ExtractSchema", **{f: (str, ...) for f in fields})


async def _extract(url: str, fields: list[str], settings: Settings) -> ScrapeResult:
    """Structured extraction runs on the agent tier (tier 3): it reads the page
    and fills the requested fields from natural language, no CSS selectors needed."""
    os.environ["BROWSER_USE_API_KEY"] = settings.browser_use_api_key
    tier = AgentTier(
        api_key=settings.browser_use_api_key,
        profile_id=settings.agent_profile_id,
        proxy_country=settings.agent_proxy_country,
        workspace_id=settings.agent_workspace_id,
        cache_script=settings.agent_cache_script,
    )
    schema = _build_extract_schema(fields)
    task = f"Extract these fields from the page: {', '.join(fields)}. Return them as structured data."
    return await tier.fetch(url, task=task, schema=schema)


def main(argv=None, settings: Settings | None = None) -> int:
    p = argparse.ArgumentParser(prog="scraper", description="Escalation-ladder web scraper")
    p.add_argument("url")
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p.add_argument("--extract", metavar="FIELDS",
                   help="Comma-separated field names to extract as structured JSON "
                        "(uses the paid agent tier; requires SCRAPER_ENABLE_AGENT + key).")
    args = p.parse_args(argv)

    if settings is None:
        settings = Settings()

    if args.extract:
        if not settings.agent_usable:
            print("--extract needs the agent tier: set SCRAPER_ENABLE_AGENT=true and "
                  "SCRAPER_BROWSER_USE_API_KEY in your .env.", file=sys.stderr)
            return 2
        fields = [f.strip() for f in args.extract.split(",") if f.strip()]
        try:
            result = asyncio.run(_extract(args.url, fields, settings))
        except BlockedError as e:
            print(f"Extraction failed: {e} (status={e.status})", file=sys.stderr)
            return 1
        # --extract always emits the structured JSON payload.
        print(json.dumps(result.json, indent=2, ensure_ascii=False))
        return 0

    orch = build_orchestrator(settings)
    try:
        result = asyncio.run(orch.scrape(args.url))
    except BlockedError as e:
        print(f"All tiers failed: {e} (status={e.status})", file=sys.stderr)
        return 1

    print(render_output(result, args.format))
    return 0
