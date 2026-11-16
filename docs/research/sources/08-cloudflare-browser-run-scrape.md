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
