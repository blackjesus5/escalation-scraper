from scraper.memory import TierMemory

def test_get_none_when_unknown():
    m = TierMemory()
    assert m.get("https://new.com/x") is None

def test_record_then_get_by_domain():
    m = TierMemory()
    m.record("https://a.com/page1", 2)
    assert m.get("https://a.com/page2") == 2   # same domain, different path

def test_persists_across_instances(tmp_path):
    p = tmp_path / "mem.json"
    TierMemory(path=str(p)).record("https://a.com/x", 3)
    assert TierMemory(path=str(p)).get("https://a.com/y") == 3
