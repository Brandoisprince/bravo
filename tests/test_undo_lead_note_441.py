"""Build 441: a chat note on a lead ("Maria Garcia lives at 12 Main St", "note for …", "… is thinking about it")
couldn't be taken back — "undo" said there was nothing to undo."""
from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    return wait(web, web("/api/chat", {"text": t})["job"])["result"]


def test_undo_note(web, store):
    lid = store.add_lead("Maria Garcia")
    _say(web, "note for maria garcia: wants tile")
    out = _say(web, "Maria Garcia lives at 12 Main St")
    assert out.endswith("(Wrong? Say “undo”.)")
    assert _say(web, "undo") == "↩️ Took back that note on Maria Garcia."
    note = store.lead(lid)["note"]
    assert "wants tile" in note and "12 Main St" not in note


def test_scratch_that(web, store):
    lid = store.add_lead("Maria Garcia")
    _say(web, "maria garcia is thinking about it")
    assert _say(web, "scratch that").startswith("↩️ Took back that note")
    assert not store.lead(lid)["note"]


def test_undo_once(web, store):
    store.add_lead("Maria Garcia")
    _say(web, "maria garcia is thinking about it")
    _say(web, "undo")
    assert _say(web, "undo").startswith("↩️ Nothing for me to undo")
