"""Build 263: "cancel the supplier call" / "call off the inspection" / "skip the drywall order" take a to-do off
the list, and "undo" / "put it back" brings it back exactly — due time and all."""
import time

import pytest

from bravo import todochat as tc
from tests.test_web import no_proxy, wait, web  # noqa: F401


def say(store, t):
    return tc.run(tc.parse(t), store)


@pytest.mark.parametrize("text", ["cancel the supplier call", "call off the supplier call", "skip the supplier call"])
def test_cancel_then_undo(store, text):
    tid = store.add_todo("Call the supplier", time.time() + 7200)
    before = store.todo(tid)
    out = say(store, text)
    assert out.startswith("🗑 Removed “Call the supplier”") and "Say “undo”" in out and store.todo(tid) is None
    assert say(store, "undo") == "↩️ Put “Call the supplier” back on your list with its due time."
    assert store.todo(tid) == before
    assert say(store, "undo").startswith("↩️ Nothing for me to undo")  # only once (292: said here, not the AI)


def test_undo_expires(store, monkeypatch):
    store.add_todo("Order drywall")
    say(store, "cancel order drywall")
    real = time.time
    monkeypatch.setattr(time, "time", lambda: real() + 16 * 60)
    assert say(store, "put it back") == ""


def test_cancel_without_a_matching_todo_is_not_mine(store):
    store.add_todo("Order drywall")
    assert say(store, "cancel netflix") == "" and len(store.todos()) == 1


def test_tv_skip_is_not_swallowed(web, store):  # noqa: F811
    store.add_todo("Order drywall")
    r = web("/api/chat", {"text": "skip this song"})
    if r.get("handled"):
        assert "Removed" not in wait(web, r["job"])["result"]
    assert len(store.todos()) == 1


@pytest.mark.parametrize("text,kept", [("cancel the order", True), ("skip the deck", True),
                                       ("cancel the lumber order", False), ("cancel order lumber for the deck", False)])
def test_cancel_needs_a_close_match(store, text, kept):
    store.add_todo("Order lumber for the deck")
    say(store, text)
    assert (len(store.todos()) == 1) is kept


def test_cancel_a_one_word_todo(store):
    store.add_todo("Inspection")
    assert "Removed “Inspection”" in say(store, "call off the inspection")
