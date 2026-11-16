# Escalation-ladder scraper in a container.
# Base: Microsoft's Playwright image (Ubuntu 24.04 + Python + Chromium + the
# system libraries browsers need). Its version matches the playwright package
# pinned by this project, so the bundled Chromium is the one Playwright expects.
FROM mcr.microsoft.com/playwright/python:v1.61.0-noble

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_BREAK_SYSTEM_PACKAGES=1

WORKDIR /app
COPY pyproject.toml README.md ./
COPY scraper ./scraper
# Free tiers (0-2) plus the client libraries for the optional paid tiers (3-4).
RUN pip install ".[browser,agent,api]" \
 # Scrapling's stealth Chromium (Patchright) and its system dependencies.
 && python -m patchright install --with-deps chromium \
 && scrapling install

# Run as the image's unprivileged user. Output, tier memory and Crawlee's
# working files go to /data, which docker-compose maps to ./data on the host.
RUN mkdir -p /data && chown pwuser:pwuser /data
USER pwuser
WORKDIR /data

ENTRYPOINT ["python", "-m", "scraper"]
CMD ["--help"]
