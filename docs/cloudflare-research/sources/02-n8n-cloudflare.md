## How do you scrape Cloudflare-protected websites in n8n?

- **URL:** https://community.n8n.io/t/how-do-you-scrape-cloudflare-protected-websites-in-n8n/296663?tl=en
- **Type:** n8n Community forum thread (Questions category), 11 posts, May 24-27, 2026
- **Status:** **Post #5 (Milan_AutomableAI, Apify) carries the thread's "Solution" marker**, with 3 likes. The first fetch missed this, and a direct fetch of `/296663/5` showed it. The original poster's own write-up (#9) says they mostly followed achamm's advice (#2) and used Firecrawl, not Apify. So the marked solution and the approach actually used are different.
- **Also submitted:** `.../296663/5`, a direct link to that post. Its content is in "Milan_AutomableAI: Apify" below.
- **Post numbering:** The thread counter shows 11 posts, but only 10 are visible. Post #8 is probably deleted; a second fetch confirmed it isn't just a scraping gap.
- **Also submitted:** `.../296663/9`, a direct link to post #9 (the original poster's final "what I built" update, May 26/27 depending on timezone, 2 likes). Its content is covered under "What the poster ended up building" below.

### TL;DR

A user building a daily HVAC-industry news digest got 403 "Just a moment..." responses from three blogs. The thread's answer has four parts:

1. **Check whether the site is really on Cloudflare.** One of the three wasn't. A User-Agent header plus its hidden `/feed/` URL fixed it for free.
2. **n8n can't pass a real Cloudflare challenge natively.** The HTTP Request node doesn't run JavaScript, and headers alone don't beat TLS fingerprinting.
3. **For real Cloudflare sites,** use a paid scraping API (ScrapingBee or Firecrawl, roughly $0.001-0.005 per request) or self-host a headless-browser tool (FlareSolverr or SeleniumBase UC mode).
4. **Running it daily needs hardening:** retries, deduplication and error alerts.

### The problem (original post, Asim_Arman)

- **Goal:** A daily digest workflow pulling articles from three HVAC/field-service blogs: HouseCall Pro, Jobber Academy and HVAC Informed.
- **Symptom:** The HTTP Request node (GET) returns a 403 with Cloudflare's "Just a moment..." challenge page instead of content.
- **Second failure:** The sites have no RSS feeds, so RSS Feed Read nodes throw XML parse errors on the HTML pages.
- **Four questions asked:**
  1. Is there a native n8n way to bypass Cloudflare?
  2. Should they use Apify, ScrapingBee or BrightData?
  3. Is there a community node for this?
  4. Would browser-like headers (User-Agent, Accept-Language) help?

### Key answer: achamm (the most detailed reply, which the poster ended up following)

**Diagnosis per site.** The replier checked each site themselves:

| Site | Actually Cloudflare? | Fix |
|---|---|---|
| HouseCall Pro | No. The 403 came from a basic User-Agent filter. | `housecallpro.com/feed/` returns valid RSS with a `Mozilla/5.0` User-Agent. Use RSS Feed Read with a User-Agent override; no scraping needed. |
| Jobber (getjobber.com) | Yes. A `cf-ray` response header confirms it. No RSS for the Academy section. | Needs a scraping service. |
| HVAC Informed | No RSS. | Needs a scraping service. |

**Why n8n can't bypass natively (Q1, Q3).**
- Cloudflare's challenge requires running JavaScript (a proof-of-work) and checks browser behaviour. The HTTP Request node has no browser engine.
- `cloudscraper`-style libraries from 2022-2023 no longer work against current Cloudflare. Community nodes that wrap them fail too.

**Headers (Q4).** Browser-like headers defeat simple User-Agent filters, as with HouseCall Pro. They don't beat a real challenge, which also fingerprints TLS (JA3), request timing and JavaScript execution.

**Service comparison (Q2).** Per-request costs are the replier's approximations, with no source given:

| Service | Approx. cost per request | Best for |
|---|---|---|
| ScrapingBee | $0.001-0.005 | Low-to-mid volume; simple and fast |
| ScraperAPI | $0.001-0.003 | Similar to ScrapingBee |
| Firecrawl | ~$0.001 | Returns markdown that's ready to pass to an LLM |
| BrightData | $0.005-0.02 | Hardest targets; most reliable but expensive |
| Apify | Varies | Complex multi-page flows |

- **Recommendation:** ScrapingBee or Firecrawl at this volume.
- **Example ScrapingBee call** from an HTTP Request node: `GET https://app.scrapingbee.com/api/v1/` with query parameters `api_key`, `url` (the target page), `render_js=true` and `premium_proxy=true`.
- **Proposed architecture:** RSS Feed Read (HouseCall Pro) and two ScrapingBee HTTP calls (Jobber, HVAC Informed), then parse and build the digest.

### Alternative answers

**Milan_AutomableAI: Apify (post #5, marked "Solution", 3 likes)**
- **Smart Article Extractor:** Apify's tool finds article links on a listing page and scrapes each one. It emulates a browser, so it gets past Cloudflare.
- **Cost:** Usage-based pricing. Three blogs once a day "probably" fits the free tier (not verified).
- **Non-article pages:** Use Apify's Website Content Crawler, then pass the output through a cheap LLM (Haiku or a GPT mini model) to structure it.
- **Note:** The Apify links in this reply carry an affiliate-style tracking parameter (`fpr`), so the reply may be promotional.

**d-hippolyte: self-hosted, open source (two posts)**
- **SeleniumBase in UC (Undetected ChromeDriver) mode:**
  - Runs in its own Docker container next to a self-hosted n8n. Called "one of the most robust open source tools" for getting past Cloudflare.
  - Triggered from n8n with the Execute Command node, or exposed as a tool to an n8n AI Agent.
- **FlareSolverr:**
  - An open-source proxy that runs a headless browser, solves the Cloudflare challenge and returns raw HTML.
  - Self-hosted with Docker on the same server as n8n, so there are no paid-service quotas.
- **Example FlareSolverr workflow:**
  - **HTTP Request node:** `POST http://flaresolverr:8191/v1`, header `Content-Type: application/json`, body `{ "cmd": "request.get", "url": <item url>, "maxTimeout": 90000 }`.
  - **Node settings:** timeout 120000 ms, retry on failure enabled.
  - **Code node:** reads `$json.solution.response` (the HTML). It pulls the title from `h1.story-title`, the meta description, and the body from `div.articlebody`. It strips `<script>`/`<style>` blocks and tags, then returns `{title, description, content}`.
  - **Caveat:** These selectors match one specific site and must be rewritten for each target.
- **Trade-off:** Free per request, but you maintain the infrastructure yourself.

**syed_noor: check for free feeds first, then harden for production**
- **Hidden feed and sitemap URLs to try before paying:**
  - `/sitemap.xml`
  - `/sitemap_index.xml`
  - `/feed/`
  - `/atom.xml`
  - `/blog/feed/`
  - `/blog/rss/`
- **Unverified claim:** Some of these sites run WordPress/HubSpot, which often have feeds turned on but not linked from the page.
- **Cheapest production route:** Firecrawl or ScrapingBee from an HTTP Request node.
  - **Firecrawl call:** `POST https://api.firecrawl.dev/v1/scrape` with a Bearer token. Body: `{ "url": ..., "formats": ["markdown"] }`.
  - **Schedule:** A once-a-day Schedule Trigger. Three requests a day stays within free tiers.
- **Hardening the reply says most tutorials skip:**
  1. Retry with backoff on the HTTP Request node, because scraping APIs sometimes return 429 (rate limit).
  2. Idempotency: store a hash of each processed article URL in Postgres so articles aren't processed twice.
  3. An Error Trigger workflow so silent failures get reported.
- **Closing point:** "Reliable daily operation over months is harder than the initial scrape."

### What the poster ended up building (Asim_Arman, May 27)

- **HouseCall Pro:** Not Cloudflare after all. HTTP Request with a User-Agent header to `/feed/`, then XML parsing, then a Code node. Works.
- **Jobber and HVAC Informed:** Firecrawl instead of ScrapingBee, mainly because its markdown output goes straight to Claude.
- **Two-step scrape:**
  1. Scrape the listing page to get article URLs.
  2. Scrape each article with a second HTTP Request.
- **Their own addition:** A Parse Code node after each Firecrawl call that normalizes every source to the same fields (`title`, `content`, `link`, `feedSource`) before the Merge.

### Takeaways

1. **Diagnose first.** A 403 isn't always Cloudflare. Look for the `cf-ray` header. Try a real User-Agent and common feed/sitemap paths before paying for anything.
2. **Plain n8n HTTP can't pass a real Cloudflare challenge.** It needs JavaScript execution plus TLS and behaviour fingerprints that headers can't fake. Old `cloudscraper`-type libraries are dead.
3. **Two workable routes:**
   - **Managed API:** Firecrawl, ScrapingBee, ScraperAPI, BrightData or Apify. Easy, and costs per request.
   - **Self-hosted headless browser:** FlareSolverr or SeleniumBase UC. Free per request, but you run and maintain it.
4. **Firecrawl's markdown output** suits LLM summarization pipelines.
5. **Normalize sources to one schema** before merging.
6. **For long-term daily runs,** add retries with backoff, URL-hash deduplication and error alerts.

### Caveats

- The prices, the free-tier claims and the claims about which platform each site runs on come from forum users and weren't verified.
- The Apify suggestion includes affiliate tracking links.
- The FlareSolverr code example is site-specific.
- Getting around bot protection may break a site's terms of service. Checking for an official feed or API first avoids that.
