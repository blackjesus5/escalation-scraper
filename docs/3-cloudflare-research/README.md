# Research: scraping Cloudflare-protected sites

Summaries of 12 links (10 distinct sources) on getting past Cloudflare's bot protection, collected on 2026-11-15/16, plus an analysis of this scraper against them.

- [`all-summaries.md`](all-summaries.md): all summaries in one file, with a contents list.
- [`sources/`](sources/): the same summaries as one file per source.
- [`analysis-of-this-scraper.md`](analysis-of-this-scraper.md): this scraper compared against the sources (row 99 below).

| # | Source | Type | Main contribution |
|---|---|---|---|
| 01 | Medium, "Web Scraping Part 5: How to Bypass Cloudflare" | blog | Passive vs active detection layers; dated solver list |
| 02 | n8n community thread (3 links: thread, post 5, post 9) | forum | Check if it is really Cloudflare; feeds first; Firecrawl worked; production hardening |
| 03 | Browserless blog | vendor | Four detection layers; stale stealth plugin; hosted stealth browser |
| 04 | Reddit r/TechSEO (Screaming Frog) | forum | Own site: Cloudflare allow rule; never fake Googlebot |
| 05 | ZenRows, "8 Best Methods" | vendor | Benchmarks, error codes, cf_clearance reuse, challenge internals, AI Labyrinth |
| 06 | ScrapingBee | vendor | Validate HTML; error 1005; Wayback as free path |
| 07 | dev.to, PhantomCrawl | launch post | utls TLS; embedded JSON and XHR capture |
| 08 | Cloudflare Browser Run `/scrape` docs | official docs | Cloudflare's own scraper always identifies as a bot |
| 09 | fastCRW | vendor | Challenge signatures, 3×3 s wait loop, LightPanda then Chrome |
| 10 | webclaw | vendor | Coherent fingerprint across TLS, HTTP/2, headers and session |
| 99 | Analysis of this scraper | internal | Found the block-detector false positive; ranked fixes (snapshot before the fixes) |

Pages that blocked the plain fetch tool (Medium, Reddit) were fetched with crawl4ai. Raw page downloads are not kept in the repo; the summaries capture what matters, and the original URLs are in each summary.
