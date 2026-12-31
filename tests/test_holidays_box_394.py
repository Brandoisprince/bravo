"""Build 394: build 393's holidays didn't reach the ⏰ box ("Christmas Eve" → "couldn't read that time") or
"move order turkey to Thanksgiving" (→ the AI), and the ⏰ box said a holiday "already passed this year"."""
import time

import pytest

from bravo import todochat, when
from tests.test_web import wait, web  # noqa: F401

NYE = time.mktime((2026, 12, 31, 1, 0, 0, 0, 0, -1))


@pytest.mark.parametrize("w,want", [("christmas eve", "2027-12-24 09:00"), ("thanksgiving", "2027-11-25 09:00"),
                                    ("easter", "2027-03-28 09:00"), ("christmas eve 6pm", "2027-12-24 18:00"),
                                    ("new year's day 3pm", "2027-01-01 15:00")])
def test_box(w, want):
    assert time.strftime("%Y-%m-%d %H:%M", time.localtime(when.due_from_box(w, NYE))) == want


@pytest.mark.parametrize("t", ["christmas lights", "halloween party"])
def test_names_still_not_dates(t):
    assert when.due_from(t, NYE) is None


def test_move_parses():
    assert todochat.parse("move order turkey to thanksgiving")["when"] == "thanksgiving"


def test_box_no_passed_note_and_chat_move(web, store):
    tid = store.add_todo("Order turkey", None)
    r = web("/api/todo/due", {"id": tid, "when": "thanksgiving"})
    assert r["ok"] and "already passed" not in r["message"]
    r = wait(web, web("/api/chat", {"text": "move order turkey to christmas eve"})["job"])["result"]
    assert "Dec 24" in r and "already passed" not in r
