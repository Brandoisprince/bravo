"""Build 386: "what was my biggest expense", "what did I spend the most on", "where is my money going" and
"what did I spend this week" went to the AI, which can't see BRAVO's expenses (it would guess)."""
import pytest

from bravo import expenses
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,p", [("what was my biggest expense", "this month"), ("biggest expense this month", "this month"),
                                 ("what did i spend the most on last month", "last month"),
                                 ("where is my money going?", "this month"), ("biggest purchase this year", "this year")])
def test_parse_biggest(t, p):
    assert expenses.parse(t) == {"ask": p, "on": "", "biggest": True}


def test_parse_spend_period_and_others_left_alone():
    assert expenses.parse("what did i spend this week") == {"ask": "this week", "on": ""}
    assert expenses.parse("what is the biggest house in town") is None
    assert expenses.parse("what did i spend on gas") == {"ask": "this year", "on": "gas"}


def say(web, t):
    r = web("/api/chat", {"text": t})
    assert r.get("handled"), t
    return wait(web, r["job"])["result"]


def test_through_chat(web, store):
    assert say(web, "what was my biggest expense").startswith("🧾 No expenses saved this month.")
    for t in ["spent 60 on gas", "spent 400 on lumber", "spent 70 on gas", "paid 85 for tools"]:
        say(web, t)
    r = say(web, "what was my biggest expense")
    assert r.startswith("🧾 Biggest expense this month: $400 — lumber (")
    assert "Most money overall went to" not in r  # lumber is one purchase; gas is $130 over 2 — but lumber leads
    assert "Total this month: $615 (4 expenses). Top:\n• lumber: $400\n• gas: $130\n• tools: $85" in r
    assert say(web, "what did i spend this week").startswith("🧾 $615 spent this week")
