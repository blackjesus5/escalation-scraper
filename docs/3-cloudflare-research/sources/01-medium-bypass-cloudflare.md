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
