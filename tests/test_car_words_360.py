"""Build 360: "oil life", "how's my oil" and "is the tailgate open?" went to the AI (which can't see the truck and
might guess). They're car readings now — only when a car is added; look-alike phrases are left alone."""
import pytest

from bravo import automotive as au, carchat
from tests.test_web import wait, web  # noqa: F401

V = [{"id": 1, "name": "Truck"}]


@pytest.mark.parametrize("t,want", [("oil life", ["maintenance_alerts", "odometer_km"]),
                                    ("how's my oil", ["maintenance_alerts", "odometer_km"]),
                                    ("is the tailgate open", ["door_states"]), ("is the trunk open?", ["door_states"]),
                                    ("did I leave the tailgate down", ["door_states"])])
def test_readings(t, want):
    assert carchat.parse(t, V)["readings"] == want


@pytest.mark.parametrize("t", ["oil life on a generator", "how is the oil price today", "the trunk of the tree is rotten",
                               "tailgate party ideas"])  # "is the battery ok": the car since 406, with a note
def test_not_the_car(t):
    assert carchat.parse(t, V) is None


def test_no_car_no_answer():
    assert carchat.parse("oil life", []) is None and carchat.parse("is the tailgate open", []) is None


def test_still_never_changes_the_car():
    assert "I don't change the car from chat" in carchat.parse("open the tailgate", V)["ask"]


def test_through_chat(web, store):
    au.enroll(store, "Truck", "simulated")
    r = wait(web, web("/api/chat", {"text": "is the tailgate open?"})["job"])["result"]
    assert "doors: all closed" in r
    r = wait(web, web("/api/chat", {"text": "oil life"})["job"])["result"]
    assert "service alerts: none" in r and "odometer" in r
