"""Build 372: "what did I finish today?" went to the AI, which can't see your list. It answers from ticked-off to-dos."""
import time

import pytest

from bravo import todochat


@pytest.mark.parametrize("t,span", [("what did I finish today?", "today"), ("what have I done today", "today"),
                                    ("what did I get done this week", "this week"), ("what did we knock out yesterday", "yesterday")])
def test_parse(t, span):
    assert todochat.parse(t) == {"finished": span}


def test_lists_done_today(store, monkeypatch):
    noon = time.mktime((2026, 12, 30, 12, 0, 0, 0, 0, -1))  # a Wednesday
    monkeypatch.setattr(time, "time", lambda: noon)
    a, b, c = store.add_todo("Order drywall"), store.add_todo("Call Bob"), store.add_todo("Pick up permit")
    store.complete_todo(a, at=noon - 3600)
    store.complete_todo(b, at=noon - 86400)  # yesterday
    r = todochat.run({"finished": "today"}, store)
    assert r == "✅ 1 done today:\n• Order drywall"
    assert todochat.run({"finished": "yesterday"}, store) == "✅ 1 done yesterday:\n• Call Bob"
    assert todochat.run({"finished": "this week"}, store).startswith("✅ 2 done this week (since Monday):")
    assert "Pick up permit" not in todochat.run({"finished": "this week"}, store)


def test_nothing(store):
    assert todochat.run({"finished": "today"}, store).startswith("✅ Nothing ticked off today yet.")
