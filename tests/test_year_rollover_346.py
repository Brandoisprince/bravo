"""Build 346: "remind me to call Bob on jan 3" said on Jan 4 is saved for Jan 3 NEXT year — but the reply said only
"Due Jan 3", so it looked booked for now and vanished for a year. Far-off dates now carry their year, and a date that
just passed says so (with the words to move it). Also checked: the whole date-test set passes at New Year."""
import time

import pytest

from bravo import chatfix, todochat, when

JAN4 = time.mktime((2027, 1, 4, 10, 0, 0, 0, 0, -1))
DEC29 = time.mktime((2026, 12, 29, 10, 0, 0, 0, 0, -1))


def add(store, t):
    return todochat.run(todochat.parse(chatfix.tidy(t) or t), store)


@pytest.fixture
def jan4(monkeypatch):
    monkeypatch.setattr(time, "time", lambda: JAN4)


def test_just_passed_date_says_so(store, jan4):
    r = add(store, "remind me to call bob on jan 3")
    assert "Due Jan 3, 2028 at 9:00 AM" in r and "already passed this year" in r and "“move call bob to tomorrow”" in r


def test_later_this_year_gets_year_but_no_warning(store, jan4):
    r = add(store, "remind me to renew insurance on dec 30")
    assert "Due Dec 30, 2027" in r and "already passed" not in r
    r = add(store, "remind me to file taxes on april 15")
    assert "Due Apr 15 at" in r and "already passed" not in r


def test_the_move_hint_works(store, jan4):
    add(store, "remind me to call bob on jan 3")
    r = todochat.run(todochat.parse("move call bob to tomorrow"), store)
    assert r.startswith("⏰ Moved “Call bob” — due tomorrow")


def test_late_december(store, monkeypatch):
    monkeypatch.setattr(time, "time", lambda: DEC29)
    r = add(store, "remind me to pay the crew on dec 28")
    assert "Dec 28, 2027" in r and "already passed" in r
    r = add(store, "remind me to call the bank on jan 3")
    assert "Due Sunday at" in r and "already passed" not in r and "2027" not in r  # this coming Sunday


def test_say_year_rules():
    n = JAN4
    assert when.say(time.mktime((2027, 1, 20, 9, 0, 0, 0, 0, -1)), n) == "Jan 20 at 9:00 AM"
    assert when.say(time.mktime((2027, 12, 30, 9, 0, 0, 0, 0, -1)), n) == "Dec 30, 2027 at 9:00 AM"
    assert when.say(time.mktime((2026, 12, 20, 9, 0, 0, 0, 0, -1)), n) == "Dec 20 at 9:00 AM"  # recent past
    assert when.say(time.mktime((2026, 10, 1, 9, 0, 0, 0, 0, -1)), n) == "Oct 1, 2026 at 9:00 AM"
