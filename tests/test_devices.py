"""What's on my Wi-Fi? — passive, read-only neighbor-cache parsing and the /api/devices route.

These tests feed captured command output to the parser and inject a fake runner into discover(),
so nothing actually touches the network. The module only *lists* devices; it never controls them.
"""
from bravo import devices
from tests.test_web import web  # noqa: F401  (reuse the live-server fixture)

# Captured output from the three operating-system formats we support.
LINUX_IP_NEIGH = """\
192.168.1.1 dev wlan0 lladdr 3c:71:bf:aa:bb:cc REACHABLE
192.168.1.44 dev wlan0 lladdr b8:27:eb:11:22:33 STALE
192.168.1.9 dev wlan0  FAILED
"""

WINDOWS_ARP = """\
Interface: 192.168.1.5 --- 0x7
  Internet Address      Physical Address      Type
  192.168.1.1           3c-71-bf-aa-bb-cc     dynamic
  192.168.1.44          b8-27-eb-11-22-33     dynamic
  192.168.1.255         ff-ff-ff-ff-ff-ff     static
"""

MAC_ARP = """\
? (192.168.1.1) at 3c:71:bf:aa:bb:cc on en0 ifscope [ethernet]
? (192.168.1.44) at b8:27:eb:11:22:33 on en0 ifscope [ethernet]
? (192.168.1.3) at (incomplete) on en0 ifscope [ethernet]
"""


def test_parses_linux_ip_neigh():
    rows = devices.parse_neighbors(LINUX_IP_NEIGH)
    assert len(rows) == 2  # the FAILED entry has no MAC and is skipped
    macs = {r["mac"] for r in rows}
    assert "3c:71:bf:aa:bb:cc" in macs and "b8:27:eb:11:22:33" in macs


def test_parses_windows_arp_and_skips_broadcast():
    rows = devices.parse_neighbors(WINDOWS_ARP)
    assert len(rows) == 2  # the ff:ff... broadcast row is dropped
    assert all(r["mac"] != "ff:ff:ff:ff:ff:ff" for r in rows)
    assert rows[0]["mac"] == "3c:71:bf:aa:bb:cc"  # dashes normalized to colons


def test_parses_mac_arp_and_skips_incomplete():
    rows = devices.parse_neighbors(MAC_ARP)
    assert len(rows) == 2  # the (incomplete) entry has no MAC and is skipped


def test_dedupes_by_mac():
    rows = devices.parse_neighbors(LINUX_IP_NEIGH + WINDOWS_ARP)
    assert len({r["mac"] for r in rows}) == len(rows)  # no duplicate hardware IDs


def test_mac_vendor_known_and_unknown():
    assert devices.mac_vendor("b8:27:eb:11:22:33") == "Raspberry Pi"
    assert devices.mac_vendor("B8-27-EB-11-22-33") == "Raspberry Pi"  # case/dash insensitive
    assert devices.mac_vendor("00:11:22:33:44:55") == ""  # never guessed


def test_discover_sorts_by_ip_with_injected_runner():
    class R:
        stdout = LINUX_IP_NEIGH
        stderr = ""

    out = devices.discover(_run=lambda *a, **k: R())
    assert out["ok"] and out["count"] == 2
    assert [d["ip"] for d in out["devices"]] == ["192.168.1.1", "192.168.1.44"]
    assert out["devices"][1]["vendor"] == "Raspberry Pi"


def test_discover_handles_command_failure():
    def boom(*a, **k):
        raise FileNotFoundError("arp")

    out = devices.discover(_run=boom)
    assert out["ok"] is False and "network-list tool isn't available" in out["message"]  # plain words (254)


def test_devices_route(web, monkeypatch):
    class R:
        stdout = LINUX_IP_NEIGH
        stderr = ""

    monkeypatch.setattr(devices.subprocess, "run", lambda *a, **k: R())
    r = web("/api/devices", {"go": 1})
    assert r["ok"] and r["count"] == 2
    assert any(d["vendor"] == "Raspberry Pi" for d in r["devices"])
