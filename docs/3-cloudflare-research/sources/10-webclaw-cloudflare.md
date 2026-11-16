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
