---
name: scrape
description: Fetch a URL with the escalation-ladder scraper and return clean Markdown. Use when the user wants web page content pulled for reading, RAG, or extraction.
---

# scrape

Run the project's escalation-ladder scraper on a URL.

1. Ensure deps installed: `pip install -e ".[browser,dev]"` and `playwright install chromium`.
2. Run: `python -m scraper "<url>" --format markdown`
3. If it exits non-zero (all tiers blocked), report the status and suggest enabling tier 4 (Firecrawl) in `.env`.
4. Return the Markdown to the user.
