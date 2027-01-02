"""Build 443: "done buy screws" and "Ace Plumbing paid" couldn't be undone in chat — a wrong "paid" stayed in the
collected total. "undo" unticks it now (a repeating to-do's next copy is taken back too)."""
import time

from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    return wait(web, web("/api/chat", {"text": t})["job"])["result"]


def test_undo_done(web, store):
    tid = store.add_todo("Buy screws", time.time() + 86400)
    assert _say(web, "done buy screws").endswith("(Mis-tap? Say “undo”.)")
    assert _say(web, "undo") == "↩️ Unticked “Buy screws” — it's back on your list."
    assert not store.todo(tid)["done"]


def test_undo_paid(web, store):
    _say(web, "invoice ace plumbing 1200")
    assert _say(web, "ace plumbing paid").endswith("(Wrong? Say “undo”.)")
    assert _say(web, "undo").endswith("it's open again and out of your collected total.")
    assert "$1,200" not in _say(web, "how much did i make this month").split("\n")[1]
    assert [t for t in store.todos() if t["text"].startswith("Get paid: ace plumbing")]


def test_undo_repeating(web, store):
    store.add_todo("Take out trash", time.time() + 3600, "weekly")
    _say(web, "done take out trash")
    assert len(store.todos()) == 1  # the next week's copy
    _say(web, "undo")
    assert len(store.todos()) == 1 and not store.todos()[0]["done"]
    assert len(store.todos(include_done=True)) == 1
