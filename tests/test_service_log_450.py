"""Build 450: the truck's service log by chat — "changed the oil today at 45,000 miles" → "when did I last change the
oil?". Only what the owner types (never read from or sent to the car). "change the oil" (no done-word) is not logged."""
import time

import pytest

from bravo import automotive, servicelog
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,want", [
    ("changed the oil today at 45,000 miles", {"log": "oil change", "miles": 45000.0, "amt": None, "past": "today"}),
    ("got an oil change yesterday for 80", {"log": "oil change", "miles": None, "amt": 80.0, "past": "yesterday"}),
    ("had the oil changed on the truck at 45k for $79.99", {"log": "oil change", "miles": 45000.0, "amt": 79.99, "past": None}),
    ("just got the tires rotated yesterday", {"log": "tire rotation", "miles": None, "amt": None, "past": "yesterday"}),
    ("did the brakes on dec 20", {"log": "brakes", "miles": None, "amt": None, "past": "dec 20"}),
    ("when did i last change the oil", {"last": "oil change"}),
    ("when was my last oil change", {"last": "oil change"}),
    ("when did i last get the tires rotated", {"last": "tire rotation"}),
])
def test_parse(t, want):
    assert servicelog.parse(t) == want


@pytest.mark.parametrize("t", ["change the oil", "oil change", "rotate the tires", "the oil is low", "oil change 80"])
def test_not_a_log(t):
    assert servicelog.parse(t) is None


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_chat_with_a_car(web, store):
    automotive.enroll(store, "Truck", "simulated")
    assert _say(web, "when did i last change the oil").startswith("🛢️ No oil change logged yet.")
    out = _say(web, "changed the oil today at 45,000 miles for 80")
    assert out.startswith("🛢️ Logged: oil change today at 45,000 mi. $80 saved as an expense too.")
    assert [e["what"] for e in store.expenses()] == ["oil change"]
    assert _say(web, "when did i last change the oil") == "🛢️ Last oil change: " + \
        time.strftime("%b ", time.localtime()) + str(time.localtime().tm_mday) + " (today) at 45,000 mi."


def test_undo(web, store):
    _say(web, "got an oil change yesterday for 80")
    assert _say(web, "undo") == "↩️ Took that service back off your truck's log (and its expense)."
    assert not store.services() and not store.expenses()


def test_ticks_the_matching_todo(web, store):
    tid = store.add_todo("Change the oil", time.time() + 3600)
    out = _say(web, "changed the oil today")
    assert out.startswith("🛢️ Logged: oil change today. ✅ Ticked off “Change the oil”.")
    assert store.todo(tid)["done"]
    _say(web, "undo")
    assert not store.todo(tid)["done"] and not store.services()
