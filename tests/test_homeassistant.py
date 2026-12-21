"""OMNILINK Home Assistant bridge, tested against a SIMULATED Home Assistant (no real devices)."""
import json
import os

import pytest

from bravo import homeassistant as ha
from tests.test_web import web  # noqa: F401  (reuse the live-server fixture)

TOKEN = "test-token-123"


class FakeHA:
    """A tiny in-memory Home Assistant: real state changes, bearer-token check, a dead device."""

    def __init__(self):
        self.calls = []
        self.st = {
            "light.kitchen": {"state": "off", "attributes": {"friendly_name": "Kitchen light"}},
            "lock.front_door": {"state": "locked", "attributes": {"friendly_name": "Front door"}},
            "switch.dead_plug": {"state": "off", "attributes": {"friendly_name": "Dead plug"}},
            "media_player.tv": {"state": "off", "attributes": {"friendly_name": "TV"}},
            "sensor.temp": {"state": "21", "attributes": {"friendly_name": "Temperature"}},
            "sun.sun": {"state": "above_horizon", "attributes": {}},
        }

    def __call__(self, method, url, token, body):
        self.calls.append((method, url, body))
        if token != TOKEN:
            return 401, None
        path = url.split("8123", 1)[1]
        if path == "/api/":
            return 200, {"message": "API running."}
        if path == "/api/states":
            return 200, [dict(v, entity_id=k) for k, v in self.st.items()]
        if path.startswith("/api/states/"):
            eid = path.rsplit("/", 1)[1]
            return (200, dict(self.st[eid], entity_id=eid)) if eid in self.st else (404, None)
        if path.startswith("/api/services/"):
            _, _, _, domain, service = path.split("/")
            eid = body["entity_id"]
            if eid == "switch.dead_plug":
                return 200, []  # accepted, but the device never changes (offline)
            cur = self.st[eid]["state"]
            new = {"turn_on": "on", "turn_off": "off", "lock": "locked", "unlock": "unlocked",
                   "toggle": "off" if cur == "on" else "on"}.get(service, cur)
            self.st[eid]["state"] = new
            return 200, []
        return 404, None


class KV:
    def __init__(self):
        self.d = {}

    def get_setting(self, k, default=""):
        return self.d.get(k, default)

    def set_setting(self, k, v):
        self.d[k] = v


@pytest.fixture(autouse=True)
def fresh_limit():
    ha.LIMIT.hits.clear()


# ---- address guard ----
@pytest.mark.parametrize("url,out", [
    ("homeassistant.local:8123", "http://homeassistant.local:8123"),
    ("http://192.168.1.50:8123/", "http://192.168.1.50:8123"),
    ("192.168.1.50", "http://192.168.1.50:8123"),
    # build 168: an address copied from the browser bar keeps just the address part
    ("http://192.168.1.5:8123/x?y=1", "http://192.168.1.5:8123"),
    ("http://homeassistant.local:8123/lovelace/0", "http://homeassistant.local:8123"),
    ("homeassistant.local:8123/#history", "http://homeassistant.local:8123"),
])
def test_check_url_ok(url, out):
    assert ha.check_url(url) == out


@pytest.mark.parametrize("url", ["http://8.8.8.8:8123", "https://example.com", "ftp://192.168.1.5",
                                 "http://user:pw@192.168.1.5:8123"])
def test_check_url_refused(url):
    with pytest.raises(ValueError):
        ha.check_url(url)


# ---- talking to Home Assistant ----
def test_ping_ok_and_bad_token():
    fake = FakeHA()
    assert ha.HA("192.168.1.50", TOKEN, _http=fake).ping()["ok"]
    r = ha.HA("192.168.1.50", "wrong", _http=fake).ping()
    assert not r["ok"] and "token" in r["message"]


def test_inventory_lists_controllable_and_counts_the_rest():
    inv = ha.inventory(ha.HA("192.168.1.50", TOKEN, _http=FakeHA()).states(),
                       {"light.kitchen": "control"})
    ids = [d["entity_id"] for d in inv["devices"]]
    assert "sensor.temp" not in ids and inv["other_count"] == 2       # sensor + sun counted only
    assert ids[0] == "light.kitchen"                                   # controllable ones first
    lock = next(d for d in inv["devices"] if d["entity_id"] == "lock.front_door")
    assert lock["critical"] and lock["permission"] == "read"           # default: view only


def test_run_verifies_by_reading_state_back():
    fake = FakeHA()
    r = ha.HA("192.168.1.50", TOKEN, _http=fake, _sleep=lambda s: None).run("light.kitchen", "turn_on")
    assert r["ok"] and r["verified"] and r["state"] == "on"
    assert ("POST", "http://192.168.1.50:8123/api/services/light/turn_on",
            {"entity_id": "light.kitchen"}) in fake.calls


def test_run_never_claims_success_for_an_offline_device():
    r = ha.HA("192.168.1.50", TOKEN, _http=FakeHA(), _sleep=lambda s: None).run("switch.dead_plug",
                                                                               "turn_on")
    assert not r["ok"] and not r["verified"] and "still reads 'off'" in r["message"]


def test_toggle_and_unverifiable_commands():
    h = ha.HA("192.168.1.50", TOKEN, _http=FakeHA(), _sleep=lambda s: None)
    assert h.run("light.kitchen", "toggle")["verified"]
    r = h.run("media_player.tv", "volume_up")
    assert r["ok"] and not r["verified"] and "can't be double-checked" in r["message"]


# ---- permissions ----
def test_default_is_view_only_and_control_must_be_granted():
    kv = KV()
    assert "view access" in ha.authorize(kv, "light.kitchen", "turn_on", False)
    ha.set_perm(kv, "light.kitchen", "control")
    assert ha.authorize(kv, "light.kitchen", "turn_on", False) == ""
    ha.set_perm(kv, "light.kitchen", "read")                            # revoke
    assert "view access" in ha.authorize(kv, "light.kitchen", "turn_on", False)


def test_locks_need_confirmation_every_time():
    kv = KV()
    ha.set_perm(kv, "lock.front_door", "control")
    assert ha.authorize(kv, "lock.front_door", "unlock", False) == "confirm"
    assert ha.authorize(kv, "lock.front_door", "unlock", True) == ""
    assert ha.authorize(kv, "lock.front_door", "unlock", False) == "confirm"   # asks again


def test_unsupported_service_refused():
    kv = KV()
    ha.set_perm(kv, "light.kitchen", "control")
    assert "can't do that" in ha.authorize(kv, "light.kitchen", "unlock", True)
    assert "can't do that" in ha.authorize(kv, "sensor.temp", "turn_on", True)


def test_rate_limit():
    t = [0.0]
    lim = ha.RateLimit(n=3, per=10, clock=lambda: t[0])
    assert [lim.allow() for _ in range(4)] == [True, True, True, False]
    t[0] = 11
    assert lim.allow()


def test_corrupt_permissions_read_as_view_only():
    kv = KV()
    kv.set_setting(ha.PERM_SETTING, "{nope")
    assert ha.perms(kv) == {}


# ---- the phone routes, end to end against the simulated Home Assistant ----
@pytest.fixture
def ha_env(monkeypatch):
    from bravo import vault
    fake = FakeHA()
    secrets = {}

    def set_secret(name, value):
        secrets[name] = value
        os.environ[name] = value if value else os.environ.pop(name, "") or ""
        if not value:
            os.environ.pop(name, None)
        return True

    monkeypatch.setattr(ha, "_default_http", fake)
    monkeypatch.setattr(vault, "set_secret", set_secret)
    monkeypatch.setattr(vault, "active", lambda: object())
    monkeypatch.delenv(ha.TOKEN_NAME, raising=False)
    yield fake, secrets
    os.environ.pop(ha.TOKEN_NAME, None)


def test_routes_connect_grant_control_verify_disconnect(web, store, ha_env):
    fake, secrets = ha_env
    assert web("/api/ha")["connected"] is False
    r = web("/api/ha/connect", {"url": "8.8.8.8:8123", "token": TOKEN})
    assert not r["ok"] and "home network" in r["message"]
    assert not web("/api/ha/connect", {"url": "192.168.1.50", "token": "wrong"})["ok"]
    assert web("/api/ha/connect", {"url": "192.168.1.50", "token": TOKEN})["ok"]

    # the token went to the (encrypted) vault — never into the settings table
    assert secrets[ha.TOKEN_NAME] == TOKEN
    rows = store._all("SELECT value FROM settings")
    assert all(TOKEN not in r["value"] for r in rows)

    inv = web("/api/ha")
    assert inv["connected"] and any(d["entity_id"] == "light.kitchen" for d in inv["devices"])

    r = web("/api/ha/do", {"entity_id": "light.kitchen", "service": "turn_on"})
    assert not r["ok"] and "view access" in r["message"]                 # not granted yet
    web("/api/ha/perm", {"entity_id": "light.kitchen", "level": "control"})
    r = web("/api/ha/do", {"entity_id": "light.kitchen", "service": "turn_on"})
    assert r["ok"] and r["verified"] and fake.st["light.kitchen"]["state"] == "on"

    web("/api/ha/perm", {"entity_id": "lock.front_door", "level": "control"})
    r = web("/api/ha/do", {"entity_id": "lock.front_door", "service": "unlock"})
    assert r["confirm"] and fake.st["lock.front_door"]["state"] == "locked"   # nothing happened
    r = web("/api/ha/do", {"entity_id": "lock.front_door", "service": "unlock", "confirm": True})
    assert r["verified"] and fake.st["lock.front_door"]["state"] == "unlocked"

    actions = [a["event"] for a in store.audit_log()]
    assert "ha.connect" in actions and actions.count("ha.do") >= 3

    web("/api/ha/disconnect", {"go": 1})
    assert web("/api/ha")["connected"] is False
    assert json.loads(store.get_setting(ha.PERM_SETTING)) == {}          # permissions revoked too


def test_connect_refuses_without_the_vault(web, monkeypatch):
    from bravo import vault
    monkeypatch.setattr(ha, "_default_http", FakeHA())
    monkeypatch.setattr(vault, "active", lambda: None)
    r = web("/api/ha/connect", {"url": "192.168.1.50", "token": TOKEN})
    assert not r["ok"] and "vault" in r["message"]


# Build 90: "locking"/"closing" is NOT done — a door can jam halfway
class SlowLock:
    def __init__(self, states):
        self.seq = list(states)  # what each state read returns, in order (last one repeats)

    def __call__(self, method, url, token, body):
        if method == "POST":
            return 200, []
        s = self.seq.pop(0) if len(self.seq) > 1 else self.seq[0]
        return 200, {"state": s}


def test_lock_not_done_until_locked():
    h = ha.HA("192.168.1.50", TOKEN, _http=SlowLock(["unlocked", "locking", "locking", "locked"]), _sleep=lambda s: None)
    r = h.run("lock.front_door", "lock")
    assert r["verified"] and r["state"] == "locked"


def test_jammed_door_is_not_reported_done():
    h = ha.HA("192.168.1.50", TOKEN, _http=SlowLock(["open", "closing"]), _sleep=lambda s: None)
    r = h.run("cover.garage", "close_cover")
    assert not r["ok"] and not r["verified"] and "still closing" in r["message"]


def test_bad_entity_ids_refused(store):
    h = ha.HA("192.168.1.50", TOKEN, _http=SlowLock(["on"]), _sleep=lambda s: None)
    assert "isn't a Home Assistant device" in h.run("light.../../config", "turn_on")["message"]
    assert "isn't a Home Assistant device" in ha.authorize(store, "../api/config", "turn_on", True)


def test_network_drop_after_sending_is_not_reported_as_not_sent():
    fake = FakeHA()
    sent = []

    def flaky(method, url, token, body):
        if method == "POST":
            sent.append(url)
        if sent and method == "GET":
            raise OSError("network dropped")   # the unlock went out, then the Wi-Fi blinked
        return fake(method, url, token, body)

    r = ha.HA("192.168.1.50", TOKEN, _http=flaky, _sleep=lambda s: None).run("lock.front_door", "unlock")
    assert sent and r["sent"] and not r["ok"] and not r["verified"]
    assert "It may have worked" in r["message"] and "couldn't reach" not in r["message"].lower()


def test_unreachable_before_sending_still_raises_so_nothing_is_claimed():
    def down(method, url, token, body):
        raise OSError("no route")
    with pytest.raises(OSError):
        ha.HA("192.168.1.50", TOKEN, _http=down, _sleep=lambda s: None).run("lock.front_door", "unlock")


def test_cloud_link_gets_a_clear_hint():
    with pytest.raises(ValueError) as e:
        ha.check_url("https://abc123.ui.nabu.casa/lovelace")
    assert "Nabu Casa" in str(e.value) and "homeassistant.local:8123" in str(e.value)
