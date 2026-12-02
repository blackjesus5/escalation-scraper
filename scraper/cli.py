import argparse
import asyncio
import hashlib
import json
import os
import re
import sys
from pathlib import Path

from pydantic import create_model

from scraper.config import Settings
from scraper.orchestrator import build_orchestrator
from scraper.parse import extract_fields
from scraper.result import ScrapeResult, BlockedError
from scraper.tiers.tier3_agent import AgentTier


def _safe_filename(url: str) -> str:
    """A filesystem-safe, collision-resistant stem for a URL: readable slug of
    host+path plus a short hash so different URLs never share a file."""
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", url.split("://", 1)[-1]).strip("_")[:80]
    digest = hashlib.sha1(url.encode("utf-8")).hexdigest()[:8]
    return f"{slug}_{digest}" if slug else digest


def _parse_css_selectors(spec: str) -> dict[str, str]:
    """'price=.price,title=#name' -> {'price': '.price', 'title': '#name'}.
    Silently skips entries without exactly one '='."""
    out = {}
    for part in spec.split(","):
        if part.count("=") != 1:
            continue
        name, css = part.split("=")
        name, css = name.strip(), css.strip()
        if name and css:
            out[name] = css
    return out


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


def _read_urls(path: str) -> list[str]:
    """One URL per line; blank lines and #comments skipped. '-' reads stdin."""
    text = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
    urls = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            urls.append(line)
    return urls


def _crawl_record(r: ScrapeResult, css: dict[str, str] | None) -> dict:
    """The JSON summary for one crawled URL, with optional free CSS fields."""
    rec = {"url": r.url, "tier": r.tier, "status": r.status, "markdown": r.markdown}
    if css:
        rec["fields"] = extract_fields(r.html, css) if r.html else None
    return rec

def _run_crawl(path: str, settings: Settings, args) -> int:
    from scraper.crawl import Crawler

    urls = _read_urls(path)
    orch = build_orchestrator(settings)
    css = _parse_css_selectors(args.css) if args.css else None

    out_dir = Path(args.out) if args.out else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
    # Resume writes the checkpoint next to the output (or cwd) so reruns skip done URLs.
    checkpoint = str((out_dir or Path(".")) / ".crawl_checkpoint") if args.resume else None

    crawler = Crawler(
        orch,
        respect_robots=not args.no_robots,
        concurrency=args.concurrency or settings.crawl_concurrency,
        min_interval_s=args.rate if args.rate is not None else settings.crawl_rate_s,
        respect_crawl_delay=settings.respect_crawl_delay,
        checkpoint_path=checkpoint,
    )

    async def go():
        count = 0
        jsonl = (out_dir / "results.jsonl").open("a", encoding="utf-8") if out_dir else None
        try:
            async for r in crawler.crawl(urls):
                rec = _crawl_record(r, css)
                line = json.dumps(rec, ensure_ascii=False)
                if out_dir:
                    (out_dir / f"{_safe_filename(r.url)}.md").write_text(
                        r.markdown, encoding="utf-8")
                    jsonl.write(line + "\n")
                    print(f"[{count + 1}] tier {r.tier}  {r.url}", file=sys.stderr)
                else:
                    print(line)
                count += 1
        finally:
            if jsonl:
                jsonl.close()
        return count

    n = asyncio.run(go())
    if out_dir:
        print(f"Wrote {n} pages to {out_dir}/ (results.jsonl + one .md each)", file=sys.stderr)
    return 0


def main(argv=None, settings: Settings | None = None) -> int:
    p = argparse.ArgumentParser(prog="scraper", description="Escalation-ladder web scraper")
    p.add_argument("url", nargs="?", help="URL to scrape (omit when using --crawl).")
    p.add_argument("--format", choices=["markdown", "json"], default="markdown")
    p.add_argument("--extract", metavar="FIELDS",
                   help="Comma-separated field names to extract as structured JSON "
                        "(uses the paid agent tier; requires SCRAPER_ENABLE_AGENT + key).")
    p.add_argument("--css", metavar="SPEC",
                   help="Free CSS extraction: 'name=.sel,title=#id'. Works on HTML "
                        "tiers (1-2); returns JSON of the matched fields.")
    p.add_argument("--crawl", metavar="FILE",
                   help="Bulk crawl: file of URLs (one per line, # comments ok), or "
                        "'-' for stdin. Honors robots.txt, dedups, rate-limits. JSONL out.")
    p.add_argument("--out", metavar="DIR",
                   help="With --crawl: write one .md per URL plus results.jsonl into "
                        "DIR, instead of streaming JSONL to stdout.")
    p.add_argument("--resume", action="store_true",
                   help="With --crawl: checkpoint completed URLs and skip them on rerun.")
    p.add_argument("--no-robots", action="store_true",
                   help="With --crawl: do not fetch or honor robots.txt.")
    p.add_argument("--concurrency", type=int, metavar="N",
                   help="With --crawl: max URLs fetched at once (default from config).")
    p.add_argument("--rate", type=float, metavar="SECONDS",
                   help="With --crawl: min seconds between requests to one domain.")
    p.add_argument("--discover", metavar="SITE",
                   help="Print a site's page URLs from its sitemaps and feeds, one per "
                        "line (pipe into --crawl -). Does not scrape.")
    p.add_argument("--limit", type=int, default=1000, metavar="N",
                   help="With --discover: max URLs (default 1000).")
    p.add_argument("--wayback", action="store_true",
                   help="If every tier fails, use the Internet Archive's latest snapshot.")
    args = p.parse_args(argv)

    if settings is None:
        settings = Settings()
    if args.wayback:
        settings = settings.model_copy(update={"wayback": True})

    if args.discover:
        from scraper.ops import discover as disc
        for u in asyncio.run(disc.discover(args.discover, limit=args.limit)):
            print(u)
        return 0

    if args.crawl:
        return _run_crawl(args.crawl, settings, args)

    if not args.url:
        print("a URL is required (or use --crawl FILE).", file=sys.stderr)
        return 2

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
        for step in e.trace:
            print(f"  tier {step['tier']}: {step['verdict']} - {step['reason']} "
                  f"({step['seconds']}s)", file=sys.stderr)
        return 1

    if args.css:
        if not result.html:
            print("--css needs page HTML; this URL resolved via a non-HTML tier "
                  "(agent/API). Use --extract instead.", file=sys.stderr)
            return 1
        fields = extract_fields(result.html, _parse_css_selectors(args.css))
        print(json.dumps(fields, indent=2, ensure_ascii=False))
        return 0

    print(render_output(result, args.format))
    return 0
