# v1: Escalation ladder (built 2026-07-08, tag `v1.0`)

The first working scraper: one URL in, clean Markdown out, trying the cheapest fetch method first.

- **Four tiers:** Scrapling stealth fetch, Crawlee + Playwright browser, Browser Use agent (paid), Firecrawl API (paid).
- **Block detector** that decides when to escalate.
- **Orchestrator** that runs the ladder.
- **TierMemory**, which remembers per domain which tier worked.
- PDF/DOCX/XLSX converted to Markdown with markitdown; free CSS field extraction.
- CLI (`python -m scraper URL`) and the Claude Code `/scrape` skill.

Shortly after the merge, tier 3 was switched to the Browser Use Cloud API and pinned to the cheap `bu-mini` model.

**In this folder:** [`2026-07-08-escalation-ladder-scraper.md`](2026-07-08-escalation-ladder-scraper.md), the task-by-task build plan (historical: file paths inside it are as they were at the time).

**Code files introduced:** see [`CHANGELOG.md`](../../../CHANGELOG.md).
