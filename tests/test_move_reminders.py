"""Build 309: moving a reminder. "move the inspector call to dec 30 at 10" was saved for TODAY at 10 PM (silently);
"reschedule … for monday", "postpone … till tuesday", "push … back an hour", "delay … 2 days" went to the AI."""
import time

import pytest

from bravo import chatfix, todochat as tc

DUE = time.mktime((2026, 12, 28, 10, 0, 0, 0, 0, -1))  # Monday 10 AM


def move(store, q):
    store.add_todo("Call the inspector about the permit", DUE)
    cmd = tc.parse(chatfix.tidy(q) or q)
    out = tc.run(cmd, store) if cmd else ""  # not a move at all → the AI
    return out, time.localtime(store.todos()[0]["due"])


@pytest.mark.parametrize("q,mon,day,hour", [
    ("move the inspector call to dec 30 at 10", 12, 30, 10), ("move the inspector call to 12/30", 12, 30, 9),
    ("push the inspector call to fri 2pm", 1, 1, 14), ("delay the inspector call to next thursday at 1", 12, 31, 13),
    ("push the inspector call to next tuesday", 12, 29, 9), ("reschedule the inspector call for next friday 3pm", 1, 1, 15)])
def test_to_a_day(store, q, mon, day, hour, monkeypatch):
    monkeypatch.setattr(time, "time", lambda: DUE - 3600)  # build 345: pin "now" to Mon Dec 28 9 AM (was real time)
    out, d = move(store, q)
    assert out.startswith("⏰ Moved") and (d.tm_mon, d.tm_mday, d.tm_hour) == (mon, day, hour)


@pytest.mark.parametrize("q", ["reschedule the inspector call for monday", "postpone the inspector call till tuesday"])
def test_more_verbs(store, q):
    out, _ = move(store, q)
    assert out.startswith("⏰ Moved")


@pytest.mark.parametrize("q,later", [("push the inspector call back an hour", 3600), ("push the inspector call 2 hours", 7200),
                                     ("delay the inspector call 2 days", 2 * 86400)])
def test_later_than_it_was(store, q, later):
    out, d = move(store, q)
    if time.time() < DUE:
        assert time.mktime(d) == DUE + later
    assert out.startswith("⏰ Moved")


@pytest.mark.parametrize("q", ["move the inspector call to the shop", "move the inspector call to bay 3"])
def test_places_are_not_times(store, q):
    out, d = move(store, q)
    assert out == "" and time.mktime(d) == DUE
