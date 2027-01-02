"""Build 461: "picked up lumber for 300", "grabbed gas for 60", "got a parking ticket for 60", "bought lunch 40",
"gas was 75 today", "lumber ran me 400" went to the AI. Money IN ("got a new job for 5000", "got a check for 900") never
becomes an expense."""
import pytest

from bravo import expenses
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,amt,what", [
    ("picked up lumber for 300", 300, "lumber"), ("grabbed gas for 60", 60, "gas"),
    ("got a parking ticket for 60", 60, "parking ticket"), ("bought lunch 40", 40, "lunch"),
    ("gas was 75 today", 75, "gas"), ("lumber ran me 400", 400, "lumber"), ("bought a drill 180 yesterday", 180, "drill")])
def test_logs(t, amt, what):
    r = expenses.parse(t)
    assert (r["log"], r["what"]) == (amt, what)


@pytest.mark.parametrize("t", ["got a new job for 5000", "got a deposit for 1000", "got paid for 500", "got a check for 900",
                               "got the contract for 20000", "got more work for 3000", "tires are 800"])
def test_money_in_is_not_an_expense(t):
    assert not (expenses.parse(t) or {}).get("log")


def test_chat(web, store):
    r = web("/api/chat", {"text": "picked up lumber for 300"})
    assert wait(web, r["job"])["result"].startswith("🧾 Saved: $300 — lumber.")
