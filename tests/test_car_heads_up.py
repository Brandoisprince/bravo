"""Build 270: "how's my truck?" / "any problems?" used to miss an open door, a low tire and a low battery —
now a ⚠️ Heads up line says so. "how are the tires" reaches the truck; "do I need gas" on an electric one
answers with the battery."""
import pytest

from bravo import automotive as au, carchat


@pytest.fixture
def truck(store, monkeypatch):
    au.enroll(store, "Truck", "simulated")
    state = dict(au.SimulatedCar().state, lock_state="unlocked", door_states="driver door open",
                 tire_pressure_kpa=[290, 180, 285, 290], battery_level=12, estimated_range=30)
    monkeypatch.setitem(au.ADAPTERS, "simulated", lambda v: au.SimulatedCar(dict(state)))
    return store


def ask(store, q):
    cmd = carchat.parse(q, au.vehicles(store))
    return carchat.run(cmd, store) if cmd else None


def test_overview_and_problems_warn(truck):
    for q in ("how's my truck", "any problems with the truck?"):
        out = ask(truck, q)
        assert "⚠️ Heads up: driver door open; front right tire low (26 psi); battery low (12%)." in out, out


def test_tires_reach_the_truck_and_name_the_low_one(truck):
    out = ask(truck, "how are the tires")
    assert "tires: 42, 26, 41, 42 psi" in out and "front right tire low" in out and "door" not in out


def test_gas_question_on_an_electric_truck(truck):
    assert ask(truck, "do I need gas") == "🚗 Truck (test car) — it's electric, no gas tank: battery: 12%; range: 19 mi."


def test_all_good_says_nothing_extra(store):
    au.enroll(store, "Truck", "simulated")
    assert "Heads up" not in ask(store, "how's my truck")


def test_heads_up_rules():
    ok = lambda v: {"supported": True, "permitted": True, "value": v}  # noqa: E731
    assert carchat.heads_up({"tire_pressure_kpa": ok([240, 240, 200, 240])}) == ["rear left tire low (29 psi)"]
    assert carchat.heads_up({"door_states": ok("all closed"), "fuel_level": ok(55)}) == []
    assert carchat.heads_up({"fuel_level": ok(9)}) == ["fuel low (9%)"]
    hidden = {"supported": True, "permitted": False, "value": "trunk open"}
    assert carchat.heads_up({"door_states": hidden}) == []  # not allowed → never shown
