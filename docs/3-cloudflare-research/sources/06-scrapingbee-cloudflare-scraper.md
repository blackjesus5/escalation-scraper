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
