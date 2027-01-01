"""Build 332: money out next to money in — "how am I doing this month" / "what's my profit" / "how much did I make this
week" show what you spent and what you kept. Plus the last list caps (1000/2000) that cut off busy years."""
import pathlib
import re

import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    return wait(web, web("/api/chat", {"text": t})["job"])["result"]


@pytest.mark.parametrize("t", ["what's my profit this month", "am I making money", "did I make money this month",
                               "how much profit did I make", "how much did I clear this month", "am I losing money?"])
def test_profit_questions(t):
    assert todochat.parse(t) == {"month": "this"}


def test_month_shows_spent_and_kept(web, store):
    say(web, "billed Ace Plumbing 4500")
    say(web, "Ace Plumbing paid")
    say(web, "spent 300 on lumber")
    say(web, "paid 80 for gas")
    r = say(web, "how am I doing this month")
    assert "💵 Collected: $4,500" in r and "🛒 Spent: $380 (2 expenses)" in r and "💰 Kept: $4,120" in r
    assert "💰 Kept: $4,120" in say(web, "what's my profit")
    w = say(web, "how much did I make this week")
    assert "🛒 $380 spent, so $4,120 kept" in w


def test_more_out_than_in(web, store):
    say(web, "billed Ace Plumbing 500")
    say(web, "Ace Plumbing paid")
    say(web, "spent 900 on a new saw")
    r = say(web, "am I making money")
    assert "💰 Kept: -$400" in r and "more went out than came in" in r and "Nothing recorded yet" not in r


def test_no_payments_no_kept_line(web, store):  # build 424: not "-$900 kept" when payments just weren't logged
    say(web, "spent 900 on a new saw")
    r = say(web, "am I making money")
    assert "Spent: $900" in r and "Kept" not in r and "nothing marked paid yet" in r


def test_no_expenses_no_extra_lines(web, store):
    say(web, "billed Ace Plumbing 4500")
    say(web, "Ace Plumbing paid")
    r = say(web, "how am I doing this month")
    assert "Spent" not in r and "Kept" not in r
    assert "spent" not in say(web, "how much did I make this week")


def test_year_shows_spent(web, store):
    say(web, "billed Ace Plumbing 1000")
    say(web, "Ace Plumbing paid")
    say(web, "spent 250 on lumber")
    r = say(web, "how much did I make this year")
    assert "$250 spent ($750 kept)" in r


def test_no_small_list_caps_left():
    bad = [f"{f}:{i}" for f in pathlib.Path("bravo").rglob("*.py")
           for i, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1)
           if re.search(r"store\.(?:leads|todos)\([^)]*limit=(?:[1-4]\d{2,3}|\d{1,2})\b", line)]
    assert not bad, bad
