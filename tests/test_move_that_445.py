"""Build 445: "that can wait till monday" / "do it tomorrow instead" right after adding a to-do went to the AI — "it"
means the to-do chat just added or moved (for 15 minutes)."""
import time

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_that_after_add(web, store):
    todochat._LAST_TODO.clear()
    _say(web, "remind me to call the supplier at 3pm")
    tid = store.todos()[0]["id"]
    out = _say(web, "that can wait till monday")
    assert out.startswith("⏰ Moved “Call the supplier” — due Monday")
    assert time.localtime(store.todo(tid)["due"]).tm_wday == 0
    assert _say(web, "undo").startswith("↩️ Put “Call the supplier” back to due ")


def test_it_after_move(web, store):
    todochat._LAST_TODO.clear()
    store.add_todo("Buy screws", time.time() + 3600)
    _say(web, "move buy screws to friday")
    assert _say(web, "do it tomorrow instead").startswith("⏰ Moved “Buy screws” — due ")  # (before 4 AM "tomorrow" reads "today")


def test_nothing_recent_goes_to_ai(web, store):
    todochat._LAST_TODO.clear()
    store.add_todo("Buy screws", time.time() + 3600)
    assert _say(web, "that can wait till monday") == "→AI"


def test_stale(web, store):
    todochat._LAST_TODO.clear()
    _say(web, "remind me to call the supplier at 3pm")
    todochat._LAST_TODO["at"] -= 16 * 60
    assert _say(web, "that can wait till monday") == "→AI"
