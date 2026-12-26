"""Build 272: the morning brief warns about the truck before you drive — door open, low tire, low battery/fuel."""
from bravo import automotive as au, morning


def test_brief_warns_and_says_it_early(store, monkeypatch):
    au.enroll(store, "Truck", "simulated")
    state = dict(au.SimulatedCar().state, tire_pressure_kpa=[290, 180, 285, 290])
    monkeypatch.setitem(au.ADAPTERS, "simulated", lambda v: au.SimulatedCar(dict(state)))
    text = morning.compose(store)
    assert "Before you drive: Truck (test car) — front right tire low (26 psi)." in text
    assert "front right tire low" in morning.spoken(text)


def test_nothing_when_fine_or_no_car(store):
    assert "Before you drive" not in morning.compose(store)
    au.enroll(store, "Truck", "simulated")
    assert "Before you drive" not in morning.compose(store)


def test_car_trouble_never_breaks_the_brief(store, monkeypatch):
    au.enroll(store, "Truck", "simulated")
    monkeypatch.setattr(au, "status", lambda *a, **k: 1 / 0)
    assert morning.car_line(store) == "" and "Question for you" in morning.compose(store)
