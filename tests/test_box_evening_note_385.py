"""Build 385: the 384 "I took 6:30 as the evening" note only showed in chat — the ✅ To-do box and the ⏰ button set
6:30 PM silently. Now both say so, with the fix for that screen (tap ⏰, type “6:30am”)."""
import time

from bravo import web as webmod
from tests.test_web import web  # noqa: F401


def test_todo_box_says_evening(web, store):
    r = web("/api/todo/add", {"text": "load the truck at 6:30"})
    t = store.todo(r["id"])
    assert time.localtime(t["due"]).tm_hour == 18
    assert "I took 6:30 as the evening. Meant the morning? Tap ⏰ and type “6:30am”." in r["message"]


def test_todo_box_quiet_when_clear(web, store):
    assert "message" not in web("/api/todo/add", {"text": "load the truck at 6:30am"})
    assert "message" not in web("/api/todo/add", {"text": "call bob at 3"})


def test_due_button_says_evening(web, store):
    tid = store.add_todo("Load the truck", None)
    r = web("/api/todo/due", {"id": tid, "when": "6:30"})
    assert r["ok"] and "as the evening" in r["message"]
    assert "as the evening" not in web("/api/todo/due", {"id": tid, "when": "tomorrow 6:30am"})["message"]
    assert "as the evening" not in web("/api/todo/due", {"id": tid, "when": "tomorrow 3pm"})["message"]


def test_page_shows_the_note():
    assert "already passed|as the evening" in webmod.PAGE
