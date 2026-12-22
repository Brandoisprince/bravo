"""Build 188: "follow up with Bob Smith next week" → a timed to-do; "I closed the deal with Ace Plumbing" → won."""
import pytest

from bravo import leadchat as lc, todochat as tc
from tests.test_web import wait, web  # noqa: F401

LEADS = [{"id": 1, "name": "Ace Plumbing", "status": "contacted", "value": 0},
         {"id": 2, "name": "Bob Smith", "status": "replied", "value": 0}]


@pytest.mark.parametrize("text,lid,status", [
    ("I closed the deal with Ace Plumbing", 1, "won"), ("we signed the contract with Bob Smith", 2, "won"),
    ("landed the job for Ace Plumbing", 1, "won"), ("lost the bid to Ace Plumbing", 1, "lost"),
])
def test_deal_sentences(text, lid, status):
    assert lc.parse(text, LEADS) == {"move": [lid], "status": status}


@pytest.mark.parametrize("text", ["follow up with Bob Smith next week", "I need to call the supplier tomorrow at 9",
                                  "check in with the inspector in 2 hours", "meet the client at 3pm"])
def test_timed_followups_become_todos(text):
    assert tc.parse(text)["add"]


@pytest.mark.parametrize("text", ["call Bob Smith", "email me", "call me maybe", "call the tv repair guy"])
def test_untimed_are_not_todos(text):
    assert tc.parse(text) is None


def test_end_to_end(web, store):  # noqa: F811
    store.add_lead("Ace Plumbing")
    out = wait(web, web("/api/chat", {"text": "follow up with Ace Plumbing next week"})["job"])["result"]
    assert "Follow up with Ace Plumbing" in out and "⏰" in out
    t = store.todos()[0]
    assert t["due"] and "next week" not in t["text"].lower()
    out = wait(web, web("/api/chat", {"text": "I closed the deal with Ace Plumbing"})["job"])["result"]
    assert "WON" in out
    assert store.leads()[0]["status"] == "won"
