# Sharing the scraper with other people

There are three ways someone else can install and run it. All of them need access to the private GitHub repository first.

## Step 0: give them access

On GitHub: repository **Settings → Collaborators → Add people**, then enter their GitHub username. They get an email invitation. Read access is enough to install and run the scraper.

## Option A: Docker (recommended for most people)

They need Docker Desktop and Git. Then:

```bash
git clone git@github.com:blackjesus5/escalation-scraper.git
cd escalation-scraper
docker compose build
docker compose run --rm scraper https://example.com
```

Full guide: [`docker.md`](docker.md).

- **Pros:** identical setup on macOS, Windows and Linux; nothing to install apart from Docker; versions are frozen in the image.
- **Cons:** ~4.9 GB image; challenges solve more slowly than natively.

## Option B: native install

For people comfortable with Python (3.11 or newer). Clone the repository and follow [`install.md`](install.md) sections 2, 3 and 7.

- **Pros:** smaller, faster Cloudflare solving, a visible browser window for debugging.
- **Cons:** more steps; results can differ between machines and library versions.

## Option C: a prebuilt image (not set up)

The image could be published to GitHub's container registry, so people run `docker pull` instead of building. Because the repository is private, they would still need access and a GitHub login for Docker. Worth setting up only if many people use it, or if you want to run it on servers.

## What to tell them

- With no `.env`, everything runs free on tiers 0–2. Paid tiers (3: Browser Use, 4: Firecrawl) need their own API keys in `.env`; never share yours.
- Output goes to the `data/` folder (Docker) or to wherever they run it (native).
- Read [`overview.md`](overview.md) for how it works, and open [`../4-teaching-tools/cloudflare-scraping-course.html`](../4-teaching-tools/cloudflare-scraping-course.html) for the background.
- Responsible use: robots.txt is honoured in crawl mode; whether a site's terms allow scraping is their responsibility.
- The repository contains `ui-design-research/`, which includes full text and screenshots of other companies' websites. Keep sharing private.
