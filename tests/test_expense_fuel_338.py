"""Build 338: "filled up the truck for 90" / "got gas for 60" weren't saved (went to the AI), and "an oil change" was
saved as "an oil change" so it didn't group with "oil change"."""
import pytest

from bravo import automotive, expenses
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,amt,what", [
    ("filled up the truck for 90", 90, "gas"), ("got gas for 60", 60, "gas"), ("gassed up for $75", 75, "gas"),
    ("filled up with diesel for 140", 140, "diesel"), ("spent 120 on an oil change", 120, "oil change"),
    ("paid 45 for a car wash", 45, "car wash"), ("the permit cost me $450", 450, "permit"),
    ("spent 300 on some lumber", 300, "lumber")])
def test_forms(t, amt, what):
    c = expenses.parse(t)
    assert c["log"] == amt and c["what"] == what


@pytest.mark.parametrize("t", ["filled up", "got gas", "filled up the tank"])
def test_no_amount_no_expense(t):
    assert expenses.parse(t) is None


def test_with_a_car_still_an_expense(web, store):
    automotive.enroll(store, "Work Truck", "simulated")
    r = wait(web, web("/api/chat", {"text": "filled up the truck for 90"})["job"])["result"]
    assert r.startswith("🧾 Saved: $90 — gas.")
    wait(web, web("/api/chat", {"text": "spent 120 on an oil change"})["job"])
    wait(web, web("/api/chat", {"text": "oil change cost 80"})["job"])
    r = wait(web, web("/api/chat", {"text": "what are my expenses"})["job"])["result"]
    assert "oil change: $200" in r and "gas: $90" in r
    assert "locked" in wait(web, web("/api/chat", {"text": "is my truck locked"})["job"])["result"]  # car still answers
