"""Build 449: "what's my range?", "any codes?", "check codes", "is the engine hot?" went to the AI when a car is added
(only when it's said with "the truck" did they work)."""
import pytest

from bravo import automotive, carchat
from tests.test_web import wait, web  # noqa: F401

V = [{"id": 1, "name": "Truck"}]


@pytest.mark.parametrize("t,want", [("what's my range", {"readings": ["estimated_range"]}),
                                    ("how much range do i have left", {"readings": ["estimated_range"]}),
                                    ("any codes", {"readings": ["maintenance_alerts"], "codes_tip": True}),
                                    ("check codes", {"readings": ["maintenance_alerts"], "codes_tip": True}),
                                    ("is the engine hot", {"engine_hot": True})])
def test_parse(t, want):
    r = carchat.parse(t, V)
    assert {k: v for k, v in r.items() if k != "vehicle"} == want


@pytest.mark.parametrize("t", ["any codes on the new lead", "what's the range of a tesla"])
def test_left_alone(t):
    assert carchat.parse(t, V) is None


def test_no_car():
    assert carchat.parse("any codes", []) is None


def test_chat(web, store):
    automotive.enroll(store, "Truck", "simulated")
    r = web("/api/chat", {"text": "what's my range?"})
    assert r.get("handled") and "range: 250 mi" in wait(web, r["job"])["result"]
