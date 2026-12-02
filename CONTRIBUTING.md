# Contributing

Thanks for helping. Issues and pull requests are welcome.

1. Set up as in [AGENTS.md](AGENTS.md#set-it-up) and check that `python -m pytest -q` passes.
2. Make a branch. Write a test first; tests must run offline (use the fake fetchers in `tests/`).
3. Keep the change small. Say in the commit message why it is needed.
4. If the change affects real sites, run `python -m scraper.bench` and include the table in the pull request.
5. If you change the verdict rules in `scraper/gate.py` or `scraper/detect.py`, make the same change in the standalone skill, `skills/escalation-scraper/scripts/scrape.py`. `tests/test_skill.py` fails until both agree.

Good first contributions:

- Real block pages for `tests/fixtures/` (Cloudflare 1010, 1015, 1020; DataDome; Akamai), so the gate is tested on what sites actually send.
- New targets for `bench/targets.csv` that a category is missing (rate limits, logins with test accounts).
- Corrections to the verdict rules in `scraper/gate.py`.

Changes that add ways around access control (origin-IP bypass, reverse-engineered challenge scripts, posing as verified bots, getting past logins or paywalls) will not be merged. See the ground rules in the [README](README.md#responsible-use).
