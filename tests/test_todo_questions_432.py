"""Build 432: "what did I forget?", "what's done?", "what's most important?" went to the AI."""
import time

import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,want", [("what did i forget", {"show": True, "due": True, "overdue": True}),
                                    ("what have i missed", {"show": True, "due": True, "overdue": True}),
                                    ("what's done", {"finished": "today"}),
                                    ("what's been done this week", {"finished": "this week"}),
                                    ("what's most important", {"next": True}),
                                    ("what's my top priority today", {"next": True})])
def test_parse(t, want):
    assert todochat.parse(t) == want


def test_chat(web, store):
    store.add_todo("Call the inspector", time.time() - 86400 * 2)
    store.add_todo("Buy screws", None)
    say = lambda t: wait(web, web("/api/chat", {"text": t})["job"])["result"]  # noqa: E731
    assert "Call the inspector" in say("what did i forget?") and "overdue" in say("what did i forget?")
    assert say("what's most important?").startswith("👉 Next: Call the inspector")
    assert "Nothing ticked off today" in say("what's done?")
