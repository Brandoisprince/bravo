"""Build 310: "remind me to send invoices every monday" made a one-off to-do called "Send invoices every" — nothing
said it wouldn't come back. Now it repeats: tick it off and the next one appears (untick a mis-tap: it's taken back)."""
import time

import pytest

from bravo import chatfix, todochat as tc, when
from tests.test_web import web  # noqa: F401

NOW = time.mktime((2026, 12, 27, 14, 0, 0, 0, 0, -1))  # Sunday 2 PM


@pytest.mark.parametrize("q,rule,rest", [
    ("send invoices every monday", "weekly:0", "send invoices"), ("do payroll every friday at 3", "weekly:4", "do payroll"),
    ("pay rent on the 1st of every month", "monthly:1", "pay rent"), ("check email daily at 7", "daily", "check email"),
    ("post on facebook every weekday at noon", "weekdays", "post on facebook"), ("go over the week on fridays", "weekly:4", "go over the week"),
    ("pay the insurance every 15th", "monthly:15", "pay the insurance")])
def test_rules(q, rule, rest):
    r, left = when.repeat_from(q, NOW)
    assert r == rule and when.strip(left) == rest


@pytest.mark.parametrize("q", ["call bob tomorrow", "order 2 sheets of drywall", "check the week's schedule"])
def test_not_repeating(q):
    assert when.repeat_from(q, NOW)[0] == ""


def test_next_due():
    assert time.localtime(when.next_due("weekly:0", NOW, 9)).tm_mday == 28
    assert time.localtime(when.next_due("weekdays", time.mktime((2027, 1, 1, 10, 0, 0, 0, 0, -1)), 9)).tm_wday == 0
    feb = time.localtime(when.next_due("monthly:31", time.mktime((2027, 2, 1, 10, 0, 0, 0, 0, -1)), 9))
    assert (feb.tm_mon, feb.tm_mday) == (2, 28)  # short month → its last day


def say(store, q):
    return tc.run(tc.parse(chatfix.tidy(q) or q), store)


def test_chat_add_tick_untick(store):
    out = say(store, "remind me to send invoices every monday")
    assert out.startswith("🔁 Added “Send invoices” — every Monday at 9:00 AM.")
    t = store.todos()[0]
    assert t["repeat"] == "weekly:0" and time.localtime(t["due"]).tm_wday == 0
    store.complete_todo(t["id"])
    nxt = [x for x in store.todos() if x["text"] == "Send invoices"]
    assert len(nxt) == 1 and nxt[0]["due"] - t["due"] == pytest.approx(7 * 86400, abs=3600)
    store.complete_todo(t["id"], False)  # a mis-tap: the copy it made goes away
    assert [x["id"] for x in store.todos() if x["text"] == "Send invoices"] == [t["id"]]


def test_time_first_wording(store):
    out = say(store, "remind me every friday at 3 to do payroll")
    assert "“Do payroll” — every Friday at 3:00 PM" in out
    assert "every day at 7:00 AM" in say(store, "remind me daily at 7 to check email")


def test_one_off_unchanged(store):
    say(store, "remind me to call bob tomorrow at 3")
    assert not store.todos()[0].get("repeat")


def test_todo_tab_add_box_and_label(web, store):  # noqa: F811
    r = web("/api/todo/add", {"text": "check the truck tires every week"})
    assert r["id"] and r["message"].startswith("🔁 Added")
    rows = web("/api/todos")
    rows = rows.get("todos", rows) if isinstance(rows, dict) else rows
    assert any(x.get("repeat_label", "").startswith("every ") for x in rows)
