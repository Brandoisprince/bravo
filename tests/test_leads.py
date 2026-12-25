"""The leads / sales pipeline: add a prospect, write a pitch, track contacted/replied/won."""
import pytest

from bravo.store import LEAD_STATUSES
from tests.test_web import web, wait  # noqa: F401  (reuse the live-server fixture)


# ---- the store keeps the pipeline ----

def test_store_add_list_status_delete(store):
    a = store.add_lead("Joe's Pizza", "no website")
    b = store.add_lead("Dave's Garage", "old slow site")
    assert [l["name"] for l in store.leads()] == ["Dave's Garage", "Joe's Pizza"]  # newest first
    assert store.lead(a)["status"] == "new"

    store.set_lead_status(a, "contacted")
    assert store.lead(a)["status"] == "contacted"

    store.set_lead_status(a, "won")                 # won/lost sink to the bottom
    assert [l["id"] for l in store.leads()][-1] == a

    store.delete_lead(b)
    assert store.lead(b) is None


def test_bad_status_is_rejected(store):
    lid = store.add_lead("X")
    with pytest.raises(ValueError):
        store.set_lead_status(lid, "definitely-paying")


def test_statuses_are_the_pipeline_stages():
    assert LEAD_STATUSES == ("new", "contacted", "replied", "won", "lost")


def test_lead_counts_summarize_the_pipeline(store):
    assert store.lead_counts() == {"new": 0, "contacted": 0, "replied": 0, "won": 0, "lost": 0}
    a = store.add_lead("A")
    b = store.add_lead("B")
    store.add_lead("C")
    store.set_lead_status(a, "replied")
    store.set_lead_status(b, "won")
    assert store.lead_counts() == {"new": 1, "contacted": 0, "replied": 1, "won": 1, "lost": 0}


def test_leads_route_includes_counts(web):
    web("/api/lead/add", {"name": "Joe's Pizza"})
    body = web("/api/leads")
    assert body["counts"]["new"] == 1 and sum(body["counts"].values()) == 1


# ---- the phone drives it ----

def test_pipeline_roundtrip_from_phone(web):
    assert web("/api/leads")["leads"] == []
    lid = web("/api/lead/add", {"name": "Joe's Pizza", "note": "no website"})["id"]
    leads = web("/api/leads")["leads"]
    assert len(leads) == 1 and leads[0]["name"] == "Joe's Pizza"
    assert web("/api/leads")["statuses"] == list(LEAD_STATUSES)

    web("/api/lead/status", {"id": lid, "status": "replied"})
    assert web("/api/leads")["leads"][0]["status"] == "replied"

    web("/api/lead/delete", {"id": lid})
    assert web("/api/leads")["leads"] == []


def test_add_rejects_empty_name(web):
    try:
        web("/api/lead/add", {"name": "   "})
        raise AssertionError("expected 400")
    except Exception as e:
        assert "400" in str(e)


def test_bad_status_route_returns_400(web):
    lid = web("/api/lead/add", {"name": "X"})["id"]
    try:
        web("/api/lead/status", {"id": lid, "status": "nope"})
        raise AssertionError("expected 400")
    except Exception as e:
        assert "400" in str(e)


def test_write_pitch_runs_a_job_and_saves_it(web, settings):
    lid = web("/api/lead/add", {"name": "Joe's Pizza", "note": "no website"})["id"]
    job = wait(web, web("/api/lead/pitch", {"id": lid})["job"])
    assert job["status"] == "done" and job["kind"] == "chat" and job.get("doc")
    assert (settings.documents / job["doc"]).exists()
    assert "ready" in (job.get("ready") or "").lower()
    assert web("/api/lead/pitch", {"id": 99999})["message"] == "That lead is gone."


def test_morning_money_nudge(store, monkeypatch):
    from bravo import clock
    monkeypatch.setattr(clock, "next_holiday", lambda now: None)  # real clock: on a holiday the wording softens
    from bravo import morning
    assert morning.money_nudge(store) == ""          # nothing to chase, no line
    store.add_todo("call supplier")
    a = store.add_lead("Joe's Pizza")
    store.set_lead_status(a, "replied")
    store.add_lead("Dave's Garage")                  # stays 'new'
    msg = morning.money_nudge(store)
    assert "Joe's Pizza replied — follow up" in msg and "1 new lead to pitch" in msg and "1 to-do" in msg
    # and it rides along in the full brief, without disturbing the quiet-night logic
    assert msg in morning.compose(store)


def test_morning_names_leads_waiting_for_a_reply(store):
    import time
    from bravo import morning
    a = store.add_lead("Ace Plumbing")
    store.set_lead_status(a, "contacted")
    now = time.time()
    assert "no reply yet" not in morning.money_nudge(store, now)           # contacted today: not yet
    later = now + 4 * 86400
    assert "no reply yet from Ace Plumbing after 3+ days" in morning.money_nudge(store, later)
    b = store.add_lead("Bay Builders")
    store.set_lead_status(b, "contacted")
    assert "Bay Builders" not in morning.money_nudge(store, now + 86400)
    assert "and 1 more" in morning.money_nudge(store, now + 5 * 86400)
