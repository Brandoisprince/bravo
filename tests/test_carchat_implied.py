"""Build 132: clearly-car questions work without saying "my truck" (once a car is added)."""
import pytest
from bravo import carchat

V = [{"id": "v1", "name": "F-150"}]


@pytest.mark.parametrize("text,reading", [
    ("what's my tire pressure", "tire_pressure_kpa"), ("how much gas do I have", "fuel_level"),
    ("check engine light is on", "maintenance_alerts"), ("what's the odometer say", "odometer_km"),
    ("how much fuel is left", "fuel_level"), ("how full is the tank", "fuel_level"),
])
def test_implied_car_questions(text, reading):
    assert reading in carchat.parse(text, V)["readings"]


@pytest.mark.parametrize("text", [
    "what's my tire pressure",  # no car added → leave it to the AI
])
def test_no_car_added_stays_quiet(text):
    assert carchat.parse(text, []) is None


@pytest.mark.parametrize("text", [
    "how much is gas these days", "what's the price of gas", "gas prices near me",
    "how much does a gas tank cost", "pay the gas bill", "is gas cheaper on tuesday",
])
def test_not_car_readings(text):
    assert carchat.parse(text, V) is None
