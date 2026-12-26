"""Build 295 (found in a whole-workday run through chat): "undo" after ~25 other messages — TV, money, an AI
question — took a to-do added much earlier back off the list. Undo now only reaches the very last message."""
from bravo import smarthome
from tests.test_web import wait, web  # noqa: F401


def say(web, text):  # noqa: F811
    r = web("/api/chat", {"text": text})
    return wait(web, r["job"])["result"] if r.get("handled") else None


def test_undo_after_something_else_does_nothing(web, store, monkeypatch):  # noqa: F811
    smarthome.add_device(store, "Living Room TV", "roku", "192.168.0.50", "")
    monkeypatch.setattr(smarthome, "_default_http", lambda m, u, t: (200, ""))
    monkeypatch.setattr(smarthome, "ensure_reachable", lambda store, dev: (dev, ""), raising=False)
    say(web, "remind me to call the inspector tomorrow at 9")
    say(web, "billed Ace Plumbing 4500")
    say(web, "volume down 2")
    out = say(web, "undo")
    assert out.startswith("↩️ Nothing for me to undo"), out
    assert any("inspector" in t["text"].lower() for t in store.todos())


def test_undo_right_after_still_works(web, store):  # noqa: F811
    say(web, "remind me to buy screws tomorrow")
    assert say(web, "undo").startswith("↩️ Took")
    assert not [t for t in store.todos() if "screws" in t["text"].lower()]


def test_an_ai_question_in_between_ends_it_too(web, store):  # noqa: F811
    say(web, "remind me to buy screws tomorrow")
    web("/api/chat", {"text": "write a text to Bob saying we start monday"})  # → the AI
    assert say(web, "undo").startswith("↩️ Nothing for me to undo")
