"""Safe defensive demos run on synthetic data only and catch the planted patterns."""
from bravo import labkit


def test_detector_catches_both_planted_threats():
    d = labkit.exfil_demo(seed=7)
    rules = {f.rule for f in d["findings"]}
    assert "beaconing" in rules and "dns-tunnel" in rules
    beacon = next(f for f in d["findings"] if f.rule == "beaconing")
    assert beacon.severity == "high" and beacon.dst == "sync.cdn-metrics.test"
    assert all(f.teaches for f in d["findings"])  # every finding explains the defensive idea


def test_normal_destinations_are_not_flagged():
    d = labkit.exfil_demo()
    flagged = {f.dst for f in d["findings"]}
    assert not (flagged & set(labkit.COMMON))  # ordinary browsing isn't a false positive


def test_entropy_tells_random_from_words():
    assert labkit._entropy("the.weather.test") < labkit._entropy("x7f9q2zk8m3p1a4b")


def test_report_is_honest_about_being_synthetic():
    r = labkit.exfil_report()
    assert "synthetic" in r.lower() and "Limits:" in r
    assert "Unknown demo" in labkit.run_demo("nope")


def test_stable_across_seeds():
    for seed in (1, 42, 99):
        rules = {f.rule for f in labkit.exfil_demo(seed)["findings"]}
        assert {"beaconing", "dns-tunnel"} <= rules
