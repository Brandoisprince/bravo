"""Weekly pipeline recap: the plain-language 'where the money stands' summary.

The core (summarize) is pure — we pin `now` and feed raw lead rows, so counts are deterministic.
"""
import time

from bravo import recap
from tests.test_web import web  # noqa: F401  (reuse the live-server fixture)

NOW = 1_700_000_000.0
DAY = 24 * 3600


def _lead(name, status, created_days_ago=0, updated_days_ago=0):
    return {"name": name, "status": status,
            "created": NOW - created_days_ago * DAY,
            "updated": NOW - updated_days_ago * DAY}


def test_counts_new_advanced_and_replies():
    leads = [
        _lead("Fresh", "new", created_days_ago=1),                 # new, this week, to pitch
        _lead("Old new", "new", created_days_ago=30),              # new but old
        _lead("Pitched", "contacted", created_days_ago=10, updated_days_ago=2),  # advanced this wk
        _lead("Hot", "replied", created_days_ago=20, updated_days_ago=1),        # reply to chase
        _lead("Closed", "won", created_days_ago=40, updated_days_ago=3),         # win this week
        _lead("Dead", "lost", created_days_ago=50, updated_days_ago=40),
    ]
    r = recap.summarize(leads, NOW)
    assert r["ok"]
    assert r["open"] == 4          # 2 new + 1 contacted + 1 replied (won/lost excluded)
    assert r["won_total"] == 1
    joined = " ".join(r["lines"])
    assert "1 new lead added" in joined           # only the recent 'new'
    assert "closed 1 deal this week" in joined.lower() or "closed 1 deal" in joined
    assert "Hot" in joined                         # the replied lead is named to follow up
    assert "replied" in joined.lower()


def test_focus_prioritizes_replies_over_pitches():
    leads = [_lead("A", "replied", updated_days_ago=1), _lead("B", "new", created_days_ago=1)]
    assert "replied" in recap.summarize(leads, NOW)["focus"].lower()


def test_focus_when_only_new_leads():
    leads = [_lead("B", "new", created_days_ago=1)]
    assert "pitch" in recap.summarize(leads, NOW)["focus"].lower()


def test_empty_pipeline_has_safe_focus():
    r = recap.summarize([], NOW)
    assert r["ok"] and r["open"] == 0 and r["won_total"] == 0
    assert "add" in r["focus"].lower()


def test_names_capped_at_three_with_more_marker():
    leads = [_lead(f"L{i}", "replied", updated_days_ago=1) for i in range(5)]
    line = " ".join(recap.summarize(leads, NOW)["lines"])
    assert "+2 more" in line


def test_weekly_pipeline_never_raises_on_bad_store():
    class Bad:
        def leads(self, limit=1000):
            raise RuntimeError("db down")

    r = recap.weekly_pipeline(Bad())
    assert r["ok"] is False and r["focus"]  # a friendly message, not a crash


def test_recap_route(web):
    web("/api/lead/add", {"name": "Needs a website", "note": "no site"})
    r = web("/api/recap")  # GET route — no body
    assert r["ok"] and r["open"] >= 1
    assert isinstance(r["lines"], list) and r["focus"]


def test_lost_is_not_progress():
    from bravo import recap
    now = 1_000_000.0
    leads = [{"name": "A", "status": "lost", "created": now - 30 * 86400, "updated": now - 3600},
             {"name": "B", "status": "contacted", "created": now - 30 * 86400, "updated": now - 3600}]
    r = recap.summarize(leads, now)
    assert any("1 lead moved forward" in x for x in r["lines"])
    assert any("said no this week" in x for x in r["lines"])
