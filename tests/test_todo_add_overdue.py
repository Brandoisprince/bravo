"""Build 329: "add buy drywall screws" went to the AI and nothing was added; "what's overdue" went to the AI too."""
import time

import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,item", [("add buy drywall screws", "Buy drywall screws"),
                                    ("add call the inspector", "Call the inspector"),
                                    ("add pay the hydro bill", "Pay the hydro bill"),
                                    ("please add order lumber", "Order lumber"),
                                    ("add sign the contract", "Sign the contract")])
def test_add_with_action_word(t, item):
    assert todochat.parse(t) == {"add": item}


@pytest.mark.parametrize("t", ["add tax", "add a line for cleanup", "add milk", "add 500 to Ace invoice",
                               "add Bob Smith as a lead", "add check engine light to the estimate",
                               "add call to action to the email"])
def test_not_a_todo(t):
    assert "add" not in (todochat.parse(t) or {})


@pytest.mark.parametrize("t", ["what's overdue", "anything overdue?", "what am I late on", "is anything past due",
                               "what am I behind on", "which tasks are overdue"])
def test_overdue_forms(t):
    assert todochat.parse(t) == {"show": True, "due": True, "overdue": True}


def test_overdue_answers(web, store):
    now = time.time()
    store.add_todo("Call the inspector", now - 3 * 3600)
    store.add_todo("Order lumber", now + 3600)
    r = wait(web, web("/api/chat", {"text": "what's overdue"})["job"])["result"]
    assert r.startswith("⏰ 1 overdue") and "Call the inspector" in r and "Order lumber" not in r
    wait(web, web("/api/chat", {"text": "done with the inspector call"})["job"])
    r = wait(web, web("/api/chat", {"text": "anything overdue?"})["job"])["result"]
    assert r.startswith("⏰ Nothing overdue.")


def test_add_by_chat(web, store):
    r = wait(web, web("/api/chat", {"text": "add buy drywall screws"})["job"])["result"]
    assert "Buy drywall screws" in r and [x["text"] for x in store.todos()] == ["Buy drywall screws"]
