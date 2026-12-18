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
    assert info == {"name": "Living Room", "model": "TCL 55S", "power": "PowerOn", "serial": ""}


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


# ---- one-tap setup: finding Rokus with Roku's documented SSDP discovery ----
import socket as _socket  # noqa: E402

ROKU_A = ("HTTP/1.1 200 OK\r\nCache-Control: max-age=3600\r\nST: roku:ecp\r\n"
          "LOCATION: http://192.168.1.134:8060/\r\nUSN: uuid:roku:ecp:P0A070000007\r\n\r\n")
ROKU_B = ROKU_A.replace("192.168.1.134", "192.168.1.77")
NOT_ROKU = ("HTTP/1.1 200 OK\r\nST: urn:schemas-upnp-org:device:MediaRenderer:1\r\n"
            "LOCATION: http://192.168.1.5:49152/desc.xml\r\n\r\n")


def test_parse_ssdp_response():
    assert smarthome.parse_ssdp_response(ROKU_A) == "192.168.1.134"
    assert smarthome.parse_ssdp_response(NOT_ROKU) == ""                            # not a Roku
    assert smarthome.parse_ssdp_response(ROKU_A.replace("192.168.1.134", "8.8.8.8")) == ""  # public
    assert smarthome.parse_ssdp_response(ROKU_A.replace(":8060", ":9999")) == ""   # not ECP port
    assert smarthome.parse_ssdp_response("") == ""


class FakeNet:
    """Answers the M-SEARCH with canned replies, then times out."""

    def __init__(self, replies):
        self.replies, self.sent, self.closed = list(replies), [], False

    def setsockopt(self, *a):
        pass

    def settimeout(self, t):
        pass

    def sendto(self, data, addr):
        self.sent.append((data, addr))

    def recvfrom(self, n):
        if self.replies:
            return self.replies.pop(0).encode(), ("x", 1900)
        raise _socket.timeout()

    def close(self):
        self.closed = True


def _clock(step=0.6):
    t = [0.0]

    def tick():
        t[0] += step
        return t[0]
    return tick


def test_find_rokus_dedupes_ignores_others_and_names_them():
    net = FakeNet([ROKU_A, NOT_ROKU, ROKU_A, ROKU_B])
    xml = ("<device-info><friendly-device-name>Living Room</friendly-device-name>"
           "<model-name>TCL 55S</model-name><power-mode>PowerOn</power-mode></device-info>")

    def http(method, url, timeout):
        if "192.168.1.77" in url:
            raise OSError("no answer")          # a Roku that won't say who it is
        return 200, xml

    r = smarthome.find_rokus(_sock=lambda: net, _http=http, wait=10, _clock=_clock())
    assert r["ok"] and [x["host"] for x in r["rokus"]] == ["192.168.1.134", "192.168.1.77"]
    assert r["rokus"][0]["name"] == "Living Room" and r["rokus"][0]["power"] == "PowerOn"
    assert r["rokus"][1]["name"] == "Roku"                                         # still listed
    assert net.sent[0] == (smarthome.ROKU_SEARCH, ("239.255.255.250", 1900))
    assert b"ST: roku:ecp" in smarthome.ROKU_SEARCH and net.closed


def test_find_rokus_none_found_and_socket_failure():
    r = smarthome.find_rokus(_sock=lambda: FakeNet([]), wait=2, _clock=_clock())
    assert r == {"ok": True, "rokus": []}

    def broken():
        raise OSError("no network")
    r = smarthome.find_rokus(_sock=broken)
    assert not r["ok"] and "Couldn't search" in r["message"]


def test_find_route_marks_already_added(web, monkeypatch):
    web("/api/smart/add", {"name": "Living room TV", "protocol": "roku", "host": "192.168.1.134"})
    monkeypatch.setattr(smarthome, "find_rokus", lambda: {"ok": True, "rokus": [
        {"host": "192.168.1.134", "name": "Living Room", "model": "", "power": ""},
        {"host": "192.168.1.77", "name": "Roku", "model": "", "power": ""}]})
    r = web("/api/smart/find", {"go": 1})
    assert [x["added"] for x in r["rokus"]] == [True, False]
