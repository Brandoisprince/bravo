"""Build 156: to-dos with a due time — parsed from plain words, shown when due, in the morning brief."""
import os
import time

import pytest

from bravo import morning, todochat, when
from bravo import web as w
from tests.test_web import web  # noqa: F401


@pytest.fixture(autouse=True)
def fixed_tz(monkeypatch):
    monkeypatch.setenv("TZ", "America/New_York")
    time.tzset()
    yield
    monkeypatch.delenv("TZ", raising=False)
    time.tzset()


def _mon_1030():
    return time.mktime((2026, 12, 21, 10, 30, 0, 0, 0, -1))  # a Monday


@pytest.mark.parametrize("text,said", [
    ("call Ace tomorrow at 3pm", "tomorrow at 3:00 PM"), ("call Ace at 3", "today at 3:00 PM"),
    ("call bank in 2 hours", "today at 12:30 PM"), ("order shingles on Friday", "Friday at 9:00 AM"),
    ("pay invoice next week", "Dec 28 at 9:00 AM"), ("email Bob tonight", "today at 8:00 PM"),
    ("send the quote today", "today at 5:00 PM"), ("at 9am", "tomorrow at 9:00 AM"),
    ("by noon", "today at 12:00 PM"), ("call 555-123-4567 at 3:30 pm", "today at 3:30 PM"),
    ("at 10:15 tomorrow", "tomorrow at 10:15 AM"), ("in an hour", "today at 11:30 AM"),
    ("call Joe at 4 tomorrow", "tomorrow at 4:00 PM"), ("meet the crew at 7 on friday", "Friday at 7:00 AM"),
])
def test_due_from(text, said):
    now = _mon_1030()
    assert when.say(when.due_from(text, now), now) == said


@pytest.mark.parametrize("text", ["later", "soon", "buy 2x4s", "at 25", "call ace at 13pm", "order 3 sheets",
                                  "check siding at 2 houses", "around 3 sheets of drywall"])
def test_no_clear_time(text):
    assert when.due_from(text, _mon_1030()) is None


def test_chat_add_sets_due_and_is_honest(store):
    out = todochat.run(todochat.parse("remind me to call Ace in 1 hour"), store)
    t = store.todos()[0]
    assert t["due"] and abs(t["due"] - time.time() - 3600) < 60
    assert "⏰ Due today" in out or "⏰ Due tomorrow" in out
    assert "won't buzz" in out


def test_due_shows_in_state_and_todos(web, store):  # noqa: F811
    tid = store.add_todo("Call the inspector", due=time.time() - 60)
    store.add_todo("Later thing", due=time.time() + 86400)
    st = web("/api/state")
    assert [d["text"] for d in st["due"]] == ["Call the inspector"] and st["due"][0]["due_now"]
    todos = {t["text"]: t for t in web("/api/todos")["todos"]}
    assert todos["Later thing"]["due_label"].startswith(("tomorrow", "today")) and not todos["Later thing"]["due_now"]
    web("/api/todo/done", {"id": tid, "done": True})
    assert web("/api/state")["due"] == []


def test_morning_brief_lists_due_today(store):
    now = _mon_1030()
    store.add_todo("Call the inspector", due=now + 3 * 3600)
    store.add_todo("Next week thing", due=now + 7 * 86400)
    text = morning.compose(store, now=now)
    assert "Due today: Call the inspector (1:30 PM)." in text and "Next week thing" not in text


def test_old_database_gets_due_column(tmp_path):
    import sqlite3
    from bravo.store import Store
    db = tmp_path / "old.db"
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE todos (id INTEGER PRIMARY KEY, text TEXT NOT NULL, done INTEGER NOT NULL DEFAULT 0, "
              "created REAL NOT NULL, done_at REAL)")
    c.execute("INSERT INTO todos(text, created) VALUES ('old', 1)")
    c.commit(); c.close()
    s = Store(db)
    assert s.todos()[0]["due"] is None and s.due_todos() == []


def test_page_has_due_banner():
    assert 'id="duebar"' in w.PAGE and "renderDue(s.due||[])" in w.PAGE


@pytest.mark.parametrize("text,clean", [
    ("Call Ace tomorrow at 3pm", "Call Ace"), ("Call bank in 2 hours", "Call bank"),
    ("Order shingles on Friday", "Order shingles"), ("Email Bob tonight", "Email Bob"),
    ("Call 555-123-4567 at 3:30 pm", "Call 555-123-4567"), ("Meet the crew at 7 on friday", "Meet the crew"),
    ("Check siding at 2 houses tomorrow", "Check siding at 2 houses"),
    ("Call Joe at 4 tomorrow and bring the ladder", "Call Joe and bring the ladder"),
    ("Pick up the Monday order tomorrow", "Pick up the Monday order"), ("Tomorrow", "Tomorrow"),
])
def test_strip_time_words(text, clean):
    assert when.strip(text) == clean


def test_weekday_inside_a_name_is_not_a_due_day():
    assert when.due_from("pick up the monday order", _mon_1030()) is None
    assert when.due_from("inspect roof friday", _mon_1030()) is not None


def test_saved_text_has_no_stale_time_words(store, monkeypatch):
    noon = time.mktime((2026, 12, 23, 12, 0, 0, 0, 0, -1))  # pinned: after midnight "tomorrow" means today
    monkeypatch.setattr(time, "time", lambda: noon)
    out = todochat.run(todochat.parse("remind me to call Ace tomorrow at 3pm"), store)
    t = store.todos()[0]
    assert t["text"] == "Call Ace" and t["due"] and "“Call Ace”" in out and "tomorrow at 3:00 PM" in out


@pytest.mark.parametrize("text,said", [("tomorrow 3pm", "tomorrow at 3:00 PM"), ("3:30 pm", "today at 3:30 PM"),
                                       ("friday 10am", "Friday at 10:00 AM")])
def test_bare_times(text, said):
    now = _mon_1030()
    assert when.say(when.due_from(text, now), now) == said


def test_set_snooze_clear_due_over_api(web, store):  # noqa: F811
    tid = store.add_todo("Call the inspector", due=time.time() - 60)
    r = web("/api/todo/due", {"id": tid, "when": "in 1 hour"})
    assert r["ok"] and r["message"].startswith("⏰ Due ") and web("/api/state")["due"] == []  # snoozed off the bar
    assert abs(store.todo(tid)["due"] - time.time() - 3600) < 60
    assert web("/api/todo/due", {"id": tid, "when": "tomorrow 3pm"})["ok"]
    assert web("/api/todo/due", {"id": tid, "when": ""})["ok"] and store.todo(tid)["due"] is None


def test_unreadable_due_time_is_refused(web, store):  # noqa: F811
    tid = store.add_todo("x")
    import urllib.error
    try:
        r = web("/api/todo/due", {"id": tid, "when": "whenever"})
    except urllib.error.HTTPError as e:
        assert e.code == 400
    else:
        assert r["ok"] is False
    assert store.todo(tid)["due"] is None


def test_page_has_snooze_and_due_button():
    assert "Snooze 1 hr" in w.PAGE and '"/api/todo/due"' in w.PAGE and "Set a due time" in w.PAGE


def test_bare_time_words_leave_the_todo_text():
    assert when.strip("call joe friday 10am").strip() == "call joe"
    assert "3pm order" in when.strip("pick up 3pm order")  # mid-sentence it's part of the name
