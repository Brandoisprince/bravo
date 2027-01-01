"""Build 434: "put 60 in the tank" went to the AI, and "put $60 of gas in the truck" was read by the truck chat as a
fuel-level question. Both are now a gas expense; "how much gas is in the truck" still asks the truck."""
import pytest

from bravo import automotive, carchat, expenses
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,amt,yday", [("put 60 in the tank", 60, False), ("put $60 of gas in the truck", 60, False),
                                        ("filled the truck for 85", 85, False), ("60 to fill up", 60, False),
                                        ("put 60 in the truck yesterday", 60, True)])
def test_parse(t, amt, yday):
    assert expenses.parse(t) == {"log": float(amt), "what": "gas", "yesterday": yday}


def test_not_money():
    assert expenses.parse("put 20 on the tv") is None
    assert carchat.parse("how much gas is in the truck", [{"id": 1, "name": "Truck"}])["readings"] == ["fuel_level"]


def test_chat_with_a_car(web, store):
    automotive.enroll(store, "Truck", "simulated")
    r = web("/api/chat", {"text": "put $60 of gas in the truck"})
    assert r.get("handled") and "$60" in wait(web, r["job"])["result"]
    assert [(e["amount"], e["what"]) for e in store.expenses()] == [(60.0, "gas")]
