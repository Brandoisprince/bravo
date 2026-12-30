"""Build 347: the "that date already passed" warning (346) also on moving a reminder, the To-do tab's Add box and its
due-time box — those quietly set "dec 28" (typed on Dec 29) for next December."""
import time

import pytest

from bravo import chatfix, todochat, web as webmod, when
from tests.test_web import web  # noqa: F401

DEC29 = time.mktime((2026, 12, 29, 10, 0, 0, 0, 0, -1))


@pytest.fixture
def dec29(monkeypatch):
    monkeypatch.setattr(time, "time", lambda: DEC29)


def test_move(store, dec29):
    store.add_todo("Call the bank")
    r = todochat.run(todochat.parse(chatfix.tidy("move call the bank to dec 28") or ""), store)
    assert "Dec 28, 2027" in r and "already passed this year" in r
    r = todochat.run(todochat.parse("reschedule call the bank for dec 30"), store)
    assert "tomorrow" in r and "already passed" not in r


def test_todo_tab_add_and_due(web, store, dec29):
    r = web("/api/todo/add", {"text": "call the bank dec 28"})
    assert "already passed this year" in r["message"] and "Dec 28, 2027" in r["message"]
    assert "message" not in web("/api/todo/add", {"text": "order tile friday"})
    r = web("/api/todo/due", {"id": r["id"], "when": "12/27"})
    assert r["ok"] and r["message"].endswith("already passed this year.")


def test_rolled_rules():
    assert when.rolled(time.mktime((2027, 12, 28, 9, 0, 0, 0, 0, -1)), DEC29)
    assert not when.rolled(time.mktime((2027, 6, 1, 9, 0, 0, 0, 0, -1)), DEC29)
    assert not when.rolled(time.mktime((2026, 12, 30, 9, 0, 0, 0, 0, -1)), DEC29)


def test_page_shows_it():
    assert 'if(r&&r.message)toast(r.message)' in webmod.PAGE and "/already passed|as the evening/.test(y.message" in webmod.PAGE


TUE = time.mktime((2026, 12, 22, 10, 0, 0, 0, 0, -1))  # Tue Dec 22 10 AM


@pytest.mark.parametrize("t,want", [
    ("call the bank dec 28", (12, 28, 9)), ("call the bank 12/28", (12, 28, 9)), ("pay rent jan 1st", (1, 1, 9)),
    ("pay rent jan 1st at 3pm", (1, 1, 15)), ("call the bank 12/28 at 2pm", (12, 28, 14)),
    ("call the inspector on 12/30", (12, 30, 9)), ("pay on 1/15 the supplier", (1, 15, 9))])
def test_dates_without_on(t, want):
    d = time.localtime(when.due_from(t, TUE))
    assert (d.tm_mon, d.tm_mday, d.tm_hour) == want, t


@pytest.mark.parametrize("t", ["buy 2/4 sheets of ply", "cut 3/4 inch ply for the deck", "call Jan about the deck"])
def test_not_dates(t):
    assert when.due_from(t, TUE) is None, t


def test_text_comes_out_clean():
    assert when.strip("Call the bank dec 28") == "Call the bank"
    assert when.strip("Pay rent jan 1st at 3pm") == "Pay rent"
    assert when.strip("Buy 2/4 sheets of ply") == "Buy 2/4 sheets of ply"
