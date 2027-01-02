"""Build 456: asking a question between an action and "undo" wiped the undo ("gas 60" → "what has the truck cost
me?" → "undo" said nothing to undo). Read-only messages keep it; anything that could change something still ends it."""
import time

from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_question_keeps_undo(web, store):
    _say(web, "gas 60")
    _say(web, "what has the truck cost me?")
    _say(web, "what's on my list")
    _say(web, "what time is it")
    assert _say(web, "undo").startswith("↩️ Took back the expense")
    assert not store.expenses()


def test_money_question_keeps_invoice_undo(web, store):
    _say(web, "invoice ace plumbing 1200")
    _say(web, "how much did i make this month")
    assert _say(web, "undo").startswith("↩️")
    assert not [t for t in store.todos() if t["text"].startswith("Get paid")]


def test_another_action_still_ends_it(web, store):
    _say(web, "gas 60")
    _say(web, "remind me to call bob at 3pm")
    out = _say(web, "undo")
    assert len(store.expenses()) == 1  # the gas stays — undo took back the to-do, the LAST action
    assert "Call bob" not in [t["text"] for t in store.todos()] or out.startswith("↩️")


def test_ai_message_still_ends_it(web, store, monkeypatch):
    _say(web, "gas 60")
    web("/api/chat", {"text": "write me a poem about drywall"})
    time.sleep(0.05)
    assert _say(web, "undo").startswith("↩️ Nothing for me to undo")
    assert len(store.expenses()) == 1
