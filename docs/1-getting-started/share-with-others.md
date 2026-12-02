# Sharing the scraper with other people

The repository is public, so anyone can install it. Send them the link and pick one of three ways.

## Option A: their AI assistant sets it up

If they use an AI coding assistant (Claude Code, Codex, Cursor, Copilot or similar), they paste the prompt from the README's [Use it with your AI assistant](../../README.md#use-it-with-your-ai-assistant) section. The assistant reads [`AGENTS.md`](../../AGENTS.md), installs everything, runs the tests and scrapes a first page.

## Option B: Docker

They need Docker Desktop and Git. Then:

```bash
git clone https://github.com/blackjesus5/escalation-scraper.git
cd escalation-scraper
docker compose build
docker compose run --rm scraper https://example.com
```

Full guide: [`docker.md`](docker.md).

- **Pros:** identical setup on macOS, Windows and Linux; nothing to install apart from Docker; versions are frozen in the image.
- **Cons:** about 4.9 GB; challenges solve more slowly than natively; no tier 2 (the image has no Google Chrome).

## Option C: native install

For people comfortable with Python 3.11 or newer: the five commands in the README's [Quick start](../../README.md#quick-start), or the full walkthrough in [`install.md`](install.md).

- **Pros:** smaller, faster Cloudflare solving, a visible browser window for debugging, tier 2 on their own Chrome.
- **Cons:** more steps; results can differ between machines and library versions.

## What to tell them

- With no `.env`, everything runs free on tiers 0–2. Paid tiers (3: Browser Use, 4: Firecrawl) need their own API keys in `.env`; never share yours.
- Output goes to the `data/` folder (Docker) or to wherever they run it (native).
- Read [`overview.md`](overview.md) for how it works, and open [`../4-teaching-tools/cloudflare-scraping-course.html`](../4-teaching-tools/cloudflare-scraping-course.html) for the background.
- Responsible use: robots.txt is honoured in crawl mode; whether a site's terms allow scraping is their responsibility.
