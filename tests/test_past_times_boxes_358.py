"""Build 358: the past-time check (357) only covered chat. The To-do tab's Add box saved "call bob last friday" as
“call bob last” due THIS Friday, and the ⏰ box set "last friday" / "yesterday 3pm" to this Friday / today."""
import urllib.error

import pytest

from bravo import web as webmod, when
from tests.test_web import web  # noqa: F401


@pytest.mark.parametrize("t", ["call bob last friday", "buy drywall yesterday at 3pm", "call bob 2 days ago"])
def test_add_box_keeps_text_and_saves_nothing(web, store, t):
    r = web("/api/todo/add", {"text": t})
    assert r["keep"] == t and "has already passed" in r["message"] and "id" not in r
    assert store.todos() == []


def test_add_box_normal(web, store):
    r = web("/api/todo/add", {"text": "ask about last night tomorrow"})
    assert r.get("id") and "keep" not in r


@pytest.mark.parametrize("w", ["yesterday", "last friday", "yesterday 3pm", "2 days ago", "last night at 9"])
def test_due_box_refuses_past(web, store, w):
    tid = store.add_todo("Call the bank")
    with pytest.raises(urllib.error.HTTPError) as e:
        web("/api/todo/due", {"id": tid, "when": w})
    assert e.value.code == 400 and store.todo(tid)["due"] is None


def test_due_box_future_ok(web, store):
    tid = store.add_todo("Call the bank")
    assert web("/api/todo/due", {"id": tid, "when": "friday"})["ok"]


def test_rule():
    assert when.past_when("call bob last friday") and when.past_when("last friday", whole=True)
    assert not when.past_when("last friday") and not when.past_when("review yesterday")
    assert not when.past_when("call bob last friday", whole=True)


def test_page_restores_box():
    assert 'if(r&&r.keep)$("todobox").value=r.keep' in webmod.PAGE
