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
