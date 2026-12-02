"""Benchmark the ladder against a fixed list of real pages.

    python -m scraper.bench                      # free tiers, bench/targets.csv
    python -m scraper.bench --out bench/results/2026-12-02.md
    python -m scraper.bench --cold               # throwaway browser profiles (no saved cookies)
    python -m scraper.bench --paid               # allow tiers 3/4 if enabled in .env

Each target has a must_contain text. A page counts as a success only if the
ladder returns it AND the text is in it. "wrong page" = the ladder accepted a
page that lacks the text (the gate let an empty shell or error page through).
Runs one URL at a time from the cheapest tier (tier memory off; pins apply),
so timings are comparable between runs. Run it weekly or after any Scrapling
upgrade: Cloudflare changes are the usual cause of silent breakage."""
import argparse
import asyncio
import csv
import math
import re
import shutil
import statistics
import sys
import tempfile
import time
from collections import Counter
from datetime import date

from scraper.config import Settings
from scraper.orchestrator import build_orchestrator
from scraper.result import BlockedError


def load_targets(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        lines = [ln for ln in f if ln.strip() and not ln.startswith("#")]
    return [{k: (v or "").strip() for k, v in row.items()} for row in csv.DictReader(lines)]


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def matches(markdown: str, must_contain: str) -> bool:
    return _norm(must_contain) in _norm(markdown)


def _verdicts(trace: list[dict]) -> str:
    return " ".join(f"{s['tier']}:{s['verdict']}" for s in trace)


async def run(targets: list[dict], orch, clock=time.monotonic) -> list[dict]:
    rows = []
    for t in targets:
        started = clock()
        try:
            r = await orch.scrape(t["url"])
            found = matches(r.markdown, t["must_contain"])
            row = {"success": found, "wrong_page": not found, "tier": r.tier,
                   "verdicts": _verdicts(r.meta.get("trace", []))}
        except BlockedError as e:
            row = {"success": False, "wrong_page": False, "tier": None,
                   "verdicts": _verdicts(e.trace)}
        row.update(url=t["url"], category=t["category"],
                   seconds=round(clock() - started, 1))
        print(f"{'ok  ' if row['success'] else 'FAIL'} {row['seconds']:>6}s "
              f"{t['category']:<13} {t['url']}  [{row['verdicts']}]", file=sys.stderr)
        rows.append(row)
    return rows


def _p90(xs: list[float]) -> float:
    s = sorted(xs)
    return s[math.ceil(0.9 * len(s)) - 1]     # nearest rank


def _line(name: str, rows: list[dict]) -> str:
    secs = [r["seconds"] for r in rows]
    tiers = Counter("failed" if r["tier"] is None else r["tier"] for r in rows)
    tier_txt = " ".join(f"{k}:{tiers[k]}" for k in sorted(tiers, key=lambda k: (k == "failed", str(k))))
    ok = sum(r["success"] for r in rows)
    return (f"| {name} | {len(rows)} | {round(100 * ok / len(rows))}% | "
            f"{sum(r['wrong_page'] for r in rows)} | {tier_txt} | "
            f"{round(statistics.median(secs), 1)} | {round(_p90(secs), 1)} |")


def summarize(rows: list[dict]) -> str:
    out = ["| category | n | success | wrong page | tiers | median s | p90 s |",
           "|---|---|---|---|---|---|---|"]
    for cat in sorted({r["category"] for r in rows}):
        out.append(_line(cat, [r for r in rows if r["category"] == cat]))
    out.append(_line("all", rows))
    return "\n".join(out)


def _details(rows: list[dict]) -> str:
    out = ["| result | s | category | url | attempts (tier:verdict) |", "|---|---|---|---|---|"]
    for r in rows:
        res = "ok" if r["success"] else ("wrong page" if r["wrong_page"] else "failed")
        out.append(f"| {res} | {r['seconds']} | {r['category']} | {r['url']} | {r['verdicts']} |")
    return "\n".join(out)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="scraper.bench", description=__doc__.split("\n")[0])
    p.add_argument("--targets", default="bench/targets.csv")
    p.add_argument("--out", metavar="FILE", help="also write the report (Markdown) here")
    p.add_argument("--paid", action="store_true", help="allow paid tiers 3/4 if enabled in .env")
    p.add_argument("--cold", action="store_true", help="use throwaway browser profiles")
    args = p.parse_args(argv)

    overrides = {} if args.paid else {"enable_agent": False, "enable_api": False}
    tmp = tempfile.mkdtemp(prefix="bench-profiles-") if args.cold else None
    if tmp:
        overrides["profile_dir"] = tmp
    try:
        orch = build_orchestrator(Settings(**overrides))
        orch.memory = None                    # always start from the cheapest tier
        rows = asyncio.run(run(load_targets(args.targets), orch))
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)

    table = summarize(rows)
    print(table)
    if args.out:
        mode = "paid allowed" if args.paid else "free tiers"
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(f"# Bench {date.today()} ({mode}{', cold profiles' if args.cold else ''})\n\n"
                    f"{table}\n\n## Per URL\n\n{_details(rows)}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
