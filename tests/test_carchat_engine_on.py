"""Build 219: "is the engine running?" — no car link reports it, so say so (never guess); overheating questions
still get the safety answer; "flash the lights" gets the honest home-device reply."""
import pytest

from bravo import automotive as au, carchat, homechat


@pytest.fixture
def cars(store):
    au.enroll(store, "Truck", "simulated")
    return au.vehicles(store)


@pytest.mark.parametrize("s", ["is the engine running", "is the truck on", "did I leave the truck running",
                               "is my car still on", "is the engine off"])
def test_engine_on_is_honest(cars, s):
    assert "I can't see whether the engine is running" in carchat.parse(s, cars)["ask"]


@pytest.mark.parametrize("s", ["is the engine running hot", "is the truck running hot", "engine is overheating"])
def test_overheating_still_safety_first(cars, s):
    assert carchat.parse(s, cars) == {"engine_hot": True}


def test_still_reads_other_things(cars):
    assert carchat.parse("is the truck locked", cars)["readings"] == ["lock_state"]


@pytest.mark.parametrize("s", ["flash the lights", "blink the porch light"])
def test_flash_lights_is_a_home_device(s):
    assert homechat.parse(s) == {"ask": "change"}
