"""Build 433: bare expense notes ("gas 60", "truck repair 1200", "$45 for tolls") went to the AI. Only a fixed list of
business words counts, so TV/room numbers are never logged as money."""
import pytest

from bravo import automotive, expenses
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,amt,what,yday", [("gas 60", 60, "gas", False), ("gas $60", 60, "gas", False),
                                             ("60 gas", 60, "gas", False), ("lumber 300", 300, "lumber", False),
                                             ("truck repair 1200", 1200, "truck repair", False),
                                             ("$45 for tolls", 45, "tolls", False), ("gas 60 yesterday", 60, "gas", True)])
def test_parse(t, amt, what, yday):
    assert expenses.parse(t) == {"log": float(amt), "what": what, "yesterday": yday}


@pytest.mark.parametrize("t", ["channel 60", "volume 20", "tv 60", "room 12", "gas 0", "gas station"])
def test_not_money(t):
    assert expenses.parse(t) is None


def test_chat_with_a_car(web, store):
    automotive.enroll(store, "Truck", "simulated")
    r = web("/api/chat", {"text": "gas 60"})
    assert r.get("handled")
    assert "$60" in wait(web, r["job"])["result"]
    assert [e["amount"] for e in store.expenses()] == [60.0]
