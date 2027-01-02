"""Build 438: "Maria Garcia is thinking about it" / "Ace wants to wait" went to the AI — now a dated note on the lead
(stage unchanged). Part of a name asks "Did you mean …?"."""
import pytest

from bravo import leadchat
from tests.test_web import wait, web  # noqa: F401

L = [{"id": 1, "name": "Maria Garcia", "status": "contacted"}, {"id": 2, "name": "Ace Plumbing", "status": "new"}]


@pytest.mark.parametrize("t,lid,note", [("maria garcia is thinking about it", 1, "is thinking about it"),
                                        ("Ace Plumbing wants to wait until march", 2, "wants to wait until march"),
                                        ("maria garcia wants to talk to her husband", 1, "wants to talk to her husband"),
                                        ("maria garcia is on the fence", 1, "is on the fence"),
                                        ("ace plumbing is waiting on the bank", 2, "is waiting on the bank")])
def test_note(t, lid, note):
    assert leadchat.parse(t, L) == {"note_for": lid, "note": note}


def test_part_name_asks():
    assert "Did you mean Maria Garcia?" in leadchat.parse("garcia is getting other quotes", L)["ask"]


@pytest.mark.parametrize("t", ["my wife is thinking about it", "i want to wait"])
def test_left_alone(t):
    assert leadchat.parse(t, L) is None


def test_chat(web, store):
    lid = store.add_lead("Maria Garcia")
    r = web("/api/chat", {"text": "Maria Garcia is thinking about it"})
    assert r.get("handled") and wait(web, r["job"])["result"] == "📝 Noted on Maria Garcia: “is thinking about it”. (Wrong? Say “undo”.)"
    assert store.lead(lid)["status"] == "new"
