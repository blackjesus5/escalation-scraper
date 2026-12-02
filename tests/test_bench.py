import pytest

from scraper.bench import load_targets, matches, run, summarize, main
from scraper.gate import Verdict
from scraper.result import ScrapeResult, BlockedError


def test_load_targets_skips_comments_and_blanks(tmp_path):
    p = tmp_path / "t.csv"
    p.write_text("url,category,must_contain\n# note\nhttps://a.com,static,Hello\n\n")
    assert load_targets(str(p)) == [{"url": "https://a.com", "category": "static",
                                     "must_contain": "Hello"}]


def test_matches_ignores_case_and_whitespace():
    assert matches("You  bypassed\nthe Cloudflare", "you bypassed the cloudflare")
    assert not matches("nothing here", "Hello")
    assert matches("anything", "")          # empty must_contain = any page counts


class FakeOrch:
    """Scripted outcomes per URL: a markdown string or a BlockedError."""
    def __init__(self, outcomes):
        self.outcomes = outcomes
        self.memory = None

    async def scrape(self, url):
        out = self.outcomes[url]
        if isinstance(out, Exception):
            raise out
        return ScrapeResult(url=url, markdown=out, tier=1, status=200,
                            meta={"trace": [{"tier": 0, "verdict": "challenge"},
                                            {"tier": 1, "verdict": "ok"}]})


def ticking():
    t = iter(range(0, 1000, 2))     # every scrape takes 2 "seconds"
    return lambda: next(t)


@pytest.mark.asyncio
async def test_run_scores_success_wrong_page_and_failure():
    targets = [{"url": "https://a", "category": "static", "must_contain": "Hello"},
               {"url": "https://b", "category": "spa", "must_contain": "Products"},
               {"url": "https://c", "category": "spa", "must_contain": "x"}]
    fail = BlockedError("all tiers failed", status=403, verdict=Verdict.CHALLENGE)
    fail.trace = [{"tier": 0, "verdict": "challenge"}]
    orch = FakeOrch({"https://a": "Hello world", "https://b": "empty shell", "https://c": fail})
    rows = await run(targets, orch, clock=ticking())
    assert [(r["success"], r["wrong_page"], r["tier"]) for r in rows] == [
        (True, False, 1), (False, True, 1), (False, False, None)]
    assert rows[0]["seconds"] == 2
    assert rows[2]["verdicts"] == "0:challenge"


def test_summarize_per_category_table():
    rows = [
        {"category": "spa", "success": True, "wrong_page": False, "tier": 1, "seconds": 4.0},
        {"category": "spa", "success": False, "wrong_page": True, "tier": 0, "seconds": 1.0},
        {"category": "spa", "success": False, "wrong_page": False, "tier": None, "seconds": 9.0},
        {"category": "static", "success": True, "wrong_page": False, "tier": 0, "seconds": 0.5},
    ]
    table = summarize(rows)
    lines = table.splitlines()
    assert lines[0].startswith("| category | n | success | wrong page | tiers | median s | p90 s |")
    assert "| spa | 3 | 33% | 1 | 0:1 1:1 failed:1 | 4.0 | 9.0 |" in lines
    assert "| static | 1 | 100% | 0 | 0:1 | 0.5 | 0.5 |" in lines
    assert lines[-1] == "| all | 4 | 50% | 1 | 0:2 1:1 failed:1 | 2.5 | 9.0 |"


def test_main_uses_free_tiers_and_no_memory_by_default(tmp_path, monkeypatch):
    p = tmp_path / "t.csv"
    p.write_text("url,category,must_contain\nhttps://a,static,Hello\n")
    seen = {}

    def fake_build(settings):
        seen["agent"], seen["api"] = settings.enable_agent, settings.enable_api
        seen["profile_dir"] = settings.profile_dir
        orch = FakeOrch({"https://a": "Hello"})
        orch.memory = "should be cleared"
        seen["orch"] = orch
        return orch

    monkeypatch.setattr("scraper.bench.build_orchestrator", fake_build)
    out = tmp_path / "report.md"
    assert main(["--targets", str(p), "--out", str(out), "--cold"]) == 0
    assert seen["agent"] is False and seen["api"] is False
    assert seen["orch"].memory is None
    assert seen["profile_dir"] != "storage/profiles"      # --cold: throwaway profiles
    assert "| static | 1 | 100% |" in out.read_text()
