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
