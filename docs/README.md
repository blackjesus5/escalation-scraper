# Documentation

Everything here is grouped by **version**, plus two folders for the research and the teaching tools made alongside v2.2 and v3. The code itself lives in `scraper/` and always shows the current version; to see the code of an older version, check out its git tag (see below).

```
docs/
  versions/
    v1-escalation-ladder/      OLD   built 2026-07-08   the 4-tier ladder
    v2-ops-layer/              OLD   built 2026-07-09   crawl mode (v2.0, v2.1) + architecture walkthroughs
    v2.2-cloudflare-fixes/     NEW   built 2026-11-16   tier 0, Cloudflare solver, detector fix
    v3-layer-aware-ladder/     NEW   planned 2026-11-16 design + step-by-step build plan (not built)
  cloudflare-research/         NEW   2026-11-16         10 source summaries + analysis of this scraper
  teaching-tools/              NEW   2026-11-16         Cloudflare Scraping Primer course + Escalation Map
```

| Folder | Status | What is inside | Git tag |
|---|---|---|---|
| [`versions/v1-escalation-ladder/`](versions/v1-escalation-ladder/) | built | v1 build plan | `v1.0` |
| [`versions/v2-ops-layer/`](versions/v2-ops-layer/) | built | v2 build plan; three animated architecture pages describing v2.1 | `v2.0`, `v2.1` |
| [`versions/v2.2-cloudflare-fixes/`](versions/v2.2-cloudflare-fixes/) | built, current | What changed and why, live results | `v2.2` |
| [`versions/v3-layer-aware-ladder/`](versions/v3-layer-aware-ladder/) | planned | Design document; implementation plan for phases 1–2 | none yet |
| [`cloudflare-research/`](cloudflare-research/) | reference | Summaries of 12 links (10 sources) on scraping Cloudflare sites; the analysis that led to v2.2 and v3 | — |
| [`teaching-tools/`](teaching-tools/) | reference | Two offline HTML pages: a nine-lesson course and a visual map | — |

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

The file-by-file list of what each version added is in [`../CHANGELOG.md`](../CHANGELOG.md).
