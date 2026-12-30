"""Build 359: "move call the bank to last friday" moved it to THIS Friday, "…for yesterday at 3pm" to today, and
"…to yesterday" got a blank reply. A move into the past now leaves the reminder alone and says how to move it."""
import time

import pytest

from bravo import chatfix, todochat


def run(store, t):
    c = todochat.parse(chatfix.tidy(t) or t)
    return todochat.run(c, store) if c else ""


@pytest.mark.parametrize("w", ["last friday", "yesterday", "yesterday at 3pm", "2 days ago"])
def test_move_into_past_leaves_it(store, w):
    due = time.time() + 5 * 86400
    tid = store.add_todo("Call the bank", due)
    r = run(store, f"move call the bank to {w}")
    assert "has already passed, so I left “Call the bank” as it was, still due" in r
    assert "“move call the bank to tomorrow”" in r and store.todo(tid)["due"] == due


def test_hint_works_and_future_still_moves(store, monkeypatch):
    # pinned to a Wednesday midday: just after midnight "tomorrow" deliberately means the coming morning
    noon = time.mktime((2026, 12, 30, 12, 0, 0, 0, 0, -1))
    monkeypatch.setattr(time, "time", lambda: noon)
    tid = store.add_todo("Call the bank")
    assert "as it was." in run(store, "push call the bank to yesterday")  # no due time to mention
    assert run(store, "move call the bank to tomorrow").startswith("⏰ Moved “Call the bank” — due tomorrow")
    assert run(store, "move call the bank to friday").startswith("⏰ Moved “Call the bank” — due ")
    assert store.todo(tid)["due"]
