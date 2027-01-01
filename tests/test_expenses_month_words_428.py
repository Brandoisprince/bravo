"""Build 428: "expenses for December", "December expenses", "show me December spending", "2026 expenses" went to the
AI ("what did I spend in December" already worked)."""
import time

import pytest

from bravo import expenses
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,ask", [("expenses for december", "in december"), ("december expenses", "in december"),
                                   ("show me december spending", "in december"), ("expenses for 2026", "in 2026"),
                                   ("2026 expenses", "in 2026")])
def test_parse(t, ask):
    assert expenses.parse(t) == {"ask": ask, "on": ""}


def test_not_a_period():
    assert expenses.parse("expenses for lumber") is None


def test_chat(web, store):
    store.add_expense(300, "lumber", at=time.mktime((2026, 12, 10, 12, 0, 0, 0, 0, -1)))
    for t in ["expenses for december 2026".replace(" 2026", ""), "2026 expenses"]:
        r = web("/api/chat", {"text": t})
        assert r.get("handled"), t
        assert "$300" in wait(web, r["job"])["result"]
