"""Build 218: car questions said without "my truck" (oil change, mileage, warning lights, where did I park) are
read from the car; horn / headlights get the honest "not from chat" — never the AI saying it did it."""
import pytest

from bravo import automotive as au, carchat


@pytest.fixture
def cars(store):
    au.enroll(store, "Truck", "simulated")
    return au.vehicles(store)


@pytest.mark.parametrize("s,reading", [
    ("do I need an oil change", "odometer_km"), ("when is my next oil change", "maintenance_alerts"),
    ("what's the mileage", "odometer_km"), ("are my tires ok", "tire_pressure_kpa"),
    ("any warning lights", "maintenance_alerts"), ("any dashboard lights on", "maintenance_alerts"),
    ("where did I park", "location")])
def test_readings(cars, s, reading):
    assert reading in carchat.parse(s, cars)["readings"]


@pytest.mark.parametrize("s", ["honk the horn", "honk", "beep the horn", "flash the headlights"])
def test_controls_refused(cars, s):
    assert "I don't change the car from chat" in carchat.parse(s, cars)["ask"]


@pytest.mark.parametrize("s", ["how much is an oil change", "oil change cost", "where did I park the trailer",
                               "mileage on a 2015 f-150", "what's the mileage reimbursement rate",
                               "is my mileage deductible", "flash the lights"])
def test_left_alone(cars, s):
    assert carchat.parse(s, cars) is None


@pytest.mark.parametrize("s", ["do I need an oil change", "honk the horn", "what's the mileage"])
def test_no_car_no_grab(s):
    assert carchat.parse(s, []) is None


def test_oil_change_answer(cars, store):
    out = carchat.run(carchat.parse("do I need an oil change", cars), store)
    assert "service alerts:" in out and "odometer:" in out and " mi" in out
