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
