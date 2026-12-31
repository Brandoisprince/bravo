"""Build 396: "remind me every other day to stretch" made a one-off to-do called "Stretch every other day"."""
import time

import pytest

from bravo import when
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,rule", [("stretch every other day", "days:2"), ("water plants every 3 days", "days:3"),
                                    ("check traps every two days", "days:2"), ("oil the hinge every six days", "days:6"),
                                    ("call bob every day", "daily")])
def test_rules(t, rule):
    assert when.repeat_from(t)[0] == rule


def test_dates_and_labels():
    now = time.mktime((2026, 12, 31, 10, 0, 0, 0, 0, -1))
    f = when.next_due("days:2", now, 9, 0, first=True)
    assert time.localtime(f)[:3] == (2027, 1, 1)
    assert time.localtime(when.next_due("days:2", f, 9, 0))[:3] == (2027, 1, 3)
    assert time.localtime(when.next_due("days:3", f, 9, 0))[:3] == (2027, 1, 4)
    assert when.repeat_label("days:2") == "every other day" and when.repeat_label("days:3") == "every 3 days"


def test_chat(web, store):
    r = wait(web, web("/api/chat", {"text": "remind me every other day to stretch"})["job"])["result"]
    assert r.startswith("🔁 Added “Stretch” — every other day at 9:00 AM.")
    assert store.todos()[0]["repeat"] == "days:2"
