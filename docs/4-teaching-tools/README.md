# Teaching tools

Two self-contained HTML pages that explain how scraping meets Cloudflare and how this scraper fits in. They work fully offline: fonts are embedded, nothing loads from the internet. Double-click either file to open it in a browser. Progress and quiz answers are saved in that browser.

| File | What it is | Published copy |
|---|---|---|
| [`cloudflare-scraping-course.html`](cloudflare-scraping-course.html) | **Cloudflare Scraping Primer.** A ten-lesson course (plus a lesson 0 on web basics) with a course menu, progress tracking, "you will learn" goals and key takeaways per lesson. Lessons: web basics (URL, DNS, TCP, TLS, HTTP, HTML, JavaScript and DOM, with Wikipedia links); the big picture; the clients (requests, curl_cffi, Playwright, stealth browser); an interactive request simulator through Cloudflare's 10 stages; stealth browser and solver; Camoufox, SeleniumBase and FlareSolverr; proxies, residential IPs and VPNs; free versus paid, and Firecrawl pricing; the method the sources converge on; the v3 plan; Docker and sharing the scraper. Plus a 13-question quiz, an error-code decoder, a tools-by-layer table and a searchable glossary of 146 terms, 81 of them linked to Wikipedia. Definitions were cross-checked against Wikipedia on 2026-11-16. | https://claude.ai/artifact/FuL6xPPpbe1tKSDdHVL9qa |
| [`scraper-escalation-map.html`](scraper-escalation-map.html) | **Scraper Escalation Map.** A visual overview: Cloudflare's 8 detection layers with this scraper's coverage, the 10 sources on a spectrum from "identify yourself" to "defeat every check", an interactive extended pipeline with 8 traced cases, and a build order. Made before the v3 design document, so it shows the v3 ideas without the "verdict" framing. | https://claude.ai/artifact/WaWjUs8TB28xwByTK9NJR7 |

The published copies are private to their owner until shared from the page's Share menu. The files here are offline builds of the same pages as of 2026-11-16. If a published page changes, save its HTML and rebuild the offline copy (needs internet once, to download the fonts):

```bash
python3 docs/4-teaching-tools/make_offline.py <saved-page.html> docs/4-teaching-tools/<name>.html /tmp/fonts
```

Sources behind both pages: [`../3-cloudflare-research/all-summaries.md`](../3-cloudflare-research/all-summaries.md).
