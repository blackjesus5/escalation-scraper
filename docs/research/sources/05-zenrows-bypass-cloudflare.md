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
