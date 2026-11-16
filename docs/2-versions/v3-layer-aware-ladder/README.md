# v3: Layer-aware ladder (planned 2026-11-16, not built)

v3 makes the ladder work out *why* a request failed and apply the matching fix, instead of always trying the next tier. It turns the remaining recommendations of the [Cloudflare research](../../3-cloudflare-research/) into code.

| Failure | Today (v2.2) | v3 |
|---|---|---|
| Rate limited (429, 1015) | escalates to a heavier tier | waits (Retry-After), retries the same tier |
| JavaScript shell | escalates to a browser | reads embedded JSON (`__NEXT_DATA__` …) first |
| Cloudflare challenge | solves it on every page | solves once per site, reuses `cf_clearance` |
| IP banned (1005–1009) | tries tiers that share the same IP | switches the site's sticky proxy, then paid tiers |
| Partial page (Reddit comments) | returns the partial page | per-site pinned starting tier |

**In this folder:**
- [`design.md`](design.md): the design. Requirements traced to the sources, options considered, the verdict model, components, six phases, risks, evaluation benchmark.
- [`build-plan-phases-1-2.md`](build-plan-phases-1-2.md): the build plan for phases 1–2, as 12 test-first tasks with exact files, code, commands and expected output. Phases 3–6 are scoped at the end and get their own plans later.

The teaching tools explain v3 in plain language: lesson 9 of the [Cloudflare Scraping Primer](../../4-teaching-tools/cloudflare-scraping-course.html).
