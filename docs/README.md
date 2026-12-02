# Documentation

All documents, in reading order. The code is in `scraper/` and the tests in `tests/`; everything else lives here. New here? Read the [README](../README.md) first, then [`1-getting-started/overview.md`](1-getting-started/overview.md).

```
docs/
  1-getting-started/
    overview.md                     how the scraper works, its history, known limits
    install.md                      native install, step by step
    docker.md                       run it in a container
    share-with-others.md            three ways someone else can set it up
    changelog.md                    what each version added, file by file
  2-versions/
    v1-escalation-ladder/           built 2026-07-08     the first ladder (tag v1.0)
    v2-crawl-mode/                  built 2026-07-09     crawl mode + architecture pages (v2.0, v2.1)
    v2.2-cloudflare-fixes/          built 2026-11-16     tier 0, Cloudflare solver, detector fix (v2.2)
    v3-layer-aware-ladder/          built 2026-12-02     verdicts, proxies, profiles, discovery (v3.0, current)
  3-cloudflare-research/            2026-11-16           10 source summaries + analysis of this scraper
  4-teaching-tools/                 2026-11-16           offline course + visual map
```

| Folder | What is inside | Git tag |
|---|---|---|
| [`1-getting-started/`](1-getting-started/) | [`overview.md`](1-getting-started/overview.md), [`install.md`](1-getting-started/install.md), [`docker.md`](1-getting-started/docker.md), [`share-with-others.md`](1-getting-started/share-with-others.md), [`changelog.md`](1-getting-started/changelog.md) | — |
| [`2-versions/v1-escalation-ladder/`](2-versions/v1-escalation-ladder/) | README, `build-plan.md` | `v1.0` |
| [`2-versions/v2-crawl-mode/`](2-versions/v2-crawl-mode/) | README, `build-plan.md`, `architecture-pages/` (three animated pages describing v2.1) | `v2.0`, `v2.1` |
| [`2-versions/v2.2-cloudflare-fixes/`](2-versions/v2.2-cloudflare-fixes/) | README: what changed, why, live results | `v2.2` |
| [`2-versions/v3-layer-aware-ladder/`](2-versions/v3-layer-aware-ladder/) | README, `design.md`, `build-plan-phases-1-2.md` | `v3.0` |
| [`3-cloudflare-research/`](3-cloudflare-research/) | `all-summaries.md` (everything in one file), `sources/` (one file per source), `analysis-of-this-scraper.md` | — |
| [`4-teaching-tools/`](4-teaching-tools/) | `cloudflare-scraping-course.html` (ten-lesson course), `scraper-escalation-map.html` (visual map), `make_offline.py` | — |

## How the pieces connect

1. **v1 and v2** (July 2026) built the scraper: the escalation ladder, then crawl mode.
2. **Cloudflare research** (November 2026) summarised how scrapers get past Cloudflare and compared this scraper against it. The comparison found a detector bug and a missing fast tier.
3. **v2.2** fixed those findings in code.
4. **v3** (December 2026) turned the rest of the research into code: the ladder now reads *why* a page was refused and applies the matching fix.
5. **Teaching tools** explain all of the above for people new to the subject.

## Looking at an older version's code

```bash
git tag -n                 # list versions
git switch --detach v1.0   # code exactly as it was at v1
git switch main            # back to the current version
```
