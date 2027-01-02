"""Build 442: chat lead changes — a stage ("Maria Garcia said yes" → won) or a price ("… is worth 5000") — couldn't be
undone from chat; the reply said to tap ↩ in the Leads tab."""
from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    return wait(web, web("/api/chat", {"text": t})["job"])["result"]


def test_undo_status(web, store):
    lid = store.add_lead("Maria Garcia")
    assert _say(web, "maria garcia said yes").endswith("(Wrong? Say “undo”.)")
    assert store.lead(lid)["status"] == "won"
    assert _say(web, "undo") == "↩️ Put “Maria Garcia” back to new."
    assert store.lead(lid)["status"] == "new"


def test_undo_value(web, store):
    lid = store.add_lead("Maria Garcia")
    store.set_lead_value(lid, 3000)
    _say(web, "maria garcia is worth 5000")
    assert _say(web, "undo") == "↩️ Put “Maria Garcia” back to its old price ($3,000)."
    assert store.lead(lid)["value"] == 3000


def test_undo_status_and_value(web, store):
    lid = store.add_lead("Maria Garcia")
    _say(web, "we won maria garcia for $4,500")
    assert store.lead(lid)["status"] == "won" and store.lead(lid)["value"] == 4500
    assert _say(web, "undo") == "↩️ Put “Maria Garcia” back to new and no price."
    assert store.lead(lid)["status"] == "new" and not store.lead(lid)["value"]
