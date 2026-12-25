"""Build 257: deleting a lead has Undo (the green bar) instead of "This can't be undone" — and Undo brings
it back whole: status, notes, job value, dates, same id."""
import urllib.error

from bravo import web as webmod
from tests.test_web import no_proxy, web  # noqa: F401


def test_delete_then_restore_exactly(web, store):  # noqa: F811
    lid = store.add_lead("Ace Plumbing", "no website")
    store.set_lead_status(lid, "replied")
    store.set_lead_value(lid, 4500)
    store.add_lead_note(lid, "wants a quote by Friday")
    before = store.lead(lid)
    r = web("/api/lead/delete", {"id": lid})
    assert r["ok"] and store.lead(lid) is None and r["undo"]["name"] == "Ace Plumbing"
    assert web("/api/lead/restore", {"row": r["undo"]})["id"] == lid
    assert store.lead(lid) == before


def test_double_undo_does_not_clobber(web, store):  # noqa: F811
    lid = store.add_lead("Bob Smith")
    gone = web("/api/lead/delete", {"id": lid})["undo"]
    web("/api/lead/restore", {"row": gone})
    new = web("/api/lead/restore", {"row": gone})["id"]
    assert new != lid and store.lead(lid)["name"] == "Bob Smith"


def test_junk_and_bad_status(web, store):  # noqa: F811
    for body in ({"row": {}}, {"row": None}):
        try:
            web("/api/lead/restore", body)
            raise AssertionError("junk was accepted")
        except urllib.error.HTTPError as e:
            assert e.code == 400
    lid = web("/api/lead/restore", {"row": {"name": "Deck Co", "status": "hacked"}})["id"]
    assert store.lead(lid)["status"] == "new"


def test_page():
    p = webmod.PAGE
    assert 'api("/api/lead/restore",{row:r.undo})' in p and "This can't be undone" not in p
