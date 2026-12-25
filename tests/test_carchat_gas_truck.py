"""Build 236: gas-truck questions ("do I need gas", "how far can I go on this tank"), "any problems with the
truck", "why is my check engine light on", and an overview that skips what the car can't report."""
import pytest

from bravo import automotive as au
from bravo import carchat

V = [{"id": 1, "name": "Truck", "adapter": "simulated"}]


@pytest.mark.parametrize("s,want", [("do I need gas", ["fuel_level"]),
                                    ("how far can I go on this tank", ["estimated_range", "fuel_level"]),
                                    ("any problems with the truck", ["maintenance_alerts"]),
                                    ("why is my check engine light on", ["maintenance_alerts"])])
def test_parse(s, want):
    c = carchat.parse(s, V)
    assert c["readings"] == want
    if "check engine" in s:
        assert c["codes_tip"]


@pytest.mark.parametrize("s", ["why should I buy a truck", "why is my check engine light on and what does P0420 mean"])
def test_left_for_ai(s):
    assert carchat.parse(s, V) is None


def test_overview_skips_unsupported(store):
    au.enroll(store, "Truck", "simulated")
    out = carchat.run(carchat.parse("is my truck ok", au.vehicles(store)), store)
    assert "not available" not in out and "not allowed" not in out
    assert "locks: locked" in out and "service alerts:" in out
    assert "it's electric, no gas tank" in carchat.run(carchat.parse("do I need gas", au.vehicles(store)), store)
