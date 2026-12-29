"""Build 366: "Deck Co is interested", "Ace wants to move forward", "Deck Co liked the quote" went to the AI. They move
an existing lead to replied 🔥 (never won — nothing's signed). Sentences about anyone else still go to the AI."""
import pytest

from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


@pytest.mark.parametrize("t", ["Deck Co is interested", "Deck Co wants to talk", "Deck Co liked the quote",
                               "Deck Co seems really interested", "Deck Co wants to meet"])
def test_moves_to_replied(web, store, t):
    lid = store.add_lead("Deck Co", "")
    assert say(web, t).startswith("📇 “Deck Co” → replied 🔥")
    assert store.lead(lid)["status"] == "replied"


@pytest.mark.parametrize("t", ["Zebra is interested", "my wife is interested", "she seems interested",
                               "the client wants to talk"])
def test_not_a_lead(web, store, t):
    store.add_lead("Deck Co", "")
    assert say(web, t) == "→AI"
