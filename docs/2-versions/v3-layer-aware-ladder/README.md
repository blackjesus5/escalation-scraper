# v3: Layer-aware ladder (built 2026-11-23 to 2026-12-02, tag `v3.0`)

v3 makes the ladder work out *why* a request failed and apply the matching fix, instead of always trying the next tier. It turns the remaining recommendations of the [Cloudflare research](../../3-cloudflare-research/) into code.

| Failure | v2.2 | v3.0 |
|---|---|---|
| Rate limited (429, 1015) | escalated to a heavier tier | waits (`Retry-After`, else 5 s, 10 s), retries the same tier |
| JavaScript shell | escalated to a browser | tier 0 reads embedded JSON (`__NEXT_DATA__` …) first |
| Cloudflare challenge | solved it on every page | a saved browser profile per site keeps the clearance cookie (170 s, then 5 s) |
| IP banned (1005–1009) | tried tiers that share the same IP | switches the site's sticky proxy once, then paid tiers within a spending cap |
| Partial page (Reddit comments) | returned the partial page | `SCRAPER_PINS` starts the site at a fixed tier |

Built in six phases; what each added, and what was left out, is in the [changelog](../../1-getting-started/changelog.md). Not built from this design: robots.txt checks for single URLs, decoy detection, and handing the clearance cookie to tier 0 (tested: it gets 403).

**In this folder:**
- [`design.md`](design.md): the design. Requirements traced to the sources, options considered, the verdict model, components, six phases, risks, evaluation benchmark.
- [`build-plan-phases-1-2.md`](build-plan-phases-1-2.md): the build plan for phases 1–2, as 12 test-first tasks with exact files, code, commands and expected output. Phases 3–6 were planned and built one at a time after checking each live.

The teaching tools explain v3 in plain language: lesson 9 of the [Cloudflare Scraping Primer](../../4-teaching-tools/cloudflare-scraping-course.html).
