# Running the scraper in Docker

The repository includes a `Dockerfile` and `docker-compose.yml`. The image contains everything the scraper needs: Python, Chromium, the stealth browser (Patchright) and all system libraries. Nothing has to be installed on your computer except Docker.

## Requirements

- Docker Desktop (macOS, Windows) or Docker Engine (Linux). Tested on macOS with Apple Silicon (Docker 29.5).
- About 5 GB of free disk space for the image.
- A copy of this repository (`git clone https://github.com/blackjesus5/escalation-scraper.git`).

## First run

```bash
git clone https://github.com/blackjesus5/escalation-scraper.git
cd escalation-scraper
docker compose build                              # once; downloads ~1.5 GB, builds a ~4.9 GB image
docker compose run --rm scraper https://example.com
```

## Everyday use

```bash
# One page, Markdown to the terminal
docker compose run --rm scraper https://example.com

# One page, saved to a file on your computer
docker compose run --rm scraper https://example.com > page.md

# Many pages: put URLs in data/urls.txt, results appear in data/results/
docker compose run --rm scraper --crawl urls.txt --out results/ --resume
```

Arguments are the same as `python -m scraper` (see the main README).

## Where the files go

The container's working folder `/data` is the `data/` folder in the repository on your computer:

| On your computer | What |
|---|---|
| `data/urls.txt` | input for `--crawl` (you create it) |
| `data/results/` | one `.md` per page plus `results.jsonl` (with `--out results/`) |
| `data/.scraper_memory.json` | which tier worked per site, kept between runs |
| `data/storage/profiles/` | one browser profile per site (Cloudflare cookies), kept between runs |

`data/` is in `.gitignore`. Delete it to reset the tier memory.

## Settings and API keys

Copy `.env.example` to `.env` and edit it. `docker compose` passes it into the container automatically. Without a `.env`, the scraper runs on the free tiers 0–2. To override one setting for a single run:

```bash
docker compose run --rm -e SCRAPER_ENABLE_HTTP=false scraper https://www.reddit.com/r/...
```

## Updating

```bash
git pull
docker compose build --pull     # also refreshes the base image
```

## Docker versus a native install

| | Docker | Native (`install.md`) |
|---|---|---|
| Setup on a new machine | Docker + 2 commands | Python, venv, 3 install commands, browsers |
| Works the same everywhere | yes | depends on the machine |
| Disk space | ~4.9 GB | ~1.5 GB |
| Cloudflare challenge in our test | solved, 103 s | solved, 16 s |
| Visible browser window for debugging | not available | available |
| Tier 2 (installed Google Chrome) | not available: no Chrome in the image, so tier 2 errors and the ladder moves on | available |

Measured on 2026-11-16 on the scrapingcourse.com practice page. The container runs headless Linux Chromium without a graphics card, which bot checks score as less human (see lesson 4 of the teaching course), so challenges can need more attempts.

## Running on a server

The same image runs on any Linux server. Keep in mind that a server has a datacenter IP address, which Cloudflare trusts much less than a home connection. For protected sites you will likely need residential proxies there (`SCRAPER_PROXIES`); see lesson 6 of the teaching course.
