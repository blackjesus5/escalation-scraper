# Changelog

Each version has a git tag; `git switch --detach <tag>` shows the code as it was. The full list of changes, file by file and phase by phase, is in [`docs/1-getting-started/changelog.md`](docs/1-getting-started/changelog.md).

| Version | Date | What it added | Tests |
|---|---|---|---|
| **v3.0** | 2026-12-02 | Verdicts instead of "blocked": waits on rate limits, switches proxy on IP bans, reads embedded JSON, per-site pins, sticky proxies with matching locale and timezone, saved browser profiles, tier 2 on real Chrome, XHR capture, `--discover`, `--wayback`, spending cap, benchmark | 222 |
| v2.2 | 2026-11-16 | Tier 0 (plain HTTP with Chrome's TLS fingerprint), Cloudflare challenge solver, block-detector fix | 106 |
| v2.1 | 2026-07-09 | Retries with backoff, `--out`, `--resume`, Crawl-delay, `--css` in crawls | 88 |
| v2.0 | 2026-07-09 | Crawl mode: robots.txt, deduplication, rate limiting, proxy pool; tier memory re-probing; `--css` | |
| v1.0 | 2026-07-08 | The escalation ladder: four tiers, block detector, tier memory, PDF/DOCX conversion, CLI | |

Benchmark results over time: [`bench/results/`](bench/results/).
