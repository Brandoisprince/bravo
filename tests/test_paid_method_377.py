"""Build 377: "Bob Smith paid 600 cash" / "…by check" / "…on Venmo" / "Bob Smith zelled me 600" went to the AI — the
payment was never logged. And "what's outstanding", "who's late", "any late payments", "total owed" missed the owed list."""
import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t", ["Bob Smith paid 600 cash", "Bob Smith paid me 600 in cash", "Bob Smith paid 600 by check",
                               "Bob Smith paid 600 on venmo", "Bob Smith zelled me 600", "Bob Smith paid 600 via e-transfer"])
def test_part_payment_with_method(t):
    assert todochat.parse(t) == {"paid": "Bob Smith", "part": 600.0}


def test_full_payment_with_method():
    assert todochat.parse("Bob Smith paid in cash") == todochat.parse("Bob Smith paid")


@pytest.mark.parametrize("t", ["what's outstanding", "who's late", "any late payments", "total owed", "any overdue invoices"])
def test_owed_list(t):
    assert todochat.parse(t) == {"owed": True}


def test_through_chat(web, store):
    for t in ["invoiced Bob Smith 1200", "Bob Smith paid 600 cash"]:
        r = web("/api/chat", {"text": t})
        out = wait(web, r["job"])["result"]
    assert out == "💵 Got it — $600 in from Bob Smith. $600 still owed; it stays on your list."
