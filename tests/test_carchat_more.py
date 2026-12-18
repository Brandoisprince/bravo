"""Build 102: car questions that used to fall through to the AI, and an honest no for remote start."""
import pytest

from bravo import carchat

V = [{"id": "v1", "name": "F-150"}]


@pytest.mark.parametrize("text,first", [
    ("where did I park my truck", "location"),
    ("where did we leave the car", "location"),
    ("is the car charged", "battery_level"),
    ("is my car fully charged", "battery_level"),
    ("is my truck ok", "lock_state"),
    ("is my car okay?", "lock_state"),
])
def test_now_understood(text, first):
    assert carchat.parse(text, V)["readings"][0] == first


@pytest.mark.parametrize("text", ["remote start my truck", "start my car", "drive my truck home"])
def test_engine_and_movement_refused_plainly(text):
    ask = carchat.parse(text, V)["ask"]
    assert "never starts the engine or moves the car" in ask


def test_lock_still_redirects_to_car_tab():
    assert "Car tab" in carchat.parse("lock my truck", V)["ask"]
