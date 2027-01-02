"""Build 446: "Ace stiffed me", "Ace isn't paying", "give up on the Ace invoice", "mark Ace as bad debt" went to the
AI. The first two show the options (nothing changes); the last two write the invoice off (undoable)."""
import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,want", [("ace plumbing stiffed me", {"nonpay": "ace plumbing", "loose": True}),
                                    ("ace plumbing isn't paying", {"nonpay": "ace plumbing", "loose": True}),
                                    ("give up on the ace plumbing invoice", {"write_off": "ace plumbing", "loose": True}),
                                    ("give up on the money from ace plumbing", {"write_off": "ace plumbing", "loose": True}),
                                    ("mark ace plumbing as bad debt", {"write_off": "ace plumbing", "loose": True})])
def test_parse(t, want):
    assert todochat.parse(t) == want


@pytest.mark.parametrize("t", ["the printer is not paying off", "give up on the project"])
def test_left_alone(t):
    assert todochat.parse(t) is None


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_chat(web, store):
    _say(web, "invoice ace plumbing 1200")
    assert "write off" in _say(web, "ace plumbing stiffed me").lower()
    assert any(t["text"].startswith("Get paid: ace plumbing") for t in store.todos())  # nothing changed
    _say(web, "mark ace plumbing as bad debt")
    assert not any(t["text"].startswith("Get paid: ace plumbing") for t in store.todos())
    assert _say(web, "my knee stiffed me") == "→AI"
