---
name: escalation-scraper
description: Fetch a web page as clean Markdown or JSON, including pages behind Cloudflare challenges, JavaScript-only pages and PDFs. Use when the user wants the content of a URL (to read, summarise, quote, extract data from, or save), when a normal web fetch returns a challenge page, "Just a moment", 403, or an empty JavaScript shell, or when they ask to scrape a page.
license: MIT
---

# escalation-scraper

Turns a URL into clean Markdown. It tries the cheapest way first (an HTTP request with Chrome's network fingerprint, about 3 seconds) and starts a stealth browser that solves Cloudflare challenges only when the site refuses (15 seconds to 3 minutes). Every attempt gets a verdict, so a failure says why.

## Setup (once)

```bash
pip install curl_cffi "markitdown[pdf]"
```

Optional, for pages behind Cloudflare challenges or that need JavaScript:

```bash
pip install "scrapling[fetchers]" && scrapling install
```

Without Scrapling the script still works for most pages; challenge pages then fail with a clear message.

## Use

Run the script in this skill's `scripts/` folder:

```bash
python scripts/scrape.py "https://example.com"                 # Markdown
python scripts/scrape.py "https://example.com" --format json   # + tier, status, embedded data, trace
python scripts/scrape.py "https://example.com" --no-browser    # fast path only
```

1. Run it with the URL the user gave. For one page, Markdown output is enough; use `--format json` when you need to explain what happened or want the page's embedded data (`json` field).
2. Exit code 0: use the Markdown. Long pages: summarise or quote the parts the user asked about instead of pasting everything.
3. Exit code 1: every attempt was refused. The script prints one line per attempt with the verdict and reason. Tell the user which one, in plain words:
   - `challenge` and tier 1 `skipped`: install Scrapling (above) and run again.
   - `blocked_ip`: the site banned this IP; a different network or a residential proxy is needed.
   - `rate_limited`: the site asked to slow down; wait a minute and try again.
   - `blocked` or `incomplete` after both tiers: the site does not allow this kind of access.
4. Exit code 2: a package is missing; run the setup command it prints.

## Rules

- Fetch only what the user asked for. For many pages, go one at a time with a pause of at least one second between requests to the same site.
- Do not try to get around a login, paywall or explicit block (no origin-IP tricks, no posing as Googlebot). Report the refusal instead.
- Check robots.txt and the site's terms when the user wants to collect many pages.

## More

This skill is the core of a larger open-source tool with crawl mode (robots.txt, rate limits, resumable crawls), sticky proxies, saved browser profiles, sitemap discovery and Wayback Machine fallback: https://github.com/blackjesus5/escalation-scraper
