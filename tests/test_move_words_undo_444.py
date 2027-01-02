"""Build 444: "buy screws can wait till friday", "put off X until monday", "do X on friday instead" went to the AI;
and a moved to-do couldn't be undone."""
import time

import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,what,when_", [("buy screws can wait till friday", "buy screws", "friday"),
                                          ("put off the supplier call until monday", "the supplier call", "monday"),
                                          ("do buy screws on friday instead", "buy screws", "friday")])
def test_parse(t, what, when_):
    assert todochat.parse(t) == {"move": what, "when": when_, "loose": True}


def test_not_a_todo():
    assert todochat.parse("the game can wait") is None


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_undo_move(web, store):
    due = time.time() + 3600
    tid = store.add_todo("Buy screws", due)
    assert _say(web, "buy screws can wait till friday").endswith("(Wrong? Say “undo”.)")
    assert store.todo(tid)["due"] != due
    assert _say(web, "undo").startswith("↩️ Put “Buy screws” back to due ")
    assert abs(store.todo(tid)["due"] - due) < 1


def test_unknown_item_goes_to_ai(web, store):
    store.add_todo("Buy screws", time.time() + 3600)
    assert _say(web, "the game can wait till monday") == "→AI"
