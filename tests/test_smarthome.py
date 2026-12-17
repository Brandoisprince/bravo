"""My devices: controlling the owner's OWN TV / gear through documented interfaces only.

No real network is touched: the HTTP call and the UDP socket are injected.
"""
import pytest

from bravo import smarthome
from tests.test_web import web  # noqa: F401  (reuse the live-server fixture)


class KV:  # minimal stand-in for the store's settings table
    def __init__(self):
        self.d = {}

    def get_setting(self, k, default=""):
        return self.d.get(k, default)

    def set_setting(self, k, v):
        self.d[k] = v


# ---- the "home network only" guard ----
@pytest.mark.parametrize("host", ["192.168.1.20", "10.0.0.5", "172.16.3.4", "169.254.1.1",
                                  "127.0.0.1", "livingroom-tv", "tv.local", "roku.lan"])
def test_home_addresses_allowed(host):
    assert smarthome.is_home_address(host)


@pytest.mark.parametrize("host", ["8.8.8.8", "93.184.216.34", "example.com", "evil.tv", "",
                                  "192.168.1.20/../x", "1.2.3.4:80"])
def test_public_or_odd_addresses_refused(host):
    assert not smarthome.is_home_address(host)


# ---- Wake-on-LAN ----
def test_wol_packet_is_standard_magic_packet():
    pkt = smarthome.wol_packet("AA-BB-CC-DD-EE-FF")
    assert len(pkt) == 102 and pkt[:6] == b"\xff" * 6
    assert pkt[6:] == bytes.fromhex("aabbccddeeff") * 16


def test_bad_mac_rejected():
    with pytest.raises(ValueError):
        smarthome.normalize_mac("not-a-mac")
    assert smarthome.normalize_mac("aabbccddeeff") == "aa:bb:cc:dd:ee:ff"


def test_wake_sends_broadcast_packet():
    sent = {}

    class Sock:
        def setsockopt(self, *a):
            sent["broadcast"] = True

        def sendto(self, data, addr):
            sent["data"], sent["addr"] = data, addr

        def close(self):
            sent["closed"] = True

    r = smarthome.control({"name": "Office PC", "protocol": "wol", "mac": "aa:bb:cc:dd:ee:ff"},
                          "wake", _sock=lambda: Sock())
    assert r["ok"] and sent["addr"] == ("255.255.255.255", 9) and len(sent["data"]) == 102
    assert sent["broadcast"] and sent["closed"]


# ---- Roku ECP ----
def test_roku_button_maps_to_documented_ecp_key():
    assert smarthome.roku_url("192.168.1.20", "volume_up") == \
        "http://192.168.1.20:8060/keypress/VolumeUp"
    with pytest.raises(ValueError):
        smarthome.roku_url("192.168.1.20", "format_hard_drive")


def test_roku_control_posts_and_reports():
    calls = []

    def http(method, url, timeout):
        calls.append((method, url))
        return 200, ""

    dev = {"name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"}
    r = smarthome.control(dev, "home", _http=http)
    assert r["ok"] and calls == [("POST", "http://192.168.1.20:8060/keypress/Home")]


def test_control_refuses_a_public_address_even_if_stored():
    dev = {"name": "x", "protocol": "roku", "host": "8.8.8.8"}  # e.g. a hand-edited setting
    called = []
    r = smarthome.control(dev, "home", _http=lambda *a: called.append(a) or (200, ""))
    assert not r["ok"] and not called


def test_unreachable_tv_gives_friendly_message():
    def boom(*a):
        raise OSError("no route")

    r = smarthome.control({"name": "TV", "protocol": "roku", "host": "192.168.1.20"}, "home",
                          _http=boom)
    assert not r["ok"] and "same Wi-Fi" in r["message"]


def test_roku_info_parses_device_info():
    xml = ("<device-info><friendly-device-name>Living Room</friendly-device-name>"
           "<model-name>TCL 55S</model-name><power-mode>PowerOn</power-mode></device-info>")
    info = smarthome.roku_info("192.168.1.20", _http=lambda m, u, t: (200, xml))
    assert info == {"name": "Living Room", "model": "TCL 55S", "power": "PowerOn"}


# ---- the registry ----
def test_registry_add_list_remove():
    kv = KV()
    tv = smarthome.add_device(kv, "Living room TV", "roku", host="192.168.1.20")
    pc = smarthome.add_device(kv, "Office PC", "wol", mac="AA-BB-CC-DD-EE-FF")
    assert [d["id"] for d in smarthome.list_devices(kv)] == [tv["id"], pc["id"]]
    assert smarthome.get_device(kv, pc["id"])["mac"] == "aa:bb:cc:dd:ee:ff"
    smarthome.remove_device(kv, tv["id"])
    assert [d["name"] for d in smarthome.list_devices(kv)] == ["Office PC"]


def test_registry_refuses_bad_input():
    kv = KV()
    with pytest.raises(ValueError):
        smarthome.add_device(kv, "TV", "roku", host="8.8.8.8")       # not home network
    with pytest.raises(ValueError):
        smarthome.add_device(kv, "", "roku", host="192.168.1.20")    # no name
    with pytest.raises(ValueError):
        smarthome.add_device(kv, "Thing", "telnet", host="192.168.1.20")  # unsupported
    assert smarthome.list_devices(kv) == []


def test_corrupt_registry_reads_as_empty():
    kv = KV()
    kv.set_setting("smart_devices", "{not json")
    assert smarthome.list_devices(kv) == []


# ---- the phone routes ----
def test_smart_routes(web, monkeypatch):
    r = web("/api/smart/add", {"name": "TV", "protocol": "roku", "host": "8.8.8.8"})
    assert r["ok"] is False and "home-network" in r["message"]
    r = web("/api/smart/add", {"name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"})
    assert r["ok"]
    did = r["device"]["id"]
    listed = web("/api/smart")
    assert [d["name"] for d in listed["devices"]] == ["Living room TV"] and "roku" in listed["protocols"]

    monkeypatch.setattr(smarthome, "_default_http", lambda m, u, t: (200, ""))
    r = web("/api/smart/do", {"id": did, "action": "volume_up"})
    assert r["ok"] and "volume up" in r["message"]
    assert web("/api/smart/do", {"id": 999, "action": "home"})["ok"] is False

    web("/api/smart/remove", {"id": did})
    assert web("/api/smart")["devices"] == []
