"""Build 345: "what's next" / "what should I do first" went to the AI, which can't see the list. Now BRAVO picks the
one most urgent to-do itself: overdue or due soonest first, else the one waiting longest."""
import time

import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401

NEXT = ["what's next", "whats next", "what should I do first", "what should I do next", "what do I do now",
        "what's my next task", "what's first on my list", "what's the plan today", "okay what's next?"]


@pytest.mark.parametrize("t", NEXT)
def test_parses(t):
    assert todochat.parse(t) == {"next": True}


@pytest.mark.parametrize("t", ["what's next on the tv", "what's next for the business", "what should I do about the leak",
                               "what's next in the show"])
def test_not_next(t):
    assert (todochat.parse(t) or {}).get("next") is None


def test_overdue_wins(web, store):
    store.add_todo("Call the inspector")
    store.add_todo("Buy drywall", due=time.time() - 86400)
    r = wait(web, web("/api/chat", {"text": "what's next"})["job"])["result"]
    assert r.startswith("👉 Next: Buy drywall — it was due") and "(1 more after that.)" in r
    assert "say “done buy drywall”" in r


def test_oldest_when_nothing_due(web, store):
    a = store.add_todo("Call the inspector")
    store.db.execute("UPDATE todos SET created=created-5000 WHERE id=?", (a,))
    store.add_todo("Order tile")
    store.add_todo("Way later", due=time.time() + 10 * 86400)  # far-off due date doesn't jump the queue
    r = wait(web, web("/api/chat", {"text": "what should I do first"})["job"])["result"]
    assert r.startswith("👉 Next: Call the inspector — it's been on your list longest.")


def test_empty(web):
    r = wait(web, web("/api/chat", {"text": "what's next"})["job"])["result"]
    assert "empty" in r


def test_done_hint_actually_works(web, store):
    store.add_todo("Call the inspector")
    r = wait(web, web("/api/chat", {"text": "what's next"})["job"])["result"]
    wait(web, web("/api/chat", {"text": "done call the inspector"})["job"])
    assert store.todos() == [] and "done call the inspector" in r
