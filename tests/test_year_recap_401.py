"""Build 401: on New Year's Day you'll ask about last year — "2026 recap", "how did I do last year", "year-end
summary", "what came in last year" and "how much did I spend in 2026" went to the AI, which can't see the books."""
import time

import pytest

from bravo import expenses, todochat
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,want", [("2026 recap", 2026), ("how did i do last year", "last"),
                                    ("what came in last year", "last"), ("what came in in 2026", 2026),
                                    ("last year's numbers", "last"), ("how did i do in 2026", 2026),
                                    ("this year in review", "this")])
def test_parse(t, want):
    assert todochat.parse(t) == {"year_of": want}


def test_year_end_means_last_year_early_in_the_year(monkeypatch):
    jan = time.mktime((2027, 1, 2, 10, 0, 0, 0, 0, -1))
    real = time.localtime
    monkeypatch.setattr(time, "localtime", lambda t=None: real(jan if t is None else t))
    assert todochat.parse("year end summary") == {"year_of": "last"}
    jul = time.mktime((2027, 7, 2, 10, 0, 0, 0, 0, -1))
    monkeypatch.setattr(time, "localtime", lambda t=None: real(jul if t is None else t))
    assert todochat.parse("year-end review") == {"year_of": "this"}


def test_spend_in_a_year():
    assert expenses.parse("how much did i spend in 2026") == {"ask": "in 2026", "on": ""}
    now = time.mktime((2027, 1, 2, 10, 0, 0, 0, 0, -1))
    s, e, label = expenses._range("in 2026", now)
    assert time.localtime(s)[:3] == (2026, 1, 1) and time.localtime(e)[:3] == (2027, 1, 1) and label == "in 2026"


@pytest.mark.parametrize("t", ["2026 recap", "how did i do in 2026", "how much did i spend in 2026"])
def test_chat_answers(web, store, t):
    store.add_expense(300, "lumber", time.mktime((2026, 6, 15, 10, 0, 0, 0, 0, -1)), None)
    r = web("/api/chat", {"text": t})
    assert r.get("handled")
    assert "2026" in wait(web, r["job"])["result"]
