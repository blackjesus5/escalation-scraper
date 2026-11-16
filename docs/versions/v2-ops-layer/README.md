# v2: Ops layer and crawl mode (built 2026-07-09, tags `v2.0` and `v2.1`)

**v2.0** made the scraper usable on many URLs:
- TierMemory re-probing (5% of visits retry cheaper tiers, so a site that got easier is rediscovered).
- Free `--css` selector extraction on the CLI.
- `--crawl` bulk mode: robots.txt, deduplication, per-domain rate limiting, a round-robin proxy pool.

**v2.1** polished crawl mode: retries with exponential backoff on network errors, `--out` file output, resumable crawls (`--resume`), robots.txt Crawl-delay, and `--concurrency` / `--rate` knobs.

**In this folder:**
- [`2026-07-09-v2-ops-layer.md`](2026-07-09-v2-ops-layer.md): the v2.0 build plan (historical paths).
- [`architecture/`](architecture/): three animated HTML walkthroughs of the system as of v2.1, made 2026-07-09 to 07-11. `V04-ARCHITECTURE-fable-5.html` is the latest and most complete; the other two are earlier variants. They show tiers 1–4 only, because tier 0 came in v2.2.

**Code files introduced:** see [`CHANGELOG.md`](../../../CHANGELOG.md).
