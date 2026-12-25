"""Build 271: the Car tab shows the same ⚠️ Heads up as chat (door open, low tire, low battery) at the top."""
from bravo import automotive as au, web as webmod
from tests.test_web import no_proxy, web  # noqa: F401


def test_status_carries_heads_up(web, store, monkeypatch):  # noqa: F811
    v = au.enroll(store, "Truck", "simulated")
    vid = v["id"] if isinstance(v, dict) else v
    state = dict(au.SimulatedCar().state, door_states="tailgate open", tire_pressure_kpa=[290, 290, 290, 170])
    monkeypatch.setitem(au.ADAPTERS, "simulated", lambda v: au.SimulatedCar(dict(state)))
    r = web("/api/automotive/status", {"id": vid})
    assert r["heads_up"] == ["tailgate open", "rear right tire low (25 psi)"]


def test_all_good_is_empty(web, store):  # noqa: F811
    v = au.enroll(store, "Truck", "simulated")
    assert web("/api/automotive/status", {"id": v["id"] if isinstance(v, dict) else v})["heads_up"] == []


def test_page_draws_it():
    assert "⚠️ Heads up: \"+s.heads_up.join" in webmod.PAGE
