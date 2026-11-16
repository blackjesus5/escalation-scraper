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
