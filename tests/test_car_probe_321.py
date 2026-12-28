"""Build 321: car probe — commands said without "the truck" ("open the trunk", "roll down the windows", "defrost",
"stop charging") went to the AI, which could answer "Done!" with nothing sent. Now they get the Car-tab answer.
Also new readings: "what's the battery at", "what's up with the truck", "does the truck need anything",
"when is my next service"."""
import pytest

from bravo import automotive as au, carchat


@pytest.fixture
def V(store):
    au.enroll(store, "Truck", "simulated")
    return au.vehicles(store)


@pytest.mark.parametrize("q", ["open the trunk", "pop the trunk", "open the tailgate", "roll down the windows",
                               "flash the hazards", "defrost the truck", "defrost", "stop charging", "start charging"])
def test_commands_never_reach_the_ai(V, q):
    out = carchat.parse(q, V)["ask"]
    assert out.startswith("I don't change the car from chat") and "engine" not in out


def test_start_the_truck_still_safety(V):
    assert carchat.parse("start the truck", V)["ask"].startswith("BRAVO never starts the engine")


@pytest.mark.parametrize("q,first", [("what's the battery at", "battery_level"), ("what's up with the truck", "lock_state"),
                                     ("does the truck need anything", "maintenance_alerts"),
                                     ("when is my next service", "maintenance_alerts")])
def test_new_readings(V, q, first):
    assert carchat.parse(q, V)["readings"][0] == first


@pytest.mark.parametrize("q", ["open the garage", "lock the front door", "close the windows", "start the dishwasher",
                               "what's the battery at on my phone", "open the trunk of a 2019 f150 manually how"])
def test_not_the_car(V, q):
    assert carchat.parse(q, V) is None


def test_no_car_added_leaves_it(store):
    assert carchat.parse("open the trunk", []) is None
