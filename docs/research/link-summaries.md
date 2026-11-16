# Link Summaries: Scraping Cloudflare-Protected Sites

Compiled 2026-11-16. 12 links, 10 summaries (3 n8n links merged into #2), plus an analysis of the local Scraper.

## Contents

1. Web Scraping Part 5: How to Bypass Cloudflare (Medium)
2. How do you scrape Cloudflare-protected websites in n8n?
3. How to Bypass Cloudflare When Scraping Protected Websites (Browserless)
4. Crawling a site behind Cloudflare with Screaming Frog: any tips? (Reddit r/TechSEO)
5. How to Bypass Cloudflare when Scraping: The 8 Best Methods (ZenRows)
6. Cloudflare Scraper: How to Bypass Cloudflare With ScrapingBee API
7. I Built a Web Crawler That Scraped Cloudflare Past Their Own Protection (dev.to)
8. /scrape: Scrape HTML elements (Cloudflare Browser Run docs)
9. How to Scrape Cloudflare-Protected Sites Reliably with CRW (fastCRW)
10. Bypass Cloudflare Bot Protection: No Headless Browser (webclaw)
11. Analysis: the local Scraper compared with the methods above

---

## Web Scraping Part 5: How to Bypass Cloudflare (Medium)

- **URL:** https://medium.com/@Mustafa77/how-to-bypass-cloudflare-for-web-scarping-6e04839114d6
- **Author:** "AI & Data Science 604" (Mustafa, a data scientist and AI engineer; 93 followers)
- **Published:** December 25, 2025. 9-minute read. Part 5 of a web-scraping series.
- **Tags:** Web Scraping, Cloudflare, AI, Cloudscraper, Scraper
- **How it was fetched:** WebFetch was blocked (403), so the page was fetched with crawl4ai. The article's images (example error screens and an example Turnstile widget) were not captured.

### TL;DR

This is a conceptual explainer with no code. It sorts Cloudflare's bot detection into two groups:
- **Passive (server-side) checks:** IP reputation, HTTP headers, TLS fingerprint, HTTP/2 fingerprint, and the AI Labyrinth honeypot.
- **Active (client-side) checks:** JavaScript challenges, CAPTCHAs/Turnstile, and tracking of mouse, scroll and click events.

It then lists five countermeasures: open-source solver libraries, residential proxies, Puppeteer, CAPTCHA-solving services, and a browser-matching TLS fingerprint. The main message is that header tricks alone fail. TLS/HTTP/2 fingerprints and JavaScript execution are what matter, and most free solvers are outdated.

### Introduction

- The article cites Backlinko: more than 24 million active websites, at least 20% of all sites, use Cloudflare. That makes it the anti-bot system scrapers run into most often.
- Cloudflare's defences change quickly.

### What Cloudflare is and why sites use it

- Cloudflare is a CDN and web security company. Its Web Application Firewall (WAF) protects against XSS, credential stuffing and DDoS attacks.
- It sits between the user and the site, filtering traffic and speeding up content delivery.
- The **Bot Manager** inside the WAF lets known good crawlers such as Google through. It treats any unrecognised bot, including harmless scrapers, as malicious, so your intent doesn't matter.
- Typical symptoms are a `403 Forbidden` or a Cloudflare bot-manager error page. The article's screenshots of these weren't captured.

### How Cloudflare blocks scrapers

Detection is either **passive**, meaning backend fingerprinting tests, or **active**, meaning analysis that runs in the client.

#### 2.1 Passive techniques

1. **IP address analysis**
   - Each IP has a reputation (also called a risk or fraud score) based on geolocation, ISP and history.
   - Datacenter and known VPN IPs score worse than residential IPs.
   - Sites may geo-block regions they don't serve.
   - Too many requests from one IP get blocked immediately.
2. **HTTP request details**
   - Python `requests` sends a non-browser User-Agent such as `python-requests/2.x`, which is flagged instantly.
   - Requests also get blocked when typical browser headers are missing or a header is outdated.
   - Headers that contradict the User-Agent also get blocked. The article's example: sending `Sec-CH-UA-Full-Version-List` with a Firefox User-Agent, when Firefox doesn't support that header.
   - Cloudflare checks the browser type, language and OS that the headers imply, and flags anything odd.
3. **TLS fingerprinting**
   - The TLS handshake differs between operating systems, browsers, browser versions and HTTP clients. Chrome 121 on Windows 10 has a different fingerprint from Python `requests`, and the same browser on another OS differs too.
   - Fingerprinting methods named: JA3, JARM, CYU. Each gives the same hash for the same client configuration across requests.
   - **How the check works:**
     1. Cloudflare reads the fields of the "client hello" message: cipher suites, extensions and elliptic curves.
     2. It hashes those fields.
     3. It looks the hash up in a database of known fingerprints.
     4. If the hash is an allowed one, it then checks that the User-Agent matches it. A match passes as a browser; a mismatch is flagged as a bot.
4. **HTTP/2 fingerprinting**
   - HTTP/2 adds parameters for concurrency. Cloudflare fingerprints them, especially the **binary frame layer**, and compares them against its database, the same way as TLS.
   - The two checks work together.
   - **Key claim:** TLS and HTTP/2 fingerprints are the hardest passive checks for a request-based bot to control, and the most important ones to get right.
5. **Cloudflare AI Labyrinth**
   - A honeypot powered by generative AI. It sends suspected scrapers into dynamically generated fake content that looks like real user data, wasting their time and resources.
   - It adapts to each bot's tactics, so it's hard to detect.
   - Beating it needs constantly evolving, highly technical techniques.

#### 2.2 Active techniques (client-side)

1. **JavaScript challenge:** A quick script test run in the browser ("Are you a robot?"). Real browsers pass. Many bots get stuck.
2. **CAPTCHA prompts**
   - Triggered by unusual behaviour such as rapid or repeated requests. Can be as simple as an "I'm not a robot" checkbox.
   - **Turnstile:** Cloudflare's non-interactive challenge. It runs in the background and analyses the browser environment, OS, mouse movements, clicks and more.
   - Whether Turnstile appears depends on the **site configuration** (always, occasionally or never) and the **risk level**. A scripted HTTP client may be challenged where a real Chrome isn't.
3. **Event tracking:** Cloudflare watches mouse movement, scrolling and clicks. Without natural, human-looking interaction, a visit looks like a scraper.

### Practical bypass tips (section 3)

**3.1 Cloudflare solver libraries.** Useful mainly against **basic** protection, when you want a solution you control yourself.

| Tool | What it is | Article's note |
|---|---|---|
| **Cfscrape** | Python module that solves challenges | Not updated for years. Likely fails against current Cloudflare. |
| **Cloudscraper** | Library for scraping Cloudflare-protected pages | Has open-source and paid versions. Even the paid tiers often lag behind Cloudflare. |
| **FlareSolverr** | Reverse proxy for Cloudflare-protected sites | Uses Selenium with `undetected-chromedriver` to mimic a real user. |
| **CF-Clearance-Scraper** | Python package | Extracts the `cf_clearance` cookie. |

- Most solvers use a static bypass. Some drive headless browsers, which use a lot of resources and are hard to run in many parallel instances.
- The article says Akamai and DataDome use similar mechanisms and need more sophisticated bypasses.

**3.2 Residential proxies**
- Called one of the most effective methods: rotate IPs, ideally residential ones, which belong to real devices and locations.
- A new IP can be used on every request or after N requests.
- "Sticky" sessions keep one IP for a short time to imitate a natural browsing session.
- The text says "*Our* proxies also allow sticky sessions", which suggests the section was adapted from a proxy vendor's material.

**3.3 Puppeteer**
- A browser automation tool that runs a headless browser.
- It solves JavaScript challenges in real time and lets you capture data after the page loads.

**3.4 CAPTCHA solvers**
- Keep sessions alive when a CAPTCHA appears at scale. They cost extra and aren't foolproof.
- Preventing CAPTCHAs is cheaper and smarter than solving them:
  - rotate IPs
  - add small random delays between requests
  - scroll and interact with page elements
  - send realistic headers and User-Agents, including `Accept-Language` and `Referer`

**3.5 Manage your TLS fingerprint**
- Use Puppeteer or Playwright so the TLS fingerprint matches a common browser.

### Takeaways

1. Cloudflare is the most common anti-bot system (about 20% of sites). It blocks unknown bots by default, whatever your intent.
2. **Passive layers:** IP reputation, header consistency, TLS (JA3/JARM) and HTTP/2 fingerprints, and the AI Labyrinth honeypot.
   **Active layers:** JavaScript challenges, Turnstile/CAPTCHAs and behaviour tracking.
3. Headers have to be consistent with the claimed browser, not just present.
4. TLS and HTTP/2 fingerprints are the hardest part for HTTP-only scrapers. Real browsers (Puppeteer or Playwright) solve this.
5. Free solver libraries such as Cfscrape and Cloudscraper are mostly outdated. FlareSolverr works through undetected-chromedriver but is heavy.
6. A practical stack: a real browser, residential proxies with sticky sessions, human-like pacing and interaction, and CAPTCHA solvers as a last resort.

### Caveats and assessment

- The article explains concepts only. It has no code, tests or success rates.
- Some phrasing ("Our proxies...") and structure closely resemble proxy-vendor blog posts. Treat it as a secondary overview.
- It mentions the AI Labyrinth but gives no way to detect or avoid it.
- Its claim that "Puppeteer manages TLS fingerprints" holds only in that a real Chromium produces a Chrome-like handshake. Headless Chromium still exposes other detectable signals, which the article doesn't cover.
- It doesn't discuss terms of service or legal considerations.

---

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

---

## How to Bypass Cloudflare When Scraping Protected Websites (Browserless)

- **URL:** https://www.browserless.io/blog/how-to-bypass-cloudflare-scraping
- **Author:** Alejandro Loyola, Developer Advocate at Browserless
- **Updated:** November 10, 2026. Test runs dated October 23, 2026.
- **Type:** Vendor blog post. It is a technical guide and also a product pitch, because Browserless sells the managed stealth browser the article ends up recommending.
- **Note on this summary:** The page was fetched in condensed form, so the article's code samples are described here rather than copied verbatim.

### TL;DR

- Cloudflare can stack up to four detection layers:
  - bot scores and rate limits
  - static header and behaviour rules
  - TLS fingerprinting (JA3/JA4)
  - JavaScript challenges and Turnstile, Cloudflare's CAPTCHA replacement
- Do-it-yourself setups need constant upkeep:
  - rotating proxies
  - Puppeteer or Playwright with a stealth plugin
  - an HTTP client that imitates Chrome's TLS handshake
- Open-source solvers (FlareSolverr, Cloudscraper) lag behind Cloudflare's newer challenges.
- The article's answer is Browserless's hosted stealth browser, which solves challenges including Turnstile. It can be used three ways:
  - a Puppeteer connection
  - the `/unblock` REST API
  - `page.solve()` in its BAP SDK

### Opening point

The same URL can return different responses to Python `requests` and to Chrome. The difference comes from signals a real browser sends without being told to, such as its TLS handshake and its JavaScript execution.

### How Cloudflare detects scrapers

Cloudflare sits in front of the site as a reverse proxy, so it inspects every request before the origin server sees it. Not every site turns on every layer.

| Layer | What it does |
|---|---|
| **Bot score and rate limits** | Each request gets a score from 1 to 99 (low means likely a bot). Rate limits cap requests per IP. |
| **Detection IDs (static rules)** | Flag patterns no human browser produces, such as headers in an unusual order. |
| **JA3/JA4 TLS fingerprinting** | Each client library has a distinctive TLS handshake, so Python `requests` doesn't look like Chrome. Granular scores and these fingerprints are Enterprise Bot Management features. |
| **JS challenges and Turnstile** | Injected JavaScript must run in a browser. Turnstile is Cloudflare's CAPTCHA replacement. |

**Signs you've been blocked:**
- A **403** with a "Just a moment..." page and a `cf-mitigated: challenge` response header.
- A **429**, which means you hit a rate limit.
- A WAF block page.

**State to keep:** After passing a challenge you need to keep the `cf_clearance` cookie and the session state, or you'll be challenged again.

### Legal and ethical checks the article lists first

- Read the site's terms of service and the data protection laws that apply.
- Respect `robots.txt` where reasonable.
- Don't collect personal data without a lawful basis.
- Don't access pages you aren't permitted to load.

### Do-it-yourself techniques

1. **Proxy rotation**
   - Spreads requests across many IP addresses.
   - Datacenter IPs are cheap, but Cloudflare already knows them and gives them a poor reputation.
   - Residential IPs have better reputation and cost more.
2. **Headless browsers with stealth plugins (Puppeteer, Playwright)**
   - Behave more like a real user than an HTTP client does.
   - Stock headless Chrome gives itself away through `navigator.webdriver = true` and `HeadlessChrome` in the user-agent string.
   - Stealth plugins patch those giveaways. Scripted, human-like mouse and typing actions help too.
   - On strict sites, run full Chrome with a visible window (headful).
3. **TLS fingerprint matching**
   - `requests`, `axios` and default `curl` all have non-Chrome TLS handshakes.
   - The article suggests **curl_cffi** for Python, which imitates Chrome's handshake.
   - Real browsers don't have this problem.
4. **Solving JavaScript challenges**
   - A real browser runs the challenge and receives `cf_clearance`.
   - Stock headless browsers are often flagged anyway.
   - Turnstile on strict settings can need a full stealth setup or a CAPTCHA-solving service.

**Code example (described, not copied):**
- **What it does:** A Puppeteer script that combines proxy rotation, `puppeteer-extra` with the stealth plugin, and a response-status check.
- **Test target:** nowsecure.nl, a Cloudflare test page. The article notes it doesn't challenge every IP, so a pass there proves little.
- **Verdict:** Fine for basic challenges, but it tends to stall on stricter sites.
- **Staleness:** The stealth plugin hasn't had a release since **March 2023**.

### Open-source solvers and their limits

- **FlareSolverr**
  - A proxy server that uses a headless browser to clear the challenge and returns the HTML and cookies.
  - Its own README says none of its CAPTCHA-solver integrations currently work.
  - It handles Turnstile by having you specify how many Tab key presses it takes to reach the checkbox.
- **Cloudscraper**
  - A Python `requests` add-on that solves JavaScript challenges without a browser.
  - Turnstile support exists only in v3.0.0, which is on GitHub but not PyPI.
  - The PyPI version is still 1.2.71 from **April 2023**.

### The Browserless approach (product section)

Browserless hosts the browser and handles stealth, proxies and challenge solving. You can reach it three ways:
- a Puppeteer script
- the `/unblock` REST endpoint
- **BAP**, its own Browser Automation Protocol SDK

| Feature area | How it works |
|---|---|
| **IP and sessions** | Built-in residential and datacenter proxies. `page.proxy()` uses residential IPs by default. Sticky sessions keep the same IP across requests. |
| **Fingerprint emulation** | The `/stealth` route adds fingerprint protections, which the article claims are stronger than `puppeteer-stealth`. `emulationOs` picks a consistent OS profile. BAP adds human-like delays to `type()` and `click()`. |
| **Challenge solving** | `page.solve({ type: "cloudflare" })` handles JS challenges and Turnstile. `solveCaptchas=true` turns on solving in Puppeteer sessions. |
| **Fallback** | If a solve fails, `page.liveURL()` gives a live link so a person can finish the challenge by hand. |

**Examples the article shows, with its reported results:**
- **BAP script with a sticky residential IP:** about **14 s** to solve.
- **Puppeteer-core connection to `/stealth`:** page loaded in **under 10 s**.
- **`/unblock` POST:** returned about **180 KB** of HTML plus cookies.
- **Batch script with a concurrency limit:** no timing given.

**Caveat the article gives:** BAP is not a drop-in replacement for Puppeteer. It lacks `page.mouse`, `page.keyboard`, frames and browser contexts.

### Scaling

- Run sessions in parallel batches with a concurrency limit.
- Use `Promise.allSettled` so one failed page doesn't stop the whole batch.
- Raise concurrency gradually and stay within your plan's limits.
- Bursts of requests to a single site can trigger rate limits.

### Conclusion: match the tool to what the site checks

| Site checks | Enough to get through |
|---|---|
| Headers and IP reputation only | Residential proxies plus a TLS-impersonating client such as curl_cffi |
| JavaScript challenges and Turnstile | A real browser |
| Strict bot management | A real browser plus stealth patches |

- **Pitch:** Browserless's `/smart-scrape` API starts with plain HTTP and steps up to a browser, and then to CAPTCHA solving, only when it has to.
- **Ending:** The article closes with a sign-up call to action.

### FAQ highlights

- **Do you always need a Turnstile solver?** No. A good stealth browser often passes on its own. Interactive checkbox challenges do need a solver.
- **Can you get through without a headless browser?** Sometimes, but not reliably. Turnstile needs a real browser. `/unblock` gives an HTTP-style interface while running a browser behind it.
- **`/chromium/bql` or `/stealth/bql`?** `/chromium/bql` is faster on unprotected sites. `/stealth/bql` is the one for Cloudflare-protected sites.
- **Playwright?** Works the same way. Connect with `connectOverCDP()` to Browserless's `/stealth` route.

### Takeaways

1. **Cloudflare stacks its checks:** IP reputation, then header rules, then TLS fingerprint, then JavaScript and Turnstile. Find out which layers a target uses before choosing tools.
2. **Spot a challenge by its signs:** a `cf-mitigated: challenge` header, a 403 "Just a moment..." page or a 429. Keep `cf_clearance` and the session once you're through.
3. **A plain HTTP client can't get past JavaScript challenges.** Using curl_cffi to match Chrome's TLS handshake only beats the fingerprint layer.
4. **Puppeteer-stealth (last release March 2023), FlareSolverr and Cloudscraper on PyPI are stale.** They work only against weak setups.
5. **The reliable routes:**
   - a real, stealth-patched browser plus residential IPs, run and maintained yourself
   - a managed service, at a cost
6. **Scale carefully:** use concurrency limits and `allSettled`, and ramp up slowly.

### Caveats

- This is vendor content. The comparisons favour Browserless, and its timing and size numbers come from one test run on one test page.
- The claim that Browserless's stealth beats `puppeteer-stealth` isn't independently tested in the article.
- The article itself notes that legal and terms-of-service limits apply.

---

## Crawling a site behind Cloudflare with Screaming Frog: any tips? (Reddit r/TechSEO)

- **URL:** https://www.reddit.com/r/TechSEO/comments/1kaimt2/crawling_a_site_behind_cloudflare_with_screaming/
- **Type:** Reddit thread in r/TechSEO
- **Posted:** Around April 29, 2025 (shown as "2y ago"). Original poster: u/Khione.
- **Size:** About 12 top-level answers. Vote scores were not captured.
- **How it was fetched:** WebFetch is blocked for reddit.com, so the page was fetched with crawl4ai. Collapsed "More replies" branches were not expanded.

### TL;DR

An SEO wants to crawl a site behind Cloudflare with Screaming Frog (a desktop SEO crawler) and gets mixed 403s and 200s. It turns out to be **their own site**. That makes the clean fix a **Cloudflare WAF allow rule**: whitelist a static IP, or a custom/default Screaming Frog User-Agent. For sites you don't control, the advice is to slow down and crawl single-threaded with a Chrome User-Agent. Spoofing Googlebot is a bad idea, because Cloudflare checks whether the request comes from Google's real IP ranges.

### Original post (u/Khione)

- They're crawling a site behind Cloudflare. Screaming Frog is either blocked outright or returns a mix of 403 and 200 responses.
- **Question:** How do you configure Screaming Frog to crawl Cloudflare-protected sites without triggering a block?

### Answers, grouped by approach

**1. If it's your own site: whitelist yourself in Cloudflare.** This was the consensus best answer.
- **u/tamtamdanseren:**
  - First asked whether it's the poster's own site or one crawled without permission. Without permission, slow down.
  - If it's your own site, add an exception in Cloudflare's Security WAF rules, ideally keyed to a stable IP.
  - The poster confirmed it's their own site and said they'd set up a WAF exception for their static IP.
- **u/kapone3047:**
  - Against temporarily turning off bot protection.
  - Instead, set a **custom User-Agent** in Screaming Frog and add a Cloudflare **allow rule** for that User-Agent.
  - Side benefit: your crawler traffic is easy to filter out of server logs and Google Analytics. u/More-Sprinkles973 agreed.
- **u/merlinox:** Keep Screaming Frog's default "Screaming Frog" User-Agent and whitelist it in Cloudflare. The alternative is a browser User-Agent with a slower crawl.
- **u/annepgill:** Whitelist your IP in Cloudflare if you have access.

**2. Don't fake Googlebot.**
- **u/julienguil:**
  - A well-configured Cloudflare can't be fully bypassed.
  - Security teams can do a reverse DNS lookup to check whether a "Googlebot" User-Agent really comes from Google's IP ranges.
  - Recommendations:
    - slow the crawl down and use a Chrome User-Agent, which is sometimes tolerated at low speed
    - ask for a dedicated internal SEO User-Agent to be whitelisted, but only for your own company's or an official partner's site
- **u/Leading_Algae6835:** The blocks probably happen because the crawl uses a Googlebot User-Agent from a non-Google IP. Switch to the Screaming Frog User-Agent, or change Cloudflare settings if you really need to mimic Googlebot.
- **u/Disco_Vampires:** Pointed to Screaming Frog's official FAQ entry, "How do I crawl with the Googlebot user-agent for sites that use Cloudflare?" (screamingfrog.co.uk/seo-spider/faq/).

**3. Slow down and look like a browser** (for sites you don't control).
- **u/billhartzer:** Change the User-Agent and crawl with **one thread**. Screaming Frog has a help doc on this.
- **u/WaySubstantial573:** Set the User-Agent to Chrome.
- **u/jeanduvoyage:** Slow the crawl down.
- **u/NE_Strawberry:** "Bingbot FTW." A one-line suggestion to use the Bingbot User-Agent, with no explanation. It is subject to the same IP-verification problem as Googlebot.

**4. Other options (u/annepgill)**
- Screaming Frog **List mode** (crawl a supplied URL list rather than spidering), plus a spoofed User-Agent and crawl delays.
- If you can't get whitelisted, use a headless browser such as Puppeteer, or the site's API if one exists.
- Asked whether anyone has tried **authenticated sessions** in Screaming Frog. No answer was captured.

### Takeaways

1. **Mixed 403/200 responses** usually mean rate-based or bot-score blocking. Lowering speed and concurrency often helps on its own.
2. **On a site you control, configure Cloudflare; don't try to bypass it.** Add a WAF custom rule or skip rule for:
   - your static IP, or
   - a unique crawler User-Agent, which also makes your crawl traffic easy to filter out of logs and GA.
3. **Don't spoof Googlebot or Bingbot.** Cloudflare (and good security teams) check those User-Agents against the search engines' real IP ranges, so a fake one gets blocked faster.
4. **On sites you don't control:** use a Chrome User-Agent, a single thread and slow crawl speed. If you need consistency, use a headless browser or an official API.
5. Screaming Frog's own FAQ has a Cloudflare-specific entry. Read it first.

### Caveats

- This is short, informal advice from 2025, without config screenshots or exact Cloudflare rule syntax.
- Vote counts and collapsed replies weren't captured, so the "best" ranking isn't visible.
- One commenter (u/tamtamdanseren) raised permission and ethics: crawling a site you don't own without permission is different from crawling your own.

---

## How to Bypass Cloudflare when Scraping: The 8 Best Methods (ZenRows)

- **URL:** https://www.zenrows.com/blog/bypass-cloudflare
- **Author:** Idowu Omisola, Technical Writer at ZenRows. Includes quotes from ZenRows engineers Matheus Canhizares (Senior Scraping Browser Engineer) and Jesse Sommeling (Full Stack Developer).
- **Dates:** Published March 5, 2023. Updated May 6, 2026. Marked as a 65-minute read.
- **Type:** Vendor blog. ZenRows sells a scraping API, which the article recommends as the best method.
- **How it was fetched:** crawl4ai, full text. Screenshots and the benchmark chart were not captured.

### TL;DR

This is the most complete guide of the set. It contains:
- a table of 10 methods rated on whether they still work, success rate, complexity and scale
- a table of Cloudflare error codes with a fix for each
- benchmark success rates for open-source solvers and stealth browsers
- working code for:
  - Camoufox
  - SeleniumBase UC
  - reusing the `cf_clearance` cookie in a plain HTTP client
  - 2Captcha
  - curl_cffi
  - the ZenRows API
- a step-by-step reverse-engineering walkthrough of Cloudflare's JavaScript challenge on G2
- a detection section that adds per-domain ML models (2025), canvas fingerprinting (Google Picasso) and the AI Labyrinth

**Verdict:**
- **Dead:** Cloudscraper, Cfscrape and the Puppeteer, Playwright and Selenium stealth plugins.
- **Best open source:** Byparr, FlareSolverr, Camoufox and SeleniumBase UC. All are heavy and hard to scale.
- **Production:** a managed API, meaning ZenRows.

### Key takeaways (as stated in the article)

1. Cloudscraper, Cfscrape, Puppeteer Stealth and Playwright Stealth are obsolete.
2. Best open-source tools by benchmark success rate:

   | Tool | Success rate |
   |---|---|
   | Byparr | 92.16% |
   | FlareSolverr | 90.38% |
   | Camoufox | 88.58% |
   | SeleniumBase UC Mode | 80.76% |

   All of them are hard to scale because each one runs a full browser.
3. After solving a challenge once, take the `cf_clearance` cookie and reuse it in lightweight HTTP requests.
4. The AI Labyrinth serves fake, AI-generated content with a **200 OK**. Validate the content; don't trust the status code.
5. DIY reverse engineering works, but Cloudflare rotates its encryption keys, so it becomes a full-time maintenance job.
6. For production, a managed API is "the only approach" that covers every layer with no maintenance. This is the vendor's claim.

### Quick-reference table of methods

| Method | Still works? | Success | Complexity | Scale | Best for |
|---|---|---|---|---|---|
| Web scraping API (e.g. ZenRows) | Yes | Very high | Easy | Very high | Production, no infrastructure |
| Camoufox | Yes | High | Moderate | Low | Sites that rely heavily on Turnstile |
| SeleniumBase UC Mode | Yes | High | Moderate | Low | Local debugging and testing |
| Solvers (Byparr, FlareSolverr, Zendriver) | Yes | High | Moderate | Low | Self-hosted local setups |
| CAPTCHA services (2Captcha) | Yes | Medium | Hard | Low | Sites with active Turnstile |
| Residential proxies | Partly | Medium | Moderate | Mid | Only IP bans and geo-blocks |
| Calling the origin server directly | Partly | Low | Hard | Low | Only origins that aren't protected |
| Reverse-engineering the JS challenge | Yes | Very high | Very hard | High | DIY production infrastructure |
| Cloudscraper / Cfscrape | No | Very low | Easy | N/A | Avoid |
| Puppeteer, Playwright or Selenium stealth plugins | No | Very low | Easy | N/A | Avoid |

### What Cloudflare is

- A CDN and web security company. Its Web Application Firewall (WAF) blocks XSS, credential stuffing and DDoS attacks.
- More than 24 million sites use it, according to Backlinko.
- Its Bot Manager lets known crawlers such as Googlebot through and treats unknown bots as threats, whatever their intent.
- **New since 2025, AI Labyrinth:** an adaptive honeypot that answers suspected bots with 200 OK pages of hallucinated content to waste your crawl budget. The article says to use entropy-based content validation to catch it.

### Cloudflare error codes and what to do about each

| Code | Meaning | Cause | Fix |
|---|---|---|---|
| 1003 | Direct IP access not allowed | Request hit the origin IP without going through Cloudflare | Request the domain, not the raw IP |
| 1006 / 1007 / 1008 | Access denied | IP is blacklisted | Switch to a clean residential proxy |
| 1009 | Region blocked | The site is geo-restricted | Use a residential proxy in an allowed region |
| 1010 | Suspicious browser signature | TLS or HTTP/2 fingerprint doesn't match | Use a stealth browser, or make the TLS fingerprint match the User-Agent |
| 1015 | Rate limited | Too many requests from one IP | Slow down and rotate proxies per session |
| 1020 | Request looks malicious | WAF detected bot behaviour | See the troubleshooting section |
| 403 | Forbidden | General WAF block, often a fingerprint or header mismatch | See the troubleshooting section |
| Turnstile | "Checking your browser" | Active challenge triggered | A CAPTCHA solver, a stealth browser with auto-solve plus good proxies, or reusing `cf_clearance` |
| Waiting Room | "Checking if the site connection is secure" | JS challenge not solved | Solve the JS challenge, or use an API |

### Why standard tools fail

**HTTP clients (`requests`, `httpx`, cURL, Axios, Got)**
- `requests.get("https://scrapingcourse.com/cloudflare-challenge")` returns **403**.
- Three reasons:
  1. The `python-requests/2.x` User-Agent.
  2. Missing browser headers.
  3. A TLS fingerprint that belongs to a non-browser client.
- Every HTTP client fails for the same reasons unless its fingerprint is patched.

**Plain headless Playwright**
- Gets the "Just a moment..." / "Checking if the site connection is secure" page.
- Reasons:
  - it lacks the browser environment properties the JS challenge looks for
  - `navigator.webdriver = true`
  - its User-Agent contains `HeadlessChrome`

### Method 1: Cloudflare solvers (self-hosted reverse proxies)

- **What they do:** Start a browser, solve the challenge, and return the cookies or tokens (such as `cf_clearance`) your scraper needs.
- **Good for:** Small and medium jobs that you host yourself.

| Solver | Success rate | Notes |
|---|---|---|
| **Byparr** | 92.16% | Built on Camoufox (a patched Firefox). Best on Turnstile, but slower than FlareSolverr. |
| **FlareSolverr** | 90.38% | Was unreliable, but improved after a recent update. Uses patched Selenium with Undetected ChromeDriver. **No support for authenticated proxies**, which limits IP rotation. |
| **Zendriver** | 62.68% | A hard fork of Nodriver. Handles Turnstile embedded in forms, struggles with full-page (interstitial) challenges. Only for small tests. |

**Solvers to avoid:**
- **Cloudscraper:** caught by passive fingerprinting. Low success rate.
- **Nodriver:** fails full-page challenges without a manual click. No Python 3.14 support. Unresolved issues and signs it is barely maintained.
- **Cf-Clearance-Scraper:** its cookie extraction often fails, and setup is complex.
- **Cfscrape:** unmaintained.

### Method 2: Hardened (stealth) headless browsers

- **What stealth browsers fix:**
  - `navigator.webdriver = true`
  - `HeadlessChrome` in the User-Agent
  - missing runtime properties the challenge checks for
  - TLS and HTTP/2 fingerprints that don't match the claimed browser
- They patch at the **browser** level, which is why they beat header spoofing.

**2026 benchmark (ZenRows internal):**

| Tool | Success rate | Best for |
|---|---|---|
| Camoufox | 88.58% | Strict targets. Best accuracy, but the **slowest**. A Firefox hard fork that spoofs at the engine level. |
| SeleniumBase UC Mode | 80.76% | Local debugging and small-scale work. Selenium API, so the easiest for Selenium users. |
| Pydoll | 78.76% | Async-first Chromium with no WebDriver protocol, which removes a key detection signal. |
| Scrapling (StealthyFetcher) | 58.03% | Adaptive request logic. |
| Puppeteer Real Browser | 57.36% | Best Node.js option, and fast, but weak. |

**Camoufox example**
- Settings: `headless=False`, `humanize=True`, `os="windows"`, `persistent_context=True`, `user_data_dir="user_data"`.
- **First run:**
  - Open the page with a visible window and **click the Turnstile checkbox by hand**. The article advises against guessing click coordinates, because they vary by device and site.
  - The `cf_clearance` cookie is saved in `user_data`.
- **Later runs:** Switch to headless. The saved cookie is reused automatically while it stays valid.

**SeleniumBase UC example**
- The code:
  1. `Driver(uc=True)`
  2. `uc_open_with_reconnect(url, reconnect_time=4)`
  3. `uc_gui_click_captcha()`
  4. Check the page title.
- Output: "Cloudflare bypassed successfully".
- **Limits:**
  - The GUI click only works with a visible window, which is a problem on servers.
  - It doesn't reuse cookies.
  - Launching a browser window every time uses a lot of memory, so it doesn't scale.

**Warning:** Open-source stealth tools can stop working whenever Cloudflare updates.

**Stealth tools to avoid:**
- **`puppeteer-extra-plugin-stealth`:** no meaningful update in more than 3 years, and Cloudflare detects its patches.
- **Playwright Stealth:** neither the original (stale since 2023) nor the maintained Python fork works.
- **`selenium-stealth`:** unmaintained. Use SeleniumBase UC instead.

### Method 3: Smart proxies

- Proxies alone don't bypass Cloudflare. They do fix IP reputation and geo-blocks, and without a trusted IP even a good stealth browser eventually fails mid-scrape.
- **Datacenter and VPN IPs** have poor trust scores. **Residential IPs** from real ISPs score much better.
- **Sticky sessions:** if your IP changes in the middle of a challenge, the trust score resets and the challenge restarts. Keep one residential IP for:
  - multi-page navigation
  - submitting forms on Turnstile-protected pages
  - logged-in sessions
- **IPv6 residential proxies:**
  - Cloudflare's reputation scoring for IPv6 is less mature, and the address pool is huge, so fewer addresses are flagged.
  - The target must support IPv6. Check with `curl -6 https://targetsite.com`; "Could not resolve host" means it doesn't.
  - Not every provider offers IPv6.
- Combine proxies with a stealth browser or an API to get through every layer.

### Method 4: Calling the origin server directly (skipping the CDN)

- **Idea:** Find the site's real server IP and talk to it directly, so traffic never passes through Cloudflare.
- **Increasingly unreliable:**
  - **Cloudflare Tunnel** routes origin traffic through Cloudflare, so the origin IP isn't exposed.
  - **Authenticated Origin Pulls** make the origin reject any request without Cloudflare's client certificate.
  - Many origins only accept traffic from Cloudflare's IP ranges.
- **Step 1, find the origin IP:**
  - Leaky DNS records for mail servers, subdomains or legacy hosts.
  - Shodan and Censys (internet-wide scanners).
  - CloudFlair and CloudPeler (tools built to find origins behind Cloudflare).
  - Historical DNS from before the site moved to Cloudflare, via SecurityTrails or ViewDNS.info.
- **Step 2, request the origin:**
  - Send the right `Host` header so the server knows which site you want, for example `curl -H "Host: example.com" http://<origin-ip>`.
  - Or map the domain to the origin IP in `/etc/hosts`. This doesn't scale across machines.

### Method 5: Turnstile

**Two forms:**
- **Managed (embedded):** inside a login or checkout form. The token is needed to submit the form.
- **Non-interactive interstitial:** a full-page challenge, also called the waiting room.

Turnstile has no image puzzles. It scores browser signals, mouse behaviour and the environment, then issues a token.

**When it appears:**
- **Always-on mode:** every visit, common on login and checkout pages. Even a real browser on a clean residential IP is challenged every time.
- **Risk-triggered mode:** only when the traffic looks suspicious. A clean IP, proper headers and a matching TLS fingerprint may never trigger it.

**Strategy:**
- Risk-triggered: fixing the fingerprint and proxy quality may be enough.
- Always-on: you need cookie reuse or a CAPTCHA solver.

**The `cf_clearance` cookie:** issued after a successful solve. It lasts **30 minutes** by default; sites can configure it shorter or longer.

**Reusing the cookie (Camoufox to `requests`):**
1. Solve the challenge by hand once in a visible Camoufox window with a persistent profile.
2. Record `navigator.userAgent`.
3. Read `cf_clearance` from the profile's SQLite cookie database: `SELECT value FROM moz_cookies WHERE name='cf_clearance'` in `cookies.sqlite`.
4. Set that User-Agent and cookie on a `requests.Session`.
5. Result: **200** with the protected page's HTML, and no browser running.

**Important:** The cookie is tied to the **IP address and device fingerprint** that solved the challenge. Use the same User-Agent and IP or the cookie is invalid immediately. This works best for scraping many pages of one domain within the 30-minute window.

**2Captcha with Selenium (for always-on Turnstile):**
- Real human workers solve the challenge and return a token.
- Steps:
  1. Read `data-sitekey` from the `.cf-turnstile` element.
  2. Call `solver.turnstile(sitekey=..., url=...)`.
  3. Write the token into `input[name="cf-turnstile-response"]` with JavaScript.
  4. Click submit and wait for the success or error message.
- Demo page: 2captcha.com/demo/cloudflare-turnstile.

**Limits of CAPTCHA services:**
- Human solving adds **5 to 15 seconds** per challenge.
- You pay per solve.
- Tokens expire quickly, so you must submit fast.
- It isn't a full bypass: if your IP or TLS fingerprint is already flagged, a token doesn't help. You still need clean proxies and headers.

**Tip:** Some sites only show Turnstile at certain times or protection levels. Scraping off-peak, for example at weekends, may avoid it.

### Method 6: Waiting room and reverse-engineering the JS challenge (a deep dive on G2.com)

**The waiting room**
- The "Verify you are a human..." / "...needs to review the security of your connection" page.
- Also called the JS challenge or the "I'm Under Attack" page.
- The browser solves challenges for a few seconds, up to about 10 on strict sites, then either redirects to the site or shows "Access Denied".

**Step 1: The request flow in DevTools' Network tab**
1. `GET /` returns the waiting-room HTML. An inline script sets `window._cf_chl_opt` with values such as `cType`, `cRay` (the Ray ID) and `cHash`, then loads the "initial challenge" script. The inline script changes on every request.
2. `GET /cdn-cgi/challenge-platform/h/g/orchestrate/jsch/v1?ray=<rayID>` returns the obfuscated initial challenge script. It also changes on every request.
3. `POST /cdn-cgi/challenge-platform/h/g/flow/ov1/<parsedString>/<rayID>/<cHash>` with the body `v_<rayID>=<solution>` returns a long base64 blob.
4. A second POST to the same endpoint sends the answer to the second challenge and returns another base64 blob.
5. A final `POST /` with encrypted form data returns **the real page plus the `cf_clearance` cookie**.

Everything in this flow is encrypted or random-looking, so it can't be reverse-engineered from the outside.

**Step 2: Debugging**
- Cloudflare had **no anti-debugging** at the time of writing.
- Set an XHR/fetch breakpoint in DevTools, clear cookies and reload the page.
- **String concealing:** one function (called `c` here) is called more than 1,000 times, each with a hex-string argument, and returns a hidden string. Running it in the console reveals the strings.
- Once simplified, the code shows `JSON.stringify(window._cf_chl_ctx)` being encoded and sent as `v_<cRay>=...` through an `XMLHttpRequest`.
- The second ("main") challenge script never appears as a GET request. It is decrypted from the first POST's response and run with `new window.Function(decrypt(ax, responseText))()`. It shows up as a `VM###` script.
- Matheus Canhizares (ZenRows): the encryption keys and challenge IDs (`cRay`, `cvId`) can rotate **as often as every 30 minutes**, so doing this by hand doesn't scale.

**Step 3: Deobfuscation**
- **Obfuscation techniques found:**
  - **String concealing.**
  - **Control-flow flattening:** an infinite loop plus a `switch` dispatcher, with an instruction-pointer array.
  - **Proxy functions:** every `+`, `-` and `===` is wrapped in a function.
  - **Atomic operations:** constants written in a JSFuck-like style, e.g. `(!+[] + !![] ...)`.
- A generic deobfuscator can't read it. You need a **custom AST-based (Abstract Syntax Tree) deobfuscator** that transforms each new script dynamically.
- `cRay` is the decryption key for the second-stage payload, which is why static deobfuscation is useless.

**Step 4: What the deobfuscated script does**
- **Encryption:** the `ax` function is a custom decryption routine. It XORs and shifts character codes to decrypt the second-stage script, using `_cf_chl_opt.cRay` as the key.
- **Turnstile loader:** sets up `window.turnstile` with `ready`, `execute`, `render`, `reset`, `getResponse` and `isExpired`.
- **Canvas fingerprinting functions:** random shadows, colours and quadratic curves drawn on a canvas.
- **Timestamp checks:** many `Date.now()` deltas.
- **Event listeners** for mouse movement, clicks and key presses.
- **Automation checks:**
  - `navigator.webdriver` (`wb`)
  - PhantomJS globals `callPhantom` / `_phantom` (`wp`)
  - and others

### Method 7: DIY bypass

**Passive layer**
- Residential proxies rotated per session, geo-targeted to the site's region. A specialised "Cloudflare CAPTCHA proxy" if you're still blocked.
- Send the **full browser header set, in the correct order**, with matching versions.
- **Match the TLS and HTTP/2 fingerprint** to the browser you claim to be:

  ```python
  from curl_cffi import requests
  requests.get(url, impersonate="chrome")
  ```

  curl_cffi fixes the fingerprint only. It can't solve the JS challenge or Turnstile.
- Getting past the passive layer may skip the active checks entirely.

**Active layer**
- **Rebuild the challenge solver:** the order of checks, plus encrypting and decrypting the payloads. Use AST-based tooling.
- **Collect real device data:** canvas fingerprints are nearly impossible to generate algorithmically. Gather real ones with a collector script on a high-traffic page, and use a varied pool so a reused fingerprint doesn't give you away.
- **Or run the challenge in a real browser, or a sandbox such as JSDOM.** Slower than a request-based solver, and Cloudflare detects sandboxes, so you still need to deobfuscate.

**Maintenance reality**
- Challenge scripts change often, so the deobfuscator must keep up with new patterns.
- `cRay` keys rotate, so decryption must be stateless and per request.
- Cloudflare's per-domain ML models mean each target needs tuning.
- New Chrome and Firefox releases change TLS fingerprints and API checks.

### Method 8: Scraping at scale with an API

**Why self-hosting breaks down at scale:**
- **Browser cost:** every stealth session runs a full browser, which is memory-heavy and slow. Camoufox has the best success rate but is slowest. Puppeteer Real Browser is fastest but has the lowest success rate (57.36%).
- **Session isolation:** Cloudflare links sessions that share a profile, cookies or fingerprint, and flags the whole batch. Each session needs its own profile, proxy and fingerprint. One shared `cf_clearance` can cause cascading blocks.
- **Version pinning:** browser updates silently break stealth patches. Pin versions in container images and monitor for failures.
- **Proxy management at scale:** a section heading with no body text in the captured page.

**Self-hosted vs managed:**

| Infrastructure | RAM per session | Success | Maintenance | Best for |
|---|---|---|---|---|
| Self-managed stealth browsers | High | High | High | Small teams, low volume |
| Kubernetes browser fleet | High | High | Very high | Large teams with DevOps capacity |
| Self-managed proxies | Minimal | Medium | Medium | IP rotation only |
| Manual reverse engineering | None | Potentially very high | Very high | Dedicated scraping engineers |
| Managed API (ZenRows) | None | Very high | None | Production, any volume |

**ZenRows pitch:**
- "Adaptive Stealth Mode" adjusts to each site's anti-bot setup automatically.
- One call: `GET https://api.zenrows.com/v1/` with `url`, `apikey` and `mode=auto`.
- Returns the full HTML of the scrapingcourse.com challenge page ("You bypassed the Cloudflare challenge! :D").
- Free tier: 5,000 credits a month, no card required.

### Troubleshooting

| Problem | Likely cause | Fixes |
|---|---|---|
| **1020 or 403** | IP reputation, TLS fingerprint or headers | Clean geo-targeted residential proxy. Full browser header set. If you're using an HTTP client, switch to a stealth browser or API. |
| **1015 or 429** (rate limited) | Too many requests from one IP | Sticky sessions with per-session rotation. Random delays. Honour `Retry-After`. |
| **Turnstile loop** | Token in the wrong field, or expired | Inject into `cf-turnstile-response`. Submit faster. IP and fingerprint must match the session that solved it. |
| **Headless browser blocked** | Automation signals leaking | Use Camoufox or SeleniumBase UC. **Don't block images, JS or CSS**, because Cloudflare loads them for its checks. Run with a visible window on the first launch. |
| **Residential proxies blocked** | Overused or shared pool, or a geo mismatch | New pool or provider. Geo-target the site's region. Sticky sessions. |

### How Cloudflare detects bots (reference section)

**Passive checks**
- **IP:** risk score from geolocation, ISP and history. Also abuse reports, known proxy and Tor exit nodes, and regions the site doesn't serve. A clean residential IP from the wrong country can still be blocked.
- **Headers:** Cloudflare knows the exact header set and **order** for each browser version. Missing, out-of-order, mismatched or outdated headers are flagged. Example: `Sec-CH-UA-Full-Version-List` with a Firefox User-Agent.
- **TLS:**
  - **The fingerprint:** a JA3, JARM or CYU hash of cipher suites, extensions, curves and their order. Each OS, browser and version combination is unique; Chrome 121 on Windows is different from Chrome 121 on macOS.
  - **The User-Agent check:** Cloudflare checks the fingerprint **matches the User-Agent you announce**.
  - **"Impossible" combinations:** Canhizares says Cloudflare flags things like Chrome 144 headers with a TLS stack that lacks **GREASE** (random extension values real Chrome adds).
- **HTTP/2:** fingerprints SETTINGS frames, window-update values and header-compression tables. Works alongside TLS, so passing TLS but failing HTTP/2 still gets you blocked. The article calls these the hardest checks for request-based scrapers because they sit below the HTTP layer.

**Active checks**
- **JS challenge and event tracking:** invisible listeners for mouse curves, clicks, keys, scrolling and timing. Bots show static, repeatable patterns, such as fixed scroll rates or forms filled instantly without typos.
- **Canvas fingerprinting (Google Picasso):**
  - The browser renders a canvas image and the result is hashed. The hash reflects the GPU, the OS font rendering and the browser's image pipeline, so it's very hard to spoof.
  - Sommeling: it measures the OS font engine's **subpixel anti-aliasing**, and headless Linux without GPU acceleration is a big bot signal that basic stealth plugins miss.
- **Environment APIs:**
  1. **Browser-specific objects**, e.g. `window.chrome` existing alongside a Firefox User-Agent is a mismatch.
  2. **Timestamps** (`Date.now()`, `performance.timing.navigationStart`): browsing too fast or impossible values.
  3. **Automation properties** such as `document.__selenium_unwrapped` and `window.callPhantom`.
  4. **Sandbox detection:** a Node.js `process` object, or `Function.prototype.toString` revealing patched functions.
- **Turnstile:** shown depending on the site's configuration and the risk level. This decides whether cookie reuse is enough or active solving is needed.

**Per-customer ML models (new in 2025)**
- Cloudflare trains a model per domain on that site's legitimate traffic.
- A bypass that works on one site can fail on another at the same security level. Big e-commerce sites have the sharpest models.
- So there's no universal configuration. ZenRows says it adapts per target.

**AI Labyrinth**
- **The risk:** a scraper can collect plausible but entirely fake data for hours.
- **How to detect it:**
  - entropy-based validation
  - checking for structural inconsistency: odd link graphs, mismatched internal references, content that doesn't fit the site's known topics
  - most reliable: cross-checking a sample against known-good pages from the same domain

### Conclusion

- 2026 Cloudflare is layered:
  - passive network fingerprinting
  - JS challenges
  - Turnstile
  - per-domain ML models
  - the AI honeypot
- No single tool works everywhere.
- The same methods apply to Akamai and DataDome.
- Pick by scale and how much maintenance you can tolerate: open-source tools for tests and low volume, a managed API when reliability matters.

### FAQ highlights

- **Python route:**
  - Passive-only sites: `curl_cffi` with `impersonate="chrome"`.
  - JS challenge or Turnstile: Camoufox or SeleniumBase UC.
  - Otherwise: an API.
- **Main causes of blocks:** IP reputation, fingerprint mismatch or automation signals. If you still fail after fixing all three, the site probably has an always-on challenge.
- **On your own site:** use Cloudflare firewall rules to allow trusted IPs or skip bot protection on certain paths. You can't disable Cloudflare on someone else's site.
- **Bypass suddenly broke:** Cloudflare updated its scripts or rotated keys. Update your tool and check the pinned browser versions.
- **Why an IP gets blocked:**
  - bot-like behaviour (speed, User-Agent, headers)
  - poor reputation (datacenter, VPN, Tor)
  - geo-restriction
  - a blocklist from earlier scraping or a shared proxy

### Takeaways

1. **Diagnose by error code.** 1010 means fingerprint, 1015 means rate, 1006 to 1009 mean IP or geo, and Turnstile or the waiting room mean an active challenge.
2. **The tool ladder:**
   - curl_cffi for passive-only sites
   - then Camoufox or SeleniumBase UC (or Byparr or FlareSolverr as a service)
   - then a CAPTCHA service or cookie reuse for always-on Turnstile
   - then an API or a reverse-engineered solver at scale
3. **Reusing `cf_clearance` is the key efficiency trick.** Solve once in a browser, then use plain HTTP for about 30 minutes with the same IP and User-Agent.
4. **Never block images, JS or CSS** in a stealth browser, because Cloudflare needs them for its checks. Run with a visible window on the first launch.
5. **Isolate sessions:** one profile, proxy and fingerprint each. Pin browser versions.
6. **Validate content** against the AI Labyrinth; a 200 doesn't mean real data.
7. **Fingerprint consistency matters at every level:** User-Agent, headers and their order, TLS (with GREASE), HTTP/2, `window.chrome` and canvas must all agree.

### Caveats

- This is vendor content. The benchmarks are ZenRows' own internal tests, without full methodology in this article (a separate guide is linked). The conclusion steers toward the ZenRows API.
- The reverse-engineering walkthrough uses G2's waiting room at the time it was written, and the article notes the site may switch vendors. Its scripts rotate, so the specifics will be out of date even though the techniques still apply.
- The article spans 2023 to 2026, so some claims (e.g. "no anti-debugging") may no longer hold.
- Calling the origin server directly and reverse-engineering a vendor's challenge raise terms-of-service and legal questions. The article's only guidance on this is the FAQ answer about configuring your own site.

---

## Cloudflare Scraper: How to Bypass Cloudflare With ScrapingBee API

- **URL:** https://www.scrapingbee.com/blog/cloudflare-scraper/
- **Author:** Kevin Sahin, co-founder of ScrapingBee. He spent 10 years in the scraping industry and wrote the *Java Web Scraping Handbook*.
- **Published:** 12 May 2026 (16 min read)
- **Type:** Vendor tutorial. Most of the article shows how to use ScrapingBee's own API; other methods are covered briefly at the end.
- **How it was fetched:** with crawl4ai, which captured the full text. The dashboard screenshot and the "without stealth proxy" output screenshot were not captured.

### TL;DR

ScrapingBee's answer is its HTML API used with four settings:
- JavaScript rendering, which is on by default
- `stealth_proxy=True`, its pool of proxies for hard sites
- an optional `country_code` for geotargeting
- a short `js_scenario` wait, such as 2 seconds

The article demonstrates this on a Yelp search page. Its main practical advice applies to any tool:
1. Test one URL first.
2. Check that the HTML you got back is the real page, not a challenge page. It gives a small helper for this.
3. Scale up slowly.

Other options are covered briefly: Wayback Machine archives, stealth headless browsers, Cloudscraper and FlareSolverr, and reverse-engineering. The article finishes with a table of Cloudflare error codes and a short note on legality.

### What a "Cloudflare scraper" is

- **Definition:** Any scraper or setup built to pull data from sites behind Cloudflare's anti-bot protection.
- **What Cloudflare checks:** browser behaviour, whether JavaScript runs, cookies, headers, IP reputation and network fingerprints (TLS).
- **What a robust scraper does:** imitates a real browser with realistic headers, a browser-grade TLS fingerprint, cookie handling and JavaScript execution. The alternative is to hand all of that to a scraping API.

**Why Cloudflare blocks scrapers.** Any of these can earn a challenge page, an outright block or a CAPTCHA:
- sending too many requests too fast
- using suspicious IPs
- skipping JavaScript
- fingerprint mismatches in headers, TLS settings or how JavaScript runs

**Common developer mistakes**
1. Static headers, or browser headers copied once and reused across sessions. These create detectable mismatches.
2. Scraping from your own main IP, or from free proxies. Free proxies are overused, blacklisted, unreliable, or run by untrusted third parties.
3. Ignoring JavaScript challenges and CAPTCHA flows. Python `requests` and `curl` cannot run JavaScript.
4. Scraping too fast from one IP. Rotating proxies spread the load.

### Tutorial: scraping Yelp with ScrapingBee (Python)

**Step 1: Setup**
- Python 3.8 or newer.
- A ScrapingBee account. The free trial gives **1,000 API credits**.
- `pip install scrapingbee` (the Python SDK).
- Copy the API key from the dashboard. VS Code is recommended as the editor.

**Step 2: First request**
- **Setup code:**
  - `client = ScrapingBeeClient(api_key='YOUR_API_KEY')`
  - Target: `https://www.yelp.com/search?find_desc=Restaurants&find_loc=Miami%2C+FL%2C+United+States`
- **The scraping function:**
  1. Define `js_scenario = {"instructions": [{"wait": 2000}]}`, a 2-second wait for the headless browser.
  2. Call `client.get(url, params={...})` inside a `try` block.
  3. Print the status code and return `None` if `response.ok` is false.
  4. Catch `RequestException`.
  5. Print the HTML length and the first 1,000 characters.

| Parameter | What it does |
|---|---|
| `render_js=True` | On by default. Loads the page in a headless browser and runs JavaScript before returning HTML, so browser-side checks can pass. |
| `block_resources=False` | Optional. Loads images and CSS instead of blocking them, for when the page or the challenge depends on them. |
| `stealth_proxy=True` | ScrapingBee's stealth proxy pool for harder sites. **Only works with JS rendering on.** Costs more credits. |
| `country_code="us"` | Picks a proxy country to get past region rules or reach geo-restricted content. |

- **Inconsistency:** The step-by-step code includes `"block_resources": False`, but the final "full code" leaves it out. The TL;DR version includes it.

**Step 3: JavaScript challenges and CAPTCHAs**
- **Why JS rendering and stealth proxies matter:** Cloudflare combines JavaScript challenges, fingerprinting, IP reputation and behaviour signals. JS rendering lets browser checks and dynamic content load. Stealth proxies route requests through browser-like sessions.
- **Treat a CAPTCHA as a sign you're scraping too aggressively.**
  - Log the status code, response length and content.
  - If you still get challenged: slow down, change the proxy location, and vary your request pattern.
- **Challenge-page detector:**

  ```python
  def looks_like_challenge_page(html: str) -> bool:
      challenge_markers = ["cf-chl", "cloudflare", "checking your browser",
                           "captcha", "turnstile", "verify you are human"]
      html_lower = html.lower()
      return any(marker in html_lower for marker in challenge_markers)
  ```

  - Call it before returning the HTML. If it matches, log a warning and return `None`.
  - The article says it's intentionally simple. It won't catch every block page, but it stops you parsing a block page as real data.
  - It can also give false positives on pages that mention "cloudflare" or "captcha" in normal text, for example pages that load Cloudflare's own scripts.

### Advanced tips

- **Don't repeat yourself:** avoid identical requests with the same timing, IP location and browser profile. Patterns repeated from one IP get challenged.
- **Let the API handle browser behaviour.** Don't force random headers or cookies yourself. With `stealth_proxy=True`, **custom headers and cookies aren't supported at all**.
- **Pace yourself:** add short `js_scenario` waits, avoid bursts, and only increase traffic once the returned HTML is confirmed correct.
- **Stealth proxies with geotargeting:**
  - `stealth_proxy` supports `country_code`.
  - It only works with JS rendering on.
  - Each successful call costs more credits.
  - Without it, protected sites more often return 403, 429 or challenges. A screenshot showed this but wasn't captured.
- **Reusable parameter helper:**
  - `build_scrapingbee_params(country_code="us")` returns the `js_scenario` wait, `stealth_proxy=True` and `country_code`.
  - Use it as `client.get(url, params=build_scrapingbee_params("us"))`.

### Other ways to bypass Cloudflare

1. **Scrape an archived copy**
   - Works for static or historical pages where slightly old data is acceptable.
   - **Google Cache is retired.** Use the **Internet Archive's Wayback Machine** instead. The article's example is scraping an archived snapshot of g2.com.
   - Archives may be outdated or incomplete, or missing if the site blocks archiving.
2. **Hardened (stealth) headless browsers.** Selenium, Puppeteer and Playwright are built for testing and leak automation signals such as `navigator.webdriver`.

   | Base tool | Stealth option | Notes |
   |---|---|---|
   | Selenium | `undetected_chromedriver` or NoDriver | Reduces WebDriver fingerprints. NoDriver skips the WebDriver layer entirely. |
   | Puppeteer | Puppeteer Extra with the stealth plugin | You still manage proxies, retries and infrastructure. |
   | Playwright | Playwright stealth wrappers | Reliability depends heavily on the target and setup. |

3. **Solver tools**
   - **Cloudscraper:** a lightweight Python module for older Cloudflare protection and "I'm Under Attack Mode" pages. It struggles with modern fingerprinting and JavaScript-heavy challenges.
   - **FlareSolverr:** a local proxy server. It launches a browser, waits for the challenge to finish, and returns the HTML and cookies. Fine for self-hosted workflows, but it adds infrastructure and is slower than an API.
4. **Reverse-engineering the anti-bot signals**
   - **What you'd study:**
     - passive checks: IP reputation, headers, TLS fingerprint and request patterns
     - active checks: JavaScript execution, browser APIs, Turnstile, canvas fingerprinting and interaction signals
   - **Downside:** Hard to build and harder to maintain, because any widely used workaround gets patched.
   - **Key advice: consistency beats random spoofing.** The headers, User-Agent, behaviour, TLS fingerprint, proxy location and JavaScript environment should all describe one realistic browser profile.
   - **Also:** Keep request rates reasonable and watch for challenge pages instead of treating every 200 as success.
5. **Downsides of doing it yourself**
   - more setup
   - success rates that vary from site to site
   - heavy resource use from running browsers
   - manual proxy rotation
   - debugging every time Cloudflare changes
   - For production, a managed API is easier. This is the vendor's own conclusion.

### Cloudflare error codes

These usually appear in the HTML body, not as the HTTP status.

| Error | Meaning | Common cause | What to do |
|---|---|---|---|
| **1005** | Access denied: ASN banned | The site blocks your whole network or provider (hosting company, proxy network, VPN) | Try a different proxy source and avoid low-quality shared IP ranges |
| **1015** | Rate limited | Too many requests in a short time | Slow down, add delays, lower concurrency, vary the pattern |
| **1009** | Country or region blocked | Your IP's location is banned | Use a proxy located in a region the site allows |
| **1020** | Firewall rule | You matched a rule the site owner set | Slow down, fix suspicious fingerprints, verify the HTML isn't a block page |
| **1010** | Suspicious browser signature | A detectable automation fingerprint (Selenium, Puppeteer, Playwright) | Use browser-like sessions with JS rendering and stealth proxies, not plain HTTP with static headers |

New compared with the ZenRows guide: **1005**, an ASN-level ban that blocks a whole hosting provider or proxy network.

### FAQ

- **Can Python `requests` get through?** Sometimes, if no challenge is triggered. It can't run JavaScript or reproduce a browser session, so it fails against stronger checks.
- **Does ScrapingBee solve CAPTCHAs?** It reduces and handles many challenges through JS rendering, proxy rotation and browser-like sessions. **Not every CAPTCHA or Turnstile can be bypassed automatically.** If you still get one, lower your request rate, change proxy settings and check the HTML. This admission is notably more modest than ZenRows' claims.
- **JavaScript handling:** a headless browser renders the page. `js_scenario` can wait, click, scroll or interact before extraction.
- **Is it legal?** Using Cloudflare doesn't make scraping a site illegal. Legality depends on:
  - your jurisdiction
  - the site's terms of service
  - whether the data is public or behind a login
  - how aggressively you scrape
  - what kind of data you collect

  Avoid private, copyrighted or personal data without a legal basis, and consult a lawyer for commercial use.

### Takeaways

1. **The quickest managed route:** ScrapingBee with JS rendering, `stealth_proxy=True`, `country_code` and a short wait. Stealth mode costs more credits and doesn't allow custom headers or cookies.
2. **Always validate the content.** Check the status code, the response length and look for challenge markers (`cf-chl`, "checking your browser", "turnstile", "verify you are human") before parsing. A 200 isn't proof of success.
3. **Start with one URL and scale gradually.** Vary timing and location, and avoid bursts.
4. **Archives are a legitimate shortcut** for static or historical data. Use the Wayback Machine, since Google Cache is gone.
5. **For DIY, keep the fingerprint consistent rather than random:** every signal should match one real browser profile.
6. **Error 1005** means your entire network or ASN is banned. Change the proxy source, not just the IP.

### Caveats

- This is vendor content and mostly a product tutorial. The coverage of other methods is shallow next to ZenRows' guide.
- No success rates or benchmarks are given. The Yelp example only shows how to make the call; no successful output is shown.
- The two versions of the code are inconsistent: `block_resources=False` appears in one and not the other.
- The challenge detector is crude and can misfire.
- It's honest that ScrapingBee won't beat every CAPTCHA or Turnstile.

---

## I Built a Web Crawler That Scraped Cloudflare Past Their Own Protection (dev.to)

- **URL:** https://dev.to/varraphael/i-built-a-web-crawler-that-scraped-cloudflare-past-their-own-protection-3ld8
- **Author:** Raphael ("phantomDev", GitHub `var-raphael`), 18, from Lagos, Nigeria. PhantomCrawl is his 7th shipped product.
- **Posted:** March 14, probably 2026, since the author's account dates from Feb 20, 2026. Tags: #go #webdev #opensource #programming. 0 reactions and 0 comments when fetched.
- **Type:** A developer's launch post for his own open-source tool, **PhantomCrawl**.
  - Repo: github.com/var-raphael/PhantomCrawl
  - Docs: phantomcrawl.vercel.app
- **How it was fetched:** crawl4ai, full text. The proof screenshot wasn't captured.

### TL;DR

- PhantomCrawl is a free, self-hosted crawler written in Go and shipped as one binary of about 14 MB.
- **The headline claim:** a depth-1 crawl of **cloudflare.com** fetched more than 100 pages with **0 failures**. All of them came through "Layer 1", plain HTTP with no browser.
- **The trick:** the Go library **utls**, using its `HelloChrome_120` profile. This makes every request's TLS handshake identical to Chrome 120's.
- **How it escalates:**
  1. direct HTTP
  2. pull data that is already embedded in the HTML
  3. capture the page's own API calls (XHR/fetch)
  4. a full headless browser
- **Extras:** optional AI cleaning through Groq or OpenAI, and resumable overnight batch crawls.

**Assessment:** The TLS point is real and important. The headline, though, almost certainly overstates things. It shows cloudflare.com didn't challenge the crawler. It doesn't show that Cloudflare's bot protection was beaten. See the critical notes below.

### Hook: the cloudflare.com crawl

- The author pointed the crawler at `cloudflare.com` with depth 1 and walked away.
- The log showed a check mark plus `(layer1)` for `/`, `/en-gb`, `/de-de`, `/products`, `/developer-platform` and more: "Total crawled: 100+, Failed: 0".
- "A website protected by Cloudflare, scraped past Cloudflare... not even a headless browser was involved."
- The scraped data is said to be in the repo.

### Why scrapers keep breaking

- The usual path: Python `requests` gets a challenge page or a 403, so the developer switches to Puppeteer or Playwright, and then sites detect headless Chrome too.
- **The overlooked factor is TLS fingerprinting.**
  - Each HTTP library's TLS handshake has its own cipher suites, extensions and ordering. Go's `net/http` looks nothing like Chrome.
  - Cloudflare checks this **before** it looks at the User-Agent or cookies.
  - So changing the User-Agent does nothing while the handshake says "Python script".
- **The fix:** PhantomCrawl uses **utls HelloChrome_120**, a byte-for-byte Chrome 120 ClientHello. At the handshake level, every request "genuinely" looks like Chrome on Windows.

### Comparison with existing tools (the author's tables)

**Features**

| Tool | Self-hosted | Anti-bot | TLS fingerprint | AI cleaning | Single binary | Free |
|---|---|---|---|---|---|---|
| **PhantomCrawl** | Yes | Yes | Yes (HelloChrome_120) | Yes | Yes | Yes |
| Firecrawl | No (API only) | Yes | No | Yes | No | 500 pages/mo |
| Scrapy | Yes | No | No | No | No | Yes |
| Apify | No (cloud only) | Yes | No | No | No | Limited |
| BeautifulSoup | Yes | No | No | No | No | Yes |
| Puppeteer | Yes | Detectable | No | No | No | Yes |
| ScrapingBee | No (API only) | Yes | No | No | No | 1,000 requests/mo |

**Cost**

| Tool | Free tier | Paid entry | 100K pages/mo |
|---|---|---|---|
| **PhantomCrawl** | Unlimited | $0 | $0 |
| Firecrawl | 500 pages | $16/mo | $83/mo |
| Apify | ~$5 credit | $29/mo | ~$123/mo |
| ScrapingBee | 1,000 requests | $49/mo | $249+/mo |
| Bright Data | 100 records | $500+/mo | $1,000+/mo |
| Browserless | 6 hr/mo | $29/mo | Pay per hour |

- **Why it's $0:** it runs on your own machine. The only optional cost is AI cleaning through Groq, whose free tier is **100,000 tokens a day**, enough for hundreds of pages.
- "Scale to 1 million pages a month. Still $0."
- **The tables are skewed:**
  - They mark the managed APIs as having no TLS fingerprinting, when those services do handle it internally.
  - They leave out the cost of proxies, which a self-hosted crawler needs at scale.

### How it works: a 4-layer escalation engine

Every URL starts at Layer 1 and only moves up when needed. The author says most sites never leave Layer 1, and you never pick a layer yourself.

1. **Layer 1: direct HTTP with a TLS fingerprint**
   - A utls HelloChrome_120 handshake.
   - Human-like headers (`Sec-Fetch-*`, `Sec-Ch-Ua-*`), jittered timing and **User-Agent rotation**.
   - Claimed to cover about 90% of the web: server-rendered and static sites, Next.js, WordPress, "and yes, Cloudflare-protected sites".
2. **Layer 2: "network hijacking", really extracting embedded data**
   - Used when Layer 1 returns HTML without useful content.
   - Scans the raw HTML for:
     - `window.__NEXT_DATA__`
     - `window.__INITIAL_STATE__`
     - `window.__NUXT__`
     - JSON-LD
     - API endpoint patterns
   - Many single-page apps ship their data inside the HTML before any JavaScript runs.
3. **Layer 2.5: XHR/fetch interception** (the author's "differentiator")
   - Captures the raw JSON API responses the browser receives while the page loads, instead of scraping the rendered HTML.
   - You get clean structured data with no navigation or footer noise.
4. **Layer 3: a full headless browser**
   - The last resort. Uses **go-rod** if Chrome is installed locally, otherwise **Browserless** through its API.
   - Fully renders complex single-page apps.

### Feature list

- Automatic fallback across the 4 layers.
- TLS fingerprinting with utls HelloChrome_120.
- AI content cleaning with Groq or OpenAI, processed in chunks.
- Retry on rate limits with automatic backoff and resume.
- **Proxy rotation tunnelled at the TCP level through the TLS transport**, so proxies keep the Chrome fingerprint.
- Depth crawling, with a limit on links per parent page.
- Fragment deduplication (`/#about` is treated as `/`).
- Skips PDFs, images and zips during depth crawls.
- **SQLite state tracking**, so an interrupted crawl resumes where it stopped.
- `.env` key management with `$VAR_NAME` references.
- A config-generator UI, so no terminal is needed for setup.
- Binaries for Linux, macOS (Intel and Apple Silicon), Windows, ARM and Termux.
- JSON output per page: `raw.json` and `cleaned.json`.
- Every extracted link resolved to an absolute URL.
- A single binary under 20 MB with no runtime.

### The "sleep and scrape" workflow

1. Put your URLs in `urls.txt`.
2. Run `phantomcrawl start`.
3. Go to sleep.

- **Example result:** "Total crawled: 847, Failed: 0, AI cleaned: 847, Clean pending: 0", output in `~/phantomcrawl/scraped`.
- **How it copes overnight:**
  - Requests go in batches with **randomized delays**, so the timing is unpredictable.
  - Failures retry with exponential backoff.
  - If the AI token quota runs out, cleaning resumes after the quota resets overnight.
  - Nothing is crawled twice.

### Getting started

- **Download** a binary from GitHub Releases:
  - `phantomcrawl-linux-amd64`
  - `-linux-arm64` (also for Termux)
  - `-darwin-arm64`
  - `-darwin-amd64`
  - `-windows-amd64.exe`
- **Install** (Linux or Mac): `chmod +x`, then `sudo mv ... /usr/local/bin/phantomcrawl`.
- **First crawl:** `phantomcrawl init`, then `echo "https://example.com" > urls.txt`, then `phantomcrawl start`.
- **AI cleaning:**
  1. Get a free Groq key at console.groq.com.
  2. Put it in `.env`.
  3. Set `"ai": { "enabled": true }` in `crawl.json`.

### Why it's under 20 MB

- Go compiles everything into one static binary of about 14 MB: the crawler, the AI pipeline, an API server, a SQLite driver and the config system.
- The author compares it with a fresh Next.js `node_modules` folder, which is about 50 MB.
- One command per platform cross-compiles it from an Android phone running Termux.

### Author's note

- Started coding at 12 on a phone with 1 GB of RAM, with no laptop, bootcamp or teacher.
- Built PhantomCrawl because nothing else worked without costing money or breaking on worthwhile sites.
- Asks readers to star the repo.

### Critical notes (my analysis, not from the article)

1. **The headline proves less than it suggests.**
   - Cloudflare's own marketing site is built to be crawled (for SEO), so it almost certainly doesn't run strict bot challenges against normal page loads.
   - All 100+ pages succeeding at Layer 1 means **no challenge was served**, not that a challenge was defeated.
   - A real test would be a site with "I'm Under Attack" mode or always-on Turnstile.
2. **TLS alone covers one layer.** The other articles in this set show that Cloudflare also checks the HTTP/2 fingerprint, header order and consistency, JavaScript challenges, Turnstile, canvas fingerprints and per-site ML models. utls only fixes the TLS ClientHello.
   - The article doesn't say whether the HTTP/2 SETTINGS frames match Chrome. Go's HTTP/2 stack has its own recognisable fingerprint.
   - Layer 1 can't solve a JS challenge at all, so challenged sites fall through to Layer 3, a plain go-rod Chrome or Browserless. The article claims no stealth patching for those.
3. **There's a consistency risk.** The ZenRows and ScrapingBee articles both stress that the User-Agent must match the TLS fingerprint. PhantomCrawl pairs a **fixed Chrome 120 handshake** (a late-2023 version) with **rotated User-Agents**.
   - If a rotated User-Agent claims a newer Chrome, or a different browser, it contradicts the handshake. That's exactly the "impossible combination" Cloudflare flags.
   - An outdated Chrome version is a weak signal in itself.
4. **Unverified numbers:**
   - "Covers about 90% of the web".
   - The competitors' prices.
   - "Zero failures" on 847 pages.
5. **Layer 2/2.5 is the most useful idea for avoiding challenges.**
   - Pulling `__NEXT_DATA__`, `__NUXT__`, JSON-LD or the page's own API JSON gives cleaner data, often with fewer requests and less browser work.
   - It complements the other articles' advice.

### Takeaways

1. **TLS fingerprinting is the first thing to fix in any HTTP-based scraper.** Go (utls), Python (curl_cffi) and Node all have impersonation libraries. Changing the User-Agent alone is pointless.
2. **Escalate in layers:** cheap HTTP first, then embedded data or API capture, and a browser only as the last resort. This matches your own Scraper project's tier-ladder design.
3. **Look for embedded JSON** (`__NEXT_DATA__`, `__NUXT__`, `__INITIAL_STATE__`, JSON-LD) and **intercept XHR/fetch** instead of parsing rendered HTML.
4. **For long unattended crawls:** randomized batch delays, exponential backoff, SQLite checkpoints to resume, and deduplication.
5. **Be sceptical of "beat Cloudflare" demos on cloudflare.com.** Test against a site that actually challenges you, and keep the User-Agent consistent with the TLS profile.

---

## /scrape: Scrape HTML elements (Cloudflare Browser Run docs)

- **URL:** https://developers.cloudflare.com/browser-run/quick-actions/scrape-endpoint/
- **Publisher:** Cloudflare's official developer documentation. Last updated Sep 26, 2026.
- **Product:** **Browser Run**, which earlier docs and the SDK call "Browser Rendering" (`client.browserRendering`). It is Cloudflare's own hosted headless-browser service.
- **Type:** Reference documentation for a single endpoint.
- **How it was fetched:** crawl4ai, full text.

### TL;DR

`/scrape` is one of Browser Run's **Quick Actions**:
- You POST a URL, or raw HTML, plus a list of CSS selectors.
- Cloudflare loads the page in its own headless browser.
- For every matching element it returns the text, inner HTML, attributes, and position and size.

**The key point for this research set:** Cloudflare states plainly that Browser Run **does not bypass bot protection**. Its requests are **always identified as a bot**, through headers you cannot change, even if you set a custom `userAgent`. It's a legitimate rendering and scraping tool for pages that let bots in. It is not a way around Cloudflare or any other anti-bot system.

### Where it sits: the Quick Actions family

Browser Run's one-call REST endpoints are:

| Endpoint | What it does |
|---|---|
| `/content` | Fetch the HTML |
| `/screenshot` | Capture a screenshot |
| `/pdf` | Render a PDF |
| `/markdown` | Extract the page as Markdown |
| `/snapshot` | Capture several page formats at once |
| `/accessibilityTree` | Capture the accessibility tree |
| **`/scrape`** | **Scrape HTML elements** (this page) |
| `/json` | Extract structured data using AI |
| `/links` | Get the links on a page |
| `/crawl` | Crawl web content (beta) |

### How to call it

There are two ways:
1. **REST API.** Create a custom API token with the **`Browser Run - Edit`** permission.
2. **Workers binding.** Call it from inside a Cloudflare Worker through the binding. No API token is needed.

**Endpoint:**

```
POST https://api.cloudflare.com/client/v4/accounts/<accountId>/browser-run/scrape
```

**Required fields:**
- `elements`, an array of objects. Each object must include a `selector` (a CSS selector string).
- **Exactly one** of:
  - `url` (string), which Cloudflare loads and renders, or
  - `html` (string), raw HTML you supply, which is parsed without fetching anything.

**Common uses:**
- Extracting headings, links, prices or other repeated content with CSS selectors.
- Collecting metadata such as titles, descriptions and canonical links.

### Basic example: headings and links from example.com

**curl:**

```bash
curl -X POST 'https://api.cloudflare.com/client/v4/accounts/<accountId>/browser-run/scrape' \
  -H 'Authorization: Bearer <apiToken>' \
  -H 'Content-Type: application/json' \
  -d '{"url": "https://example.com/", "elements": [{"selector": "h1"}, {"selector": "a"}]}'
```

**The response, abridged.** There is one block per selector:
- `h1` returns `text: "Example Domain"`, the same `html`, `attributes: []`, and the box `height: 39`, `width: 600`, `top: 133.4375`, `left: 100`.
- `a` returns `text: "More information..."`, `attributes: [{name: "href", value: "https://www.iana.org/domains/example"}]`, and its box.
- Everything is wrapped in `{ "success": true, "result": [ { "selector": ..., "results": [...] }, ... ] }`.

**TypeScript SDK** (`cloudflare` npm package):

```ts
const client = new Cloudflare({ apiToken: process.env.CLOUDFLARE_API_TOKEN });
await client.browserRendering.scrape.create({
  account_id: process.env.CLOUDFLARE_ACCOUNT_ID,
  url: "https://example.com/",
  elements: [{ selector: "h1" }, { selector: "a" }],
});
```

**Workers binding:**

```ts
interface Env { BROWSER: BrowserRun; }
// inside fetch():
return await env.BROWSER.quickAction("scrape", {
  url: "https://example.com/",
  elements: [{ selector: "h1" }, { selector: "a" }],
});
```

### Response fields

- `result` / `results`, an array with **one entry per selector**:
  - `selector`, the CSS selector you sent.
  - `results`, an array of the matching elements. Each element has:
    - `text`, the inner text.
    - `html`, the inner HTML.
    - `attributes`, a list of `{name, value}` pairs such as `href`.
    - `height`, `width`, `top`, `left`, the element's position and size in pixels as rendered.

### Other parameters

The full list is in the Browser Run API reference. The ones this page mentions:
- `authenticate`, for HTTP basic-auth credentials.
- `cookies`, to set cookies before loading the page.
- `gotoOptions`, to control page-load behaviour.
- `waitForSelector`, to wait for a specific element.
- `userAgent`, to override the User-Agent for the page.

### Pages that rely heavily on JavaScript

- **The problem:** With the default load behaviour, single-page apps and other JS-heavy sites can return **empty or incomplete results**. The browser decides the page has loaded before JavaScript finishes rendering the content.
- **Simplest fix:** set `gotoOptions.waitUntil` to `networkidle0` or `networkidle2`:

  ```json
  { "url": "https://example.com", "gotoOptions": { "waitUntil": "networkidle0" } }
  ```

  - `networkidle0` waits until there are no network connections at all.
  - `networkidle2` waits until there are 2 or fewer. These are standard Puppeteer meanings.
- **Faster option for advanced users:** `waitForSelector` waits for one element you know marks the content as ready, instead of waiting for all network activity to stop. You need to know that selector. See the Quick Actions timeouts docs.

### Custom user agent: an important note

- Pass `userAgent` as a top-level field in the body. This is useful when a site serves different content to different User-Agents.
- **Cloudflare's note:**
  - "The `userAgent` parameter does not bypass bot protection. Requests from Browser Run will always be identified as a bot."
  - Browser Run sends **headers you can't configure** that identify it.
  - Site owners who want to identify or block Browser Run are told to check those headers, not the User-Agent string.

### Troubleshooting

The page points to the Browser Run FAQ and troubleshooting guide.

### How this fits with the rest of the research set

- **Opposite philosophy to the "bypass" articles.** Cloudflare's own scraping product announces itself as a bot on purpose. That fits Cloudflare's model of verified, well-behaved bots that sites can choose to allow.
- **Useful for:**
  - Your own sites, or sites that permit bots.
  - Pages that need JavaScript rendering, without running your own browser.
  - Quick structured extraction by CSS selector, with no parsing code.
  - Element geometry (position and size) for visual or layout analysis.
- **Not useful for** getting past Cloudflare Bot Management, Turnstile or other anti-bot systems on third-party sites. Those sites can block Browser Run by its fixed headers.
- **Compared with tools in the other articles:**
  - It plays the same role as ScrapingBee or Firecrawl: a hosted browser called over an API.
  - Unlike them, it has no stealth proxies and no CAPTCHA handling.
  - Unlike Browserless's `/unblock` and `/smart-scrape` (summary #3), it makes no attempt to unblock anything.
- The `html` input mode lets you reuse its selector engine on HTML you fetched some other way.

### Takeaways

1. **Endpoint:** `POST /accounts/<id>/browser-run/scrape` with `elements: [{selector}]` and exactly one of `url` or `html`. Auth is an API token with `Browser Run - Edit`, or a Workers binding.
2. **Output per element:** text, inner HTML, attributes and bounding box, grouped by selector.
3. **For JS-heavy pages,** use `gotoOptions.waitUntil: "networkidle0"` or `"networkidle2"`, or the faster `waitForSelector`.
4. **Extra options:** `cookies`, `authenticate` and a custom `userAgent`.
5. **It never bypasses bot protection.** Requests are always identifiable as Browser Run through headers you can't change. Use it only on targets that allow bots.

---

## How to Scrape Cloudflare-Protected Sites Reliably with CRW (fastCRW)

- **URL:** https://fastcrw.com/blog/bypass-cloudflare-scraping
- **Author:** Recep (fastCRW). Published April 17, 2026, last updated July 22, 2026. A 20-minute read.
- **Type:** Vendor tutorial. It includes a **disclosure**: fastCRW publishes the post and its product is discussed, its own benchmarks are labelled as its own, and competitor figures come from the competitors' public pages.
- **Product:** **CRW**, an open-source scraping server written in Rust (`cargo install crw-server`, Docker image `ghcr.io/fastcrw/crw`).
  - Its API is compatible with Firecrawl's.
  - It also runs as a managed cloud service, **fastCRW**, with 500 free credits and no card required.
- **How it was fetched:** crawl4ai, full text.

### TL;DR

CRW tries five things in order:
1. A plain HTTP request with browser-like headers.
2. Detecting Cloudflare challenge markers in the response.
3. Rendering in a headless browser (**LightPanda**, a lightweight browser engine) with **stealth JavaScript** injected through CDP (Chrome DevTools Protocol, which lets a program control a browser).
4. A **3 × 3-second retry loop** while Cloudflare's non-interactive JS challenge resolves itself.
5. Falling back to full **Chrome**.

All of this is automatic and on by default. The vendor's own 200-site benchmark:
- Cloudflare Free and Pro sites: **82–97%**
- Business and Enterprise: **55–78%**
- Business and Enterprise with residential proxies: **85–95%**

**Turnstile CAPTCHA is explicitly out of scope** ("cannot be solved programmatically"). The post frames itself as for pages "you have the right to access". CRW **respects robots.txt by default** and refuses scrapes that robots.txt disallows unless you override it.

### Scope statement

- The post covers reliably rendering challenge-protected pages **you have the right to access**. "Nothing here is about evading a site's stated access rules."
- It cites a **"September 2026 policy shift"** at Cloudflare that makes honest identification and legitimate access more important. The post links to it but doesn't describe it.

### Cloudflare's five detection layers (as this article describes them)

1. **IP reputation:** datacenter IPs, VPN ranges and previously flagged IPs are challenged immediately.
2. **TLS fingerprinting:** the ClientHello message identifies non-browser clients such as curl and Python `requests`.
3. **JavaScript challenge:** JavaScript must run to generate a token. Bots without a JS engine fail here.
4. **Browser fingerprinting:** checks of `navigator.webdriver`, the Chrome runtime object, plugin arrays and so on, which headless browsers get wrong.
5. **Turnstile (CAPTCHA):** an interactive or non-interactive challenge needing human-like interaction. The article calls it the hardest layer and says it "cannot be solved programmatically".

Most scrapers fail at layer 3 (no JS engine) or layer 4 (default Playwright, Puppeteer or Selenium leak automation signals). CRW v0.0.11 targets layers 1–4.

### The pipeline in detail

**Stage 1: HTTP attempt**
- **Headers sent:**
  - a User-Agent **rotated from a pool of real Chrome and Firefox UAs**
  - `Accept`, `Accept-Language`, `Accept-Encoding` and `Sec-Fetch-*`
  - `Referer` and `Origin` where appropriate
- **Claimed coverage:** about **60–70% of websites**, "including most Cloudflare-protected sites that only use basic IP reputation checks".
- **When it counts as success:** a 200 status, a reasonable content length and no challenge markers. CRW then extracts the content with no browser involved.

**Stage 2: challenge detection.** Any of these signatures triggers escalation to a browser:
- a 403 whose body is a Cloudflare challenge page
- a 503 with the `cf-mitigated: challenge` header
- body markers `cf-browser-verification`, `cf_chl_opt` or `turnstile`
- a meta refresh pointing to `/cdn-cgi/challenge-platform/`
- an empty or near-empty body containing Cloudflare script tags

**Stage 3: stealth browser rendering**
- **How the patches go in:** through CDP's `Page.addScriptToEvaluateOnNewDocument`, so the patches run **before any page script** and Cloudflare's detection code sees the patched environment.
- **What is patched,** with code shown for each:

| Detection vector | Patch |
|---|---|
| `navigator.webdriver` | `Object.defineProperty(navigator,'webdriver',{get:()=>undefined})` |
| `window.chrome` | A mock with `runtime.onMessage/sendMessage/connect`, `loadTimes()` and `csi()` |
| `navigator.plugins` | Three fake plugins: Chrome PDF Plugin, Chrome PDF Viewer, Native Client |
| `navigator.languages` | `['en-US','en']` |
| Permissions API | `permissions.query` patched so `notifications` returns `Notification.permission` |

**Stage 4: Cloudflare challenge retry**
- Cloudflare's non-interactive JS challenge takes a few seconds: it computes a token, then redirects.
- **The loop:**
  1. Navigate with the stealth patches active.
  2. If the page is still a challenge, wait 3 seconds and check again, up to 3 times (9 seconds at most).
  3. Extract from the final page, or return the best content available.
- The article claims this "handles the vast majority" of JS challenges.

**Stage 5: Chrome failover**
- **The chain:** HTTP, then LightPanda, then Chrome.
- **Why it's needed:** LightPanda implements only a subset of browser APIs, so it fails on some single-page apps that use WebGL or WebAssembly, and on challenge variants that use advanced APIs. Chrome takes over automatically.
- **Difference on Cloudflare (from the FAQ):** Chrome has about a 10% higher success rate on Cloudflare and passes canvas and WebGL checks that LightPanda can't.

**Decision tree:**
1. HTTP request.
2. If it returns 200 with content, convert to Markdown and return.
3. If it returns 403 or 503 with a Cloudflare challenge, switch to CDP rendering:
   1. Inject the stealth JS and navigate.
   2. If a challenge appears, wait 3 seconds and retry, up to 3 times.
   3. If LightPanda fails, switch to Chrome.
   4. Extract and return.
4. Any other error is returned as an error.

You never have to decide whether a site needs JavaScript.

### Setup

**Self-hosted with LightPanda:**

```bash
cargo install crw-server
crw-server setup                                   # downloads LightPanda
lightpanda serve --host 127.0.0.1 --port 9222 &
crw-server
```

Stealth mode is always on when the browser renderer is used. There are no flags for it.

**Adding Chrome as a fallback:**
- **Docker:** `docker compose up`. The bundled compose file includes LightPanda and Chrome (`chromedp/headless-shell`) as sidecars.
- **Manual:**
  1. `apt install google-chrome-stable`
  2. `google-chrome --headless --remote-debugging-port=9223 --no-sandbox &`
  3. In `config.local.toml`, set `mode = "auto"` and `chrome_ws_url = "ws://127.0.0.1:9223"`.
- **Security warning in the article:** `--no-sandbox` turns off Chrome's security sandbox. Use it only in containers or isolated environments. On a host machine, leave it out and run as a non-root user.

### Proxies (for the IP-reputation layer)

Stealth JavaScript can't fix a blocked IP. CRW supports two ways to set a proxy:
- **Globally,** in the config: `url = "http://user:pass@proxy.example.com:8080"`.
- **Per request:** `POST http://localhost:3000/v1/scrape` with `{"url": "...", "proxy": "http://user:pass@residential-proxy.com:8080"}`.

| Proxy type | Cost | Cloudflare success rate | Best for |
|---|---|---|---|
| Datacenter | $1–3/GB | Low (30–50%) | Non-Cloudflare sites, high volume |
| ISP / static residential | $3–8/GB | Medium (60–80%) | Moderate Cloudflare protection |
| Rotating residential | $5–15/GB | High (85–95%) | Strong Cloudflare protection |
| Mobile | $15–30/GB | Very high (95%+) | The hardest Cloudflare sites |

- Rotating residential proxies combined with stealth mode give **90%+** on most Cloudflare sites.
- The fastCRW cloud includes a residential proxy network.
- **Tip:** set proxies per request so they're used only on hard targets, which saves bandwidth.

### What CRW claims to handle well

- Cloudflare's non-interactive JS challenges, through stealth patches plus the retry loop.
- Basic bot detection: webdriver, plugin and language checks.
- User-Agent and header fingerprinting, through rotation.
- Automatic escalation from HTTP to JavaScript rendering.
- Challenge pages that resolve themselves.
- Canvas and WebGL fingerprinting, "via the Chrome failover tier".

### Use with AI agents (MCP)

- **Connect to Claude Code:** `claude mcp add fastcrw -e CRW_API_URL=http://localhost:3000 -- npx -y crw-mcp`.
- **Example flow:**
  1. The user asks Claude Code to scrape a Cloudflare-protected docs page.
  2. Claude Code calls `crw_scrape`.
  3. CRW gets a 403 challenge and escalates to LightPanda with stealth.
  4. The challenge resolves after about 3 seconds.
  5. CRW returns clean Markdown, and Claude Code explains the OAuth flow from it.
- The anti-bot handling is invisible to both the user and the agent.

### Benchmark: CRW v0.0.11 stealth mode, 200 Cloudflare sites (vendor's own test)

| Cloudflare plan | Sites | HTTP only | Stealth + LightPanda | Stealth + Chrome |
|---|---|---|---|---|
| Free | 80 | 72% | 95% | 97% |
| Pro | 60 | 35% | 82% | 89% |
| Business | 40 | 15% | 65% | 78% |
| Enterprise | 20 | 5% | 40% | 55% |

- Stealth plus Chrome more than doubles success compared with HTTP only.
- Free and Pro sites, "the vast majority", succeed 82–97% of the time.
- Enterprise sites often need residential proxies. Adding them pushes Business and Enterprise to **85–95%**.

### Ethics and legality (the article's own position)

- **Intended for:**
  - reading documentation
  - monitoring public prices
  - aggregating public content
  - powering AI agents
- **Not intended for:**
  - collecting personal data without consent
  - getting around paywalls or access controls
  - DDoS or high-volume attacks
  - sites whose terms forbid scraping
- **CRW respects robots.txt by default** and refuses disallowed scrapes unless you explicitly override it.
- **Legality:**
  - It's a grey area that varies by jurisdiction.
  - Public information is generally fine to access.
  - Getting around access controls on non-public content may violate the **CFAA** (the US Computer Fraud and Abuse Act) or similar laws.
  - Check the terms of service, and consult a lawyer when unsure.

### Critical notes (my analysis, not from the article)

1. **The stealth patches are the classic `puppeteer-extra-plugin-stealth` set:** webdriver, `window.chrome`, plugins, languages and permissions. ZenRows (summary #5) and Browserless (summary #3) both report that Cloudflare now specifically detects these JavaScript-level patches. Properties overridden with `defineProperty` can be spotted through `Function.prototype.toString` and descriptor checks, which ZenRows describes.
2. **There's a TLS and User-Agent consistency gap in Stage 1.** The article lists TLS fingerprinting as layer 2 but never says CRW's HTTP client (Rust) imitates a browser's TLS handshake. It also **rotates Chrome *and* Firefox User-Agents**. A non-browser TLS fingerprint paired with a browser User-Agent is the "impossible combination" ZenRows says Cloudflare flags. This may explain why HTTP-only success is just 5–35% on paid Cloudflare plans.
3. **The canvas and WebGL claim is weak.** Chrome "passes" these checks simply by being a real engine. ZenRows notes that headless Linux without GPU acceleration is itself a bot signal, and `chromedp/headless-shell` is exactly that.
4. **The benchmark lacks transparency.** The disclosure promises a described harness, but the post gives no site list, dates, request counts or definition of success. The figures are vendor-reported.
5. **There's an internal inconsistency.** The protection layers are described as "each progressively harder to bypass", and Turnstile is ruled out, yet the 3 × 3-second loop only waits for challenges that **resolve themselves**. Interactive Turnstile sites will simply return "best content available", which may be the challenge page.
6. **The positioning is notably more responsible than the others':** robots.txt is on by default, the scope is limited to content you have the right to access, and there's a CFAA mention. That sits between Cloudflare's "always identify as a bot" stance (summary #8) and ZenRows' "bypass everything".

### Takeaways

1. **The architecture is worth copying:** cheap HTTP first, then detecting challenges by explicit signatures (`cf-mitigated: challenge`, `cf_chl_opt`, `/cdn-cgi/challenge-platform/`, 403/503 with Cloudflare script tags), and only then a browser.
2. **Inject stealth patches before any page script runs,** using `Page.addScriptToEvaluateOnNewDocument`.
3. **Non-interactive JS challenges often clear just by waiting** in a real browser. A loop of a few short waits (3 × 3 seconds) is a simple, effective pattern.
4. **Engine choice matters:** a light engine (LightPanda) is fast but incomplete, and full Chrome adds about 10% on Cloudflare. Run light first and fall back to Chrome.
5. **Proxies decide Business and Enterprise sites.** Expect 30–50% with datacenter IPs, 85–95% with rotating residential and 95%+ with mobile. Use proxies per request only where needed.
6. **CRW works as an MCP server for Claude Code**, which is relevant to your tooling. It's Firecrawl-API compatible, so it can stand in for Firecrawl in n8n and similar setups (as in summary #2).
7. **Turnstile still needs other measures:** solver services or cookie reuse (summary #5).

---

## Bypass Cloudflare Bot Protection: No Headless Browser (webclaw)

- **URL:** https://webclaw.io/blog/bypass-cloudflare-bot-protection-web-scraping
- **Author:** Massi (webclaw). Published April 2, 2026, updated September 8, 2026.
- **Type:** Vendor blog post. webclaw sells a scraping API, CLI and MCP server with a 7-day trial. The header shows "2,443", which is probably a GitHub star count.
- **How it was fetched:** with crawl4ai, which captured the full text.

### TL;DR

**Main argument.** Cloudflare checks a *stack* of signals, and each common approach fixes only one of them:
- **Proxies** don't change your fingerprint.
- **TLS impersonation** doesn't solve the JavaScript challenge.
- **CAPTCHA solvers** don't keep the session going afterwards.
- **Headless browsers** work, but they don't scale.

**The answer it offers** is a coherent, browser-grade session:
1. Match a real browser at the TLS **and HTTP/2** layer.
2. Keep headers, Client Hints, cookies, locale and proxy location consistent with each other.
3. Detect challenge pages in the response body instead of trusting a 200 status.
4. Escalate in this order: fingerprinted fetch first, then a **token solver**, then a real browser last.

**The pitch.** webclaw's built-in "antibot engine" is said to do all of this automatically, with no headless browser, no proxies and no CAPTCHA key. The article deliberately **doesn't explain how it works** and backs it only with "most sites in our testing".

### Opening: the silent-failure problem

- The worst case isn't a 403. It's a **200 that is actually a challenge page**: the scraper reports success and the data is garbage.
- Cloudflare is in front of more than 20% of sites, including blogs, documentation, online shops and SaaS pricing pages, which are exactly what AI agents and data pipelines read.
- Most tools either fail silently or push you to an expensive proxy tier. The article mentions "$500/month proxy bills".

### Symptom-to-guide table (links to webclaw's other posts)

| What you see | Guide it points to |
|---|---|
| An invisible widget, a token failure or `cf-turnstile` | Cloudflare Turnstile scraping |
| `403`, `503`, `1020` or `1015` | Cloudflare error codes for scrapers |
| `curl` fails but Chrome works | TLS fingerprint vs Cloudflare |
| Puppeteer worked last year and now loops | Puppeteer stealth vs Cloudflare |
| You need a step-by-step debug flow | Cloudflare scraping diagnostic checklist |

### What Cloudflare checks (all evaluated together)

1. **TLS fingerprint**
   - Cloudflare reads the cipher suites, their order and the extensions in the handshake.
   - Python `requests`, Go `net/http` and Node `axios` all look nothing like a browser.
   - This is checked **before the User-Agent is even read**.
2. **HTTP/2 fingerprint**
   - Cloudflare looks at connection settings such as `SETTINGS_HEADER_TABLE_SIZE`, `SETTINGS_MAX_CONCURRENT_STREAMS` and `WINDOW_UPDATE`.
   - Chrome, Firefox and Safari each use different values. Library defaults match no browser.
3. **Header order and values**
   - Chrome sends `sec-ch-ua`, then `sec-ch-ua-mobile`, then `sec-ch-ua-platform`, always in that order.
   - Many libraries send headers in hash-map order, which looks random and is immediately suspicious.
4. **JavaScript challenges**
   - At higher security levels, a script collects the canvas fingerprint, the WebGL renderer, fonts, screen size and timezone.
   - The article calls this "the Turnstile layer". No JavaScript engine means no pass.
5. **Behavioural analysis**
   - Request timing, mouse movement, scrolling and cookie handling.
   - Used under "I'm Under Attack" mode or custom WAF rules.

**Key point.** The layers work together:
- A perfect TLS fingerprint can still fail the JavaScript challenge.
- A *solved* challenge can still be re-challenged if your follow-up requests carry a non-browser fingerprint.

### Why each common approach fails on its own

| Approach | Examples named | Verdict |
|---|---|---|
| **Proxy rotation** | Bright Data, Oxylabs, Smartproxy | Cloudflare blocks mainly by **fingerprint, not IP**. A thousand IPs carrying the same `requests` fingerprint looks like a thousand copies of one bot, so you pay more to look *more* suspicious. Useful only as one part of a larger setup. |
| **Headless browsers** | Puppeteer, Playwright, Selenium | They work: correct TLS and HTTP/2, plus a real JavaScript engine. But each page takes **3–8 s**, each instance needs **200 MB+**, and scale means a browser farm. Cloudflare detects headless-specific signs; `puppeteer-extra-plugin-stealth` is "an arms race". |
| **Undetected Chrome wrappers** | undetected-chromedriver | Better than plain Puppeteer, but still carries Chrome's overhead and **breaks with Chrome updates** ("stopped working after Chrome 130" issues). |
| **CAPTCHA solvers** | Capsolver, 2Captcha, Anti-Captcha | A solved token alone isn't enough. If the next request comes from a non-browser TLS client, Cloudflare **re-challenges immediately** and the token is wasted. |
| **TLS impersonation** | curl-impersonate, primp (Python), tls-client (Go) | Matches cipher suites, HTTP/2 settings and header order, and gets past the first layer. **On its own it no longer bypasses Cloudflare in 2026**, because JavaScript challenges, Turnstile and behaviour checks remain. It's a necessary foundation, not a full solution. |
| **Full-stack scraping APIs** | ScrapingBee, Scrapfly, ZenRows | Handle everything, but cost **about $1–5 per 1,000 pages**. You don't control the browser profile and you depend on their infrastructure. |

### webclaw's offering

- A built-in "antibot engine" said to handle challenges, Turnstile and behavioural checks from start to finish. There are no strategies to choose, no bypass modes and no tool-chaining.
- "I'm not going to go deep into how the antibot engine works internally." The only evidence given is that it "clears most Cloudflare-protected sites in our testing".

**CLI**
- `webclaw https://cloudflare-protected-site.com`
- `--format llm` returns text with markup and repetition reduced. The article itself advises checking that output against the source before indexing it.

**API**

```bash
curl -X POST https://api.webclaw.io/v1/scrape \
  -H "Authorization: Bearer YOUR_API_KEY" -H "Content-Type: application/json" \
  -d '{"url": "https://cloudflare-protected-site.com", "formats": ["markdown"], "only_main_content": true}'
```

- When the bypass kicks in, the response includes `"antibot": {"bypass": true, "elapsed_ms": 3200}`, so you can see that it happened and how long it took (about 3.2 s in the example).

**MCP (for Claude and other MCP-compatible AI tools)**

```json
{ "mcpServers": { "webclaw": { "command": "npx", "args": ["-y", "@webclaw/mcp"] } } }
```

- The AI calls `scrape` with a URL, and the bypass runs without any extra steps.

### Cloudflare protection levels

| Tier | What happens | webclaw's claim |
|---|---|---|
| **Basic** | Default bot detection: fingerprint checks and possibly light challenges | Handled reliably |
| **Managed challenge** | An interstitial page. Low-risk visitors auto-solve behind a "checking your browser" spinner; high-risk visitors get a Turnstile widget. Needs a real browser environment or a solver with proper session handling. | Handled |
| **I'm Under Attack** | Every visitor gets a **5-second JavaScript challenge**, with heavy weight on behaviour. The hardest to beat consistently. | Handled |
| **Custom WAF rules** | Site-specific rate limits, geo-restrictions, required headers and device-fingerprint checks. There's no one-size-fits-all fix. | May need extra configuration, such as proxies |

### Recommendations by situation

- **A few pages, minimal effort:** webclaw's CLI or API.
- **An AI agent that needs web access:** `webclaw-mcp`.
- **DIY on one specific site:** Puppeteer with stealth, or undetected-chromedriver, to solve the challenge. Then **keep the session cookies** for later requests. Expect ongoing maintenance.
- **You have budget and want no infrastructure:** ScrapingBee or Scrapfly. Check the per-page cost first, because it grows linearly with volume.

### FAQ highlights

- **How Cloudflare detects scrapers:** mainly the TLS fingerprint, HTTP/2 settings, header order and JavaScript challenges, plus behaviour on high-security sites. **Most scrapers fail at the TLS layer** before they ever reach the JavaScript challenge.
- **Can you scrape Cloudflare sites?** Yes, with stealth headless browsers, antibot engines or scraping APIs, depending on the protection level. TLS impersonation alone isn't enough in 2026.
- **Legality:**
  - The article cites **hiQ v. LinkedIn** as establishing that scraping publicly accessible data is generally legal under US law.
  - Breaking a site's terms, collecting personal data covered by **GDPR**, or getting around access controls on non-public content all carry legal risk.
  - It states plainly that this is not legal advice.
- **TLS fingerprinting:** the ClientHello's cipher suites and extensions are hashed with **JA3 or JA4** and compared against known browser profiles.
- **Proxies alone don't work:** they change your IP, not your fingerprint or behaviour, and a thousand IPs with the same bot fingerprint is *more* suspicious.
- **Fastest route:** the vendor's answer is an API with an antibot engine. DIY headless browsers take 3–8 s per page and need constant maintenance.

### Critical notes (my analysis, not from the article)

1. **The core claim is a black box.** "Handles challenges, Turnstile and I'm Under Attack without a headless browser" comes with no mechanism, benchmark, site list or success rate. It is the least verifiable vendor claim in this research set. Compare ZenRows (summary #5, with benchmarks) and fastCRW (summary #9, with a 200-site table and code).
2. **The title and the article disagree.** The headline says "No Headless Browser", but the quick answer's own escalation path ends with "real browser last". The managed-challenge tier is described as needing "a real browser environment or a specialized solver", which suggests webclaw uses solvers or browsers internally.
3. **One conflation.** It calls the JavaScript-challenge data collection (canvas, WebGL, fonts) "the Turnstile layer". ZenRows and Browserless treat the JS challenge and the Turnstile widget as related but separate mechanisms.
4. **Its emphasis differs from fastCRW's.** webclaw stresses consistency across TLS, HTTP/2, header order and Client Hints, with session continuity after a solve. That lines up with ZenRows' "impossible combinations" point and is the most useful conceptual takeaway. It also avoids fastCRW's weakness of browser User-Agents sent over a non-browser TLS handshake.
5. **Pricing claims aren't sourced.** The "$1–5 per 1,000 pages" range for APIs and the "$500/month proxy bills" are unsupported. webclaw's own pricing isn't shown in the article.

### Takeaways

1. **Coherence over any single trick.** TLS, HTTP/2 SETTINGS, header order (`sec-ch-ua` → `-mobile` → `-platform`), Client Hints, cookies, locale and proxy location must all describe the same browser.
2. **Keep the session after a solve.** A Turnstile token or `cf_clearance` cookie is useless if the next request uses a different fingerprint. This matches ZenRows' cookie-binding warning.
3. **Never trust a 200.** Detect challenge bodies in the response.
4. **The escalation order:** fingerprinted HTTP, then a token solver, then a real browser.
5. **Proxies are one supporting part, not a solution.** Rotating IPs with a bot fingerprint can make things worse.
6. **Know the tier.** Basic, Managed Challenge, I'm Under Attack and Custom WAF need increasingly heavy tools.
7. **Tool references for DIY:** `curl-impersonate`, `primp` (Python), `tls-client` (Go), `curl_cffi` (from summary #5), `undetected-chromedriver`, and solver services such as Capsolver, 2Captcha and Anti-Captcha.
8. webclaw also has an **MCP server** (`@webclaw/mcp`), another drop-in option for Claude, alongside fastCRW's `crw-mcp`.

---

## Analysis: the local Scraper compared with the methods above

- **Subject:** `this repository` (escalation-scraper v0.1.0, about 570 lines of Python, all 88 tests passing)
- **Analysed:** 2026-11-16

### How it works today

```
URL
 │
 ├─ crawl mode only: robots.txt check → dedup → per-domain rate limit (1s, honors Crawl-delay)
 │
 ▼
Orchestrator  (tier order from TierMemory: domain → last winning tier; 5% re-probe cheap-first)
 │
 ├─ Tier 1  Scrapling StealthyFetcher ── stealth Chromium (headless), optional round-robin proxy
 │            └─ is_blocked()? → escalate
 ├─ Tier 2  Crawlee PlaywrightCrawler ── regular Playwright Chromium
 │            └─ is_blocked()? → escalate
 ├─ Tier 3  Browser Use Cloud agent ──── paid, residential proxies + CAPTCHA solving, $0.50/run cap
 │            └─ empty? → escalate
 └─ Tier 4  Firecrawl API ────────────── key or keyless free tier
              └─ empty? → "All tiers failed"
 │
 ▼
markitdown → Markdown (PDF/DOCX handled at tier 1), optional --css fields via Scrapling selectors
```

- **Retries vs escalation:** transient network errors are retried in the same tier (3 attempts, exponential backoff). A block (`BlockedError`) moves the URL to the next tier.
- **When a page counts as blocked** (`scraper/detect.py`), any one of these:
  - status 401, 403, 407, 429 or 503
  - HTML containing "just a moment", "checking your browser", "cf-challenge", "captcha" or "access denied"
  - fewer than 200 characters of text

### Finding 1: the block detector rejects good pages, at a cost

- **What happened:** tier 1 was re-run on Medium and Reddit. Both returned 200 with real content (234 KB and 935 KB).
- **Why they were rejected anyway:** the bare "captcha" marker matched ordinary reCAPTCHA code on the page:
  - Medium: `.grecaptcha-badge{visibility:hidden}` in its CSS
  - Reddit: a `gstatic.com/recaptcha/...` script tag
- **Likely cost:** `.scraper_memory.json` records these domains as tier-3-only (paid). They are probably the same false positive, so paid runs happened for pages tier 1 had already fetched:
  - `www.reddit.com`
  - `uxdesign.cc` (hosted on Medium)
  - `designerup.co`
  - `www.awwwards.com`
  - `www.sac-cas.ch`
- **Same risk elsewhere:**
  - The "access denied" marker can match ordinary page text the same way.
  - The 200-character length check doesn't strip tags (it only removes `<` and `>`), so it almost never fires.

### Finding 2: tier 1 isn't the cheap HTTP tier its docstring describes

- In Scrapling 0.4.10, `StealthyFetcher` is a stealth **Chromium browser**. Every URL launches a browser.
- The docstring describes something else: "browser-grade TLS/HTTP2 fingerprint, no real browser process". That is Scrapling's **`Fetcher`**, curl_cffi with `impersonate`. It's installed but never used.
- **Consequence 1:** there's no plain-HTTP fast path, which every article starts with.
- **Consequence 2:** tier 2 (plain Crawlee Playwright) is probably less stealthy than tier 1. The ladder steps down in stealth before it steps up in cost.

### Comparison with the methods from the summaries

| Method (source) | Scraper today | Gap |
|---|---|---|
| Browser-matching TLS/HTTP2 over plain HTTP: curl_cffi, utls (#5, #7, #10) | Missing (tier 1 is a browser) | Scrapling `Fetcher(impersonate="chrome")` is installed but unused |
| Escalate from cheap to heavy: HTTP, browser, solver, API (#3, #7, #9, #10) | Yes: 4 tiers plus per-domain memory and re-probe, ahead of most articles | Rung order: tier 2 is weaker than tier 1 |
| Detect challenges in the body, don't trust a 200 (#6, #9, #10) | Yes, but crude | False positives (above). Misses the `cf-mitigated: challenge` header, `cf_chl_opt` and `/cdn-cgi/challenge-platform/` |
| Stealth browser: Camoufox, SeleniumBase UC, patched Chromium (#5, #2) | Yes, tier 1 | Fine. `hide_canvas` and `block_webrtc` are available but off |
| Wait out or solve the JS challenge and Turnstile (#5, #9) | Not enabled | Scrapling's built-in `solve_cloudflare=True` (Turnstile and interstitial) is one argument away |
| Reuse `cf_clearance` with the same IP and User-Agent (#5, #10) | No: a fresh temporary profile per fetch | Persist `user_data_dir` per domain, or carry cookies into the HTTP tier |
| Consistent fingerprint: User-Agent, TLS, locale and proxy country (#5, #6, #10) | Partly: Scrapling generates a matching User-Agent | No `locale` or `timezone_id` matched to the proxy's location |
| Residential proxies with sticky sessions (#3, #5, #9) | Round-robin pool on tier 1 only. Tier 3 has residential proxies. | No stickiness, so the IP can change in the middle of a challenge |
| CAPTCHA solver service (#5, #10) | Tier 3 (paid) | Fine as a paid fallback |
| Managed API as last resort (#2, #6) | Tier 4 Firecrawl, including keyless | Matches the n8n thread's advice |
| Embedded JSON and XHR capture, e.g. `__NEXT_DATA__`, JSON-LD (#7) | Missing | A cheap win on single-page-app sites |
| Hidden feeds and sitemaps before scraping (#2) | Missing | Optional |
| Wayback Machine archive fallback (#6) | Missing | Optional free tier |
| AI Labyrinth / fake-content validation (#5) | Missing | Low priority |
| Robots, rate limit, crawl-delay, backoff, resume (#2 hardening) | Yes, in `--crawl` mode | Single-URL mode skips robots.txt |
| Calling the origin IP, reverse-engineering the JS challenge (#5) | Absent | Correctly left out: fragile and legally grey |
| Honest bot identification (#8 Cloudflare Browser Run) | Robots checks use the User-Agent `escalation-scraper`; page fetches present as a browser | A policy choice |

### Recommended changes, highest value first

1. **Fix `detect.py`.**
   - Drop the bare "captcha" and "access denied" markers.
   - Use Cloudflare-specific signals instead:
     - the `cf-mitigated` header
     - `cf_chl_opt`
     - `/cdn-cgi/challenge-platform/`
     - `<title>Just a moment`
     - `challenges.cloudflare.com/turnstile`, but only on pages with little text
   - Make the length check strip tags properly.
   - Add a test for each false positive.
   - Then clear the stale tier-3 entries from `.scraper_memory.json`.
2. **Enable `solve_cloudflare=True` in tier 1.**
3. **Add a real HTTP tier 0** using Scrapling `AsyncFetcher(impersonate="chrome")`. It needs no new dependency.
4. **Rethink tier 2.** Either drop it, or make it genuinely different from tier 1: for example `StealthyFetcher` with `real_chrome=True`, or a visible (headful) browser window.
5. **Later:**
   - a persistent profile per domain, so `cf_clearance` is reused
   - sticky proxies
   - extracting `__NEXT_DATA__` and JSON-LD

### Notes

- `.env` sets `SCRAPER_ENABLE_AGENT`. If it's true, normal runs can reach paid tier 3. Tier 3 was forced off during testing.
- The false positive was confirmed on Medium and Reddit only. The other tier-3 domains are inferred.
- No code was changed during this analysis.

