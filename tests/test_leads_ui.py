"""Leads pipeline: delete asks first, stages can go back, lost is reachable, bad ids are clean 400s."""
import urllib.error

import pytest

from bravo import web as w
from tests.test_web import web  # noqa: F401


def test_page_guards_delete_and_offers_back_and_lost():
    js = w.PAGE
    assert 'undoBar("🗑️ Deleted lead “"+d.name+"”"' in js  # build 257: Undo replaced the pop-up
    assert "const LEAD_PREV={contacted:\"new\",replied:\"contacted\",won:\"replied\",lost:\"contacted\"}" in js
    assert '"✗ lost"' in js


def test_status_back_and_lost_round_trip(web, store):
    lid = web("/api/lead/add", {"name": "Joe's Roofing", "note": "needs gutters"})["id"]
    for st in ("contacted", "replied", "won", "replied", "lost", "contacted"):
        assert web("/api/lead/status", {"id": lid, "status": st})["ok"]
        assert store.lead(lid)["status"] == st


@pytest.mark.parametrize("path", ["/api/lead/status", "/api/lead/delete", "/api/lead/pitch"])
def test_bad_lead_id_is_a_clean_400(web, path):
    with pytest.raises(urllib.error.HTTPError) as e:
        web(path, {"id": "abc", "status": "won"})
    assert e.value.code == 400


def test_double_add_does_not_duplicate(web, store):
    a = web("/api/lead/add", {"name": "Ace Plumbing"})
    b = web("/api/lead/add", {"name": "  ace   plumbing "})
    assert b["already"] and b["id"] == a["id"]
    assert sum(1 for x in store.leads() if x["name"].lower() == "ace plumbing") == 1


def test_lost_lead_can_be_added_again(web, store):
    a = web("/api/lead/add", {"name": "Bay Builders"})["id"]
    web("/api/lead/status", {"id": a, "status": "lost"})
    b = web("/api/lead/add", {"name": "Bay Builders"})
    assert not b.get("already") and b["id"] != a


def test_page_nudges_stale_contacted_leads():
    assert "time to follow up" in w.PAGE and "leadBusy" in w.PAGE
