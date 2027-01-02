"""Build 451: the truck's whole service log ("show my service log", "what work has been done on the truck?") and
"oil change done at 45,300"."""
import time

import pytest

from bravo import automotive, servicelog
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t", ["show my service log", "truck service history", "what work has been done on the truck",
                               "maintenance records", "service log for the truck"])
def test_history_parse(t):
    assert servicelog.parse(t) == {"history": True}


def test_done_at_miles():
    assert servicelog.parse("oil change done at 45,300") == {"log": "oil change", "miles": 45300.0, "amt": None, "past": None}


def test_not_history():
    assert servicelog.parse("service history of a 2015 f150") is None


def test_chat(web, store):
    automotive.enroll(store, "Truck", "simulated")
    say = lambda t: wait(web, web("/api/chat", {"text": t})["job"])["result"]  # noqa: E731
    assert say("show my service log").startswith("🔧 Nothing on your truck's service log yet.")
    store.add_service("oil change", 45000, time.mktime((2026, 11, 20, 12, 0, 0, 0, 0, -1)))
    store.add_service("tire rotation", None)
    out = say("truck service history")
    lines = out.split("\n")
    assert lines[0] == "🔧 Truck service log (newest first):"
    assert lines[1].startswith("• 🛞 ") and lines[1].endswith("— tire rotation")
    assert lines[2] == "• 🛢️ Nov 20, 2026 — oil change at 45,000 mi"
