"""Build 308: in chat, "call Bob tmrw 3pm" was saved as TODAY at 3pm (and kept "tmrw" in the text); "fri at 9"
became today 9 PM; "tomorrow @ 3" lost the 3; "on 12/30" set no date. Fixed narrowly: a short day name counts only
right before a time ("sat down" stays), and a date only after "on"/"by" ("buy 12/30 boards" stays)."""
import time

import pytest

from bravo import chatfix, todochat as tc, when


def add(store, q):
    before = {t["id"] for t in store.todos()}
    tc.run(tc.parse(chatfix.tidy(q) or q), store)
    t = next(t for t in store.todos() if t["id"] not in before)  # the list is sorted by due time
    return t["text"], t.get("due")


def day(d):
    return time.strftime("%a %H:%M", time.localtime(d)) if d else None


@pytest.mark.parametrize("q,text,want", [
    ("remind me to call Bob tmrw 3pm", "Call Bob", ("tomorrow", 15, 0)),
    ("call Bob tmrw at 3", "Call Bob", ("tomorrow", 15, 0)),
    ("remind me to call Bob 2moro", "Call Bob", ("tomorrow", 9, 0)),
    ("remind me to call Bob tomorrow @ 3", "Call Bob", ("tomorrow", 15, 0))])
def test_tomorrow_forms(store, q, text, want):
    got_text, due = add(store, q)
    assert got_text == text
    lt = time.localtime(due)
    ref = time.localtime(when.due_from("tomorrow at 9am"))  # after midnight "tomorrow" means later today — same rule
    assert (lt.tm_mday, lt.tm_hour, lt.tm_min) == (ref.tm_mday,) + tuple(want[1:])


@pytest.mark.parametrize("q,text,wday,hour", [("remind me to order drywall fri at 9", "Order drywall", 4, 9),
                                              ("remind me to pick up permit sat at 10am", "Pick up permit", 5, 10)])
def test_short_day_before_a_time(store, q, text, wday, hour):
    got_text, due = add(store, q)
    lt = time.localtime(due)
    assert got_text == text and lt.tm_wday == wday and lt.tm_hour == hour


def test_dates_after_on_or_by(store):
    got_text, due = add(store, "remind me to invoice Rivera by dec 30 at 3pm")
    lt = time.localtime(due)
    assert got_text == "Invoice Rivera" and (lt.tm_mon, lt.tm_mday, lt.tm_hour) == (12, 30, 15)
    got_text, due = add(store, "remind me to call the inspector on 12/30")
    assert got_text == "Call the inspector" and time.localtime(due).tm_mday == 30


@pytest.mark.parametrize("q,text", [("remind me to sat down with the crew", "Sat down with the crew"),
                                    ("remind me to buy 12/30 boards", "Buy 12/30 boards")])
def test_left_alone(store, q, text):
    got_text, due = add(store, q)
    assert got_text == text and not due


def test_date_rolls_to_next_year():
    now = time.mktime((2026, 12, 27, 12, 0, 0, 0, 0, -1))
    d = time.localtime(when.due_from("call bob on 1/2 at 10", now))
    assert (d.tm_year, d.tm_mon, d.tm_mday, d.tm_hour) == (2027, 1, 2, 10)
