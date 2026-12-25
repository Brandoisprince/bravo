"""Car questions in chat: read-only answers, permission gates, never changes the car."""
import pytest

from bravo import automotive as au, carchat
from tests.test_web import web, wait  # noqa: F401


@pytest.fixture(autouse=True)
def _fresh():
    au._LIVE.clear(); au._LAST_SENT.clear()
    yield
    au._LIVE.clear(); au._LAST_SENT.clear()


V = [{"id": 1, "name": "Test car", "adapter": "simulated"}]


@pytest.mark.parametrize("text,want", [
    ("is my car locked?", ["lock_state"]),
    ("car battery?", ["battery_level", "estimated_range"]),
    ("where's my truck", ["location"]),
    ("is test car locked", ["lock_state"]),
    ("what's the tire pressure on my car", ["tire_pressure_kpa"]),
])
def test_parse_questions(text, want):
    assert carchat.parse(text, V)["readings"] == want


@pytest.mark.parametrize("text", ["how much is a car wash", "where should i take my car for service",
                                  "my car is making a noise", "turn off the tv", "how much does my car cost to insure"])
def test_not_car_readings(text):
    assert carchat.parse(text, V) is None


@pytest.mark.parametrize("text", ["lock my car", "can you unlock the car", "start my car", "turn on the car heat"])
def test_controls_are_never_done_from_chat(text):
    assert "Car tab" in carchat.parse(text, V)["ask"]


def test_no_car_and_two_cars():
    assert "No car added" in carchat.parse("is my car locked", [])["ask"]
    two = V + [{"id": 2, "name": "Work truck", "adapter": "simulated"}]
    assert "Which car" in carchat.parse("is my car locked", two)["ask"]
    assert carchat.parse("is the work truck locked", two)["vehicle"]["id"] == 2


def test_run_answers_with_gates_units_and_staleness(store):
    v = au.enroll(store, "Test car", "simulated")
    cmd = carchat.parse("how's my car", au.vehicles(store))
    out = carchat.run(cmd, store)
    assert out.startswith("🚗 Test car (test car)") and "locks: locked" in out and "battery: 78%" in out
    assert "250 mi" in out  # 402 km shown in miles
    loc = carchat.run(carchat.parse("where's my car", au.vehicles(store)), store)
    assert "not allowed" in loc and "See location" in loc
    fuel = carchat.run(carchat.parse("how much gas in my car", au.vehicles(store)), store)
    assert "it's electric, no gas tank: battery:" in fuel  # build 270: a gas question on an EV answers with the battery
    ad = au.adapter_for(au.vehicle(store, v["id"]))
    ad.clock = lambda: 1000.0
    old = carchat.run(cmd, store, now=1000.0 + 3600)
    assert "as of 60 min ago" in old
    ad.offline = True
    assert "Couldn't reach" in carchat.run(cmd, store)


def test_chat_route_reads_without_changing(web, store):
    v = au.enroll(store, "Test car", "simulated")
    au.set_permission(store, v["id"], "CONTROL_SUPPORTED_LOCKS", True)
    r = web("/api/chat", {"text": "is my car locked?"})
    assert r.get("handled")
    r = web("/api/chat", {"text": "unlock my car"})
    assert r.get("handled")
    assert au.adapter_for(au.vehicle(store, v["id"])).state["lock_state"] == "locked"  # unchanged
    events = [a["event"] for a in store.audit_log()]
    assert events.count("chat.car") == 2
