"""Build 406: with a car added, "is the battery ok?" and "is it safe to drive?" went to the AI, which can't see the
car (it could say "yes, it's fine"). Now: the readings, and for "safe to drive" never a yes — what the car reports
plus what to watch for. "Am I safe to drive" is about the person: still the AI."""
import pytest

from bravo import automotive as au, carchat
from tests.test_web import wait, web  # noqa: F401

V = [{"id": 1, "name": "Truck"}]


@pytest.mark.parametrize("t", ["is the battery ok", "is my battery low"])
def test_battery(t):
    r = carchat.parse(t, V)
    assert r["readings"] == ["battery_level", "estimated_range"] and r["which_battery"]


@pytest.mark.parametrize("t", ["is it safe to drive", "is the truck safe to drive", "is it ok to drive"])
def test_safe(t):
    assert carchat.parse(t, V)["safety"]


@pytest.mark.parametrize("t", ["am i safe to drive", "is it safe to drive in snow", "is my phone battery ok",
                               "can i drive it"])
def test_left_to_the_ai(t):
    assert carchat.parse(t, V) is None


def test_no_car_no_battery_answer():
    assert carchat.parse("is the battery ok", []) is None


def test_chat(web, store):
    au.enroll(store, "Truck", "simulated")
    say = lambda t: wait(web, web("/api/chat", {"text": t})["job"])["result"]  # noqa: E731
    r = say("is the battery ok")
    assert "battery: 78%" in r and "can't see your phone's" in r
    r = say("is it safe to drive")
    assert "what it reports:" in r and "can't tell you it's safe" in r and "get it checked" in r
