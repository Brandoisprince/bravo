"""OMNILINK AUTOMOTIVE stages A–C: registry, adapter interface, simulated car, telemetry,
permissions and the command router — all against simulated responses."""
import pytest

from bravo import automotive as au
from tests.test_web import web  # noqa: F401  (reuse the live-server fixture)


@pytest.fixture(autouse=True)
def _fresh():
    au._LIVE.clear()
    au._LAST_SENT.clear()
    yield
    au._LIVE.clear()
    au._LAST_SENT.clear()


class Clock:
    def __init__(self, t=1_000_000.0):
        self.t = t

    def __call__(self):
        return self.t


def _car(store, **perms):
    v = au.enroll(store, "Test car", "simulated")
    for k, on in perms.items():
        au.set_permission(store, v["id"], k, on)
    return v


def test_enroll_defaults_location_and_controls_off(store):
    v = _car(store)
    p = v["permissions"]
    assert p["VIEW_VEHICLE_STATUS"] and not p["VIEW_VEHICLE_LOCATION"]
    assert not any(p[k] for k in p if k.startswith("CONTROL_"))
    assert "vin" not in v
    with pytest.raises(ValueError):
        au.enroll(store, "", "simulated")
    with pytest.raises(ValueError):
        au.enroll(store, "X", "made-up-brand")


def test_base_adapter_is_honest_not_supported():
    a = au.VehicleAdapter()
    assert a.command("lock")["status"] == au.NOT_SUPPORTED
    assert a.authenticate()["status"] == au.NOT_SUPPORTED
    assert not any(a.capabilities()["commands"].values())
    with pytest.raises(au.AdapterError):
        a.read()


def test_no_movement_commands_exist():
    bad = ("drive", "move", "summon", "steer", "brake", "accelerate", "park", "start_engine")
    assert not any(b in c for c in au.COMMANDS for b in bad)


def test_status_hides_location_until_permitted(store):
    v = _car(store)
    s = au.status(store, v["id"])
    loc = s["readings"]["location"]
    assert s["ok"] and s["simulated"]
    assert loc["supported"] and not loc["permitted"] and loc["value"] is None
    au.set_permission(store, v["id"], "VIEW_VEHICLE_LOCATION", True)
    assert au.status(store, v["id"])["readings"]["location"]["value"] is not None


def test_unknown_stays_unknown_not_zero(store):
    v = _car(store)
    r = au.status(store, v["id"])["readings"]
    assert r["fuel_level"]["value"] is None and not r["fuel_level"]["supported"]
    ad = au.adapter_for(au.vehicle(store, v["id"]))
    ad.state["battery_level"] = 0  # a real zero must stay zero, and available
    b = au.status(store, v["id"])["readings"]["battery_level"]
    assert b["value"] == 0 and b["available"]


def test_stale_readings_are_flagged(store):
    v = _car(store)
    ad = au.adapter_for(au.vehicle(store, v["id"]))
    ad.clock = lambda: 1000.0
    fresh = au.status(store, v["id"], now=1000.0 + 60)["readings"]["battery_level"]
    old = au.status(store, v["id"], now=1000.0 + au.STALE_AFTER + 1)["readings"]["battery_level"]
    assert not fresh["stale"] and old["stale"] and old["at"] == 1000.0


def test_command_needs_permission_then_confirm_then_verifies(store):
    v = _car(store)
    r = au.run_command(store, v["id"], "unlock", confirm=True)
    assert not r["ok"] and "“Control locks”" in r["message"]  # the switch on screen, not the code (289)
    au.set_permission(store, v["id"], "CONTROL_SUPPORTED_LOCKS", True)
    r = au.run_command(store, v["id"], "unlock", confirm=False)
    assert r["confirm"] and "UNLOCK" in r["message"]
    assert au.adapter_for(au.vehicle(store, v["id"])).state["lock_state"] == "locked"
    r = au.run_command(store, v["id"], "unlock", confirm=True)
    assert r["ok"] and r["verified"]


def test_duplicate_command_is_not_sent_twice(store):
    v = _car(store, CONTROL_SUPPORTED_CLIMATE=True)
    clk = Clock()
    assert au.run_command(store, v["id"], "climate_on", True, clock=clk)["ok"]
    r = au.run_command(store, v["id"], "climate_on", True, clock=clk)
    assert not r["ok"] and "twice" in r["message"]
    clk.t += au.DEDUP_SECONDS + 1
    assert au.run_command(store, v["id"], "climate_on", True, clock=clk)["ok"]


def test_offline_car_reports_honestly(store):
    v = _car(store, CONTROL_SUPPORTED_LOCKS=True)
    ad = au.adapter_for(au.vehicle(store, v["id"]))
    ad.offline = True
    assert not au.status(store, v["id"])["ok"]
    r = au.run_command(store, v["id"], "lock", True)
    assert not r["ok"] and "Nothing was sent" in r["message"]


def test_car_that_ignores_command_is_not_reported_done(store):
    v = _car(store, CONTROL_SUPPORTED_CHARGING=True)
    ad = au.adapter_for(au.vehicle(store, v["id"]))
    ad.command = lambda cmd: {"ok": True, "status": "accepted"}  # accepted but nothing changes
    r = au.run_command(store, v["id"], "charge_start", True, sleep=lambda s: None)
    assert not r["ok"] and r["verified"] is False and "still reports" in r["message"]


def test_unknown_vehicle_unknown_command_and_revoke(store):
    assert not au.run_command(store, 99, "lock", True)["ok"]
    v = _car(store, CONTROL_SUPPORTED_LOCKS=True)
    assert "doesn't do that" in au.run_command(store, v["id"], "drive_forward", True)["message"]
    au.revoke(store, v["id"])
    assert au.vehicle(store, v["id"]) is None
    assert not au.run_command(store, v["id"], "lock", True)["ok"]
    with pytest.raises(ValueError):
        au.set_permission(store, v["id"], "CONTROL_SUPPORTED_LOCKS", True)


def test_unsupported_command_says_not_supported(store):
    class LockOnly(au.SimulatedCar):
        supported_commands = ("lock",)
    au.ADAPTERS["lockonly"] = lambda v: LockOnly()
    try:
        v = au.enroll(store, "Old car", "lockonly")
        au.set_permission(store, v["id"], "CONTROL_SUPPORTED_CLIMATE", True)
        r = au.run_command(store, v["id"], "climate_on", True)
        assert r["status"] == au.NOT_SUPPORTED
    finally:
        au.ADAPTERS.pop("lockonly")


def test_routes_end_to_end(web, store):
    assert web("/api/automotive/vehicles")["vehicles"] == []
    v = web("/api/automotive/enroll", {"name": "Test car", "adapter": "simulated"})["vehicle"]
    s = web("/api/automotive/status", {"id": v["id"]})
    assert s["ok"] and s["readings"]["lock_state"]["value"] == "locked"
    assert not web("/api/automotive/command", {"id": v["id"], "command": "unlock", "confirm": 1})["ok"]
    assert web("/api/automotive/permission", {"id": v["id"], "perm": "CONTROL_SUPPORTED_LOCKS", "on": 1})["ok"]
    assert web("/api/automotive/command", {"id": v["id"], "command": "unlock"})["confirm"]
    r = web("/api/automotive/command", {"id": v["id"], "command": "unlock", "confirm": 1})
    assert r["ok"] and r["verified"]
    events = [a["event"] for a in store.audit_log()]
    assert "auto.enroll" in events and "auto.command" in events and "auto.permission" in events
    assert web("/api/automotive/revoke", {"id": v["id"]})["ok"]
    assert web("/api/automotive/vehicles")["vehicles"] == []
    assert not web("/api/automotive/status", {"id": "junk"})["ok"]


def test_failed_send_can_be_retried_right_away(store):
    v = _car(store, CONTROL_SUPPORTED_LOCKS=True)
    ad = au.adapter_for(au.vehicle(store, v["id"]))
    clk = Clock()
    ad.offline = True
    assert "Nothing was sent" in au.run_command(store, v["id"], "lock", True, clock=clk)["message"]
    ad.offline = False  # car woke up: the retry must go through, not "Already sent"
    r = au.run_command(store, v["id"], "lock", True, clock=clk)
    assert r["ok"] and r["verified"]
    ad.command = lambda cmd: {"ok": False, "status": "rate limited"}
    clk.t += au.DEDUP_SECONDS + 1
    assert "refused" in au.run_command(store, v["id"], "unlock", True, clock=clk)["message"]
    assert "twice" not in au.run_command(store, v["id"], "unlock", True, clock=clk)["message"]


def test_slow_car_is_re_read_until_it_reports_done(store):
    v = _car(store, CONTROL_SUPPORTED_LOCKS=True)
    ad = au.adapter_for(au.vehicle(store, v["id"]))
    ad.state["lock_state"] = "unlocked"
    reads = []
    real_read = ad.read

    def slow_read():
        reads.append(1)
        out = real_read()
        if len(reads) < 3:
            out["lock_state"] = "unlocked"   # the car takes a few seconds to report the lock
        return out
    ad.read = slow_read
    gaps = []
    r = au.run_command(store, v["id"], "lock", True, sleep=gaps.append)
    assert r["ok"] and r["verified"] and len(reads) == 3 and gaps == [au.VERIFY_GAP] * 2


def test_drop_after_accepted_send_says_it_may_have_worked(store):
    v = _car(store, CONTROL_SUPPORTED_LOCKS=True)
    ad = au.adapter_for(au.vehicle(store, v["id"]))

    def gone():
        raise au.AdapterError("out of coverage")
    ad.read = gone
    r = au.run_command(store, v["id"], "lock", True, sleep=lambda s: None)
    assert r["sent"] and not r["ok"] and "may have worked" in r["message"]


def test_car_page_has_no_duplicate_card_race_and_locks_buttons_while_sending():
    from bravo import web as w
    assert "if(g!==carGen)return" in w.PAGE            # stale status replies are dropped
    assert "all.forEach(x=>x.disabled=true)" in w.PAGE  # one car command at a time
