# Documentation

All documents, in reading order. The code is in `scraper/` (current version) and the tests in `tests/`; everything else lives here.

```
docs/
  1-getting-started/
    overview.md                     start here: how the scraper works, history, known limits
    install.md                      install commands for every tier and optional tool
    docker.md                       run it in a container
    share-with-others.md            how other people can install it
    changelog.md                    what each version added, file by file
  2-versions/
    v1-escalation-ladder/           OLD   built 2026-07-08    the 4-tier ladder
    v2-crawl-mode/                  OLD   built 2026-07-09    crawl mode (v2.0, v2.1) + architecture pages
    v2.2-cloudflare-fixes/          NEW   built 2026-11-16    tier 0, Cloudflare solver, detector fix (current)
    v3-layer-aware-ladder/          NEW   planned 2026-11-16  design + step-by-step build plan (not built)
  3-cloudflare-research/            NEW   2026-11-16          10 source summaries + analysis of this scraper
  4-teaching-tools/                 NEW   2026-11-16          offline course + visual map
```

| Folder | What is inside | Git tag |
|---|---|---|
| [`1-getting-started/`](1-getting-started/) | [`overview.md`](1-getting-started/overview.md), [`install.md`](1-getting-started/install.md), [`docker.md`](1-getting-started/docker.md), [`share-with-others.md`](1-getting-started/share-with-others.md), [`changelog.md`](1-getting-started/changelog.md) | — |
| [`2-versions/v1-escalation-ladder/`](2-versions/v1-escalation-ladder/) | README, `build-plan.md` | `v1.0` |
| [`2-versions/v2-crawl-mode/`](2-versions/v2-crawl-mode/) | README, `build-plan.md`, `architecture-pages/` (three animated pages describing v2.1) | `v2.0`, `v2.1` |
| [`2-versions/v2.2-cloudflare-fixes/`](2-versions/v2.2-cloudflare-fixes/) | README: what changed, why, live results | `v2.2` |
| [`2-versions/v3-layer-aware-ladder/`](2-versions/v3-layer-aware-ladder/) | README, `design.md`, `build-plan-phases-1-2.md` | not built yet |
| [`3-cloudflare-research/`](3-cloudflare-research/) | `all-summaries.md` (everything in one file), `sources/` (one file per source), `analysis-of-this-scraper.md` | — |
| [`4-teaching-tools/`](4-teaching-tools/) | `cloudflare-scraping-course.html` (nine-lesson course), `scraper-escalation-map.html` (visual map), `make_offline.py` | — |

## How the pieces connect

1. **v1 and v2** (July 2026) built the scraper: the escalation ladder, then crawl mode.
2. **Cloudflare research** (November 2026) summarised how scrapers get past Cloudflare and compared this scraper against it. The comparison found a detector bug and a missing fast tier.
3. **v2.2** fixed those findings in code.
4. **v3** is the plan for the rest of the research's recommendations.
5. **Teaching tools** explain all of the above for people new to the subject.

## Looking at an older version's code

```bash
git tag -n                 # list versions
git switch --detach v1.0   # code exactly as it was at v1
git switch main            # back to the current version
```

The `ui-design-research/` folder at the repository root is separate: a UI design reference library (trends, design schools, example sites) collected with the scraper.
