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


from scraper.memory import TierMemory as _TM

def test_reprobe_never_when_rate_zero():
    mem = _TM(reprobe_rate=0.0, rng=lambda: 0.0)
    assert mem.should_reprobe() is False

def test_reprobe_always_when_rate_one():
    mem = _TM(reprobe_rate=1.0, rng=lambda: 0.99)
    assert mem.should_reprobe() is True

def test_reprobe_boundary_strict_less_than():
    assert _TM(reprobe_rate=0.05, rng=lambda: 0.05).should_reprobe() is False
    assert _TM(reprobe_rate=0.05, rng=lambda: 0.049).should_reprobe() is True
