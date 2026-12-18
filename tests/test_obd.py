"""Read-only OBD-II: decoding, refusal of anything but read requests, honest failures."""
import pytest

from bravo import obd
from tests.test_web import web  # noqa: F401


def test_live_decoding():
    assert obd.parse_live("0C", "41 0C 1A F8") == 1726          # rpm
    assert obd.parse_live("0D", "410D3C") == 37                  # 60 km/h → mph
    assert obd.parse_live("05", "41 05 7B") == 181               # 83 °C → °F
    assert obd.parse_live("2F", "41 2F 80") == 50
    assert obd.parse_live("42", "41 42 31 0A") == 12.6
    assert obd.parse_live("01", "41 01 83 07 65 04") is True     # MIL bit set
    assert obd.parse_live("0C", "NO DATA") is None


def test_dtc_decoding():
    assert obd.decode_dtc(0x01, 0x33) == "P0133"
    assert obd.decode_dtc(0xC1, 0x00) == "U0100"
    assert obd.parse_codes("43 01 33 00 00 00 00", "03") == ["P0133"]
    assert obd.parse_codes("43 03 03 00 04 20 01 71", "03") == ["P0300", "P0420", "P0171"]  # CAN count byte
    assert obd.parse_codes("43 00 00 00 00 00 00\r43 04 42 00 00 00 00", "03") == ["P0442"]
    assert obd.parse_codes("NO DATA", "03") == []


class FakeCar:
    """A fake Wi-Fi ELM327 socket that answers like a car with two codes."""
    REPLIES = {"010C": "41 0C 1A F8", "010D": "41 0D 00", "0105": "41 05 7B", "012F": "41 2F 80",
               "0142": "41 42 31 0A", "0101": "41 01 82 07 65 04", "03": "43 02 04 20 04 42",
               "07": "47 01 03 01"}

    def __init__(self):
        self.sent, self.out = [], b""

    def sendall(self, data):
        cmd = data.decode().strip()
        self.sent.append(cmd)
        self.out = (self.REPLIES.get(cmd, "OK") + "\r\r>").encode()

    def recv(self, n):
        out, self.out = self.out, b""
        return out

    def close(self):
        pass


def test_full_check_is_read_only():
    car = FakeCar()
    r = obd.check("192.168.0.10", _connect=lambda addr, t: car)
    assert r["ok"] and r["live"]["rpm"] == 1726 and r["live"]["check_engine_on"] is True
    assert [c["code"] for c in r["codes"]] == ["P0420", "P0442", "P0301"]
    assert r["codes"][1]["meaning"].startswith("Small evaporative") and r["codes"][2]["pending"]
    assert all(c in obd.ALLOWED for c in car.sent) and "04" not in car.sent


def test_clear_codes_and_anything_else_refused():
    car = FakeCar()
    elm = obd.Elm("192.168.0.10", _connect=lambda addr, t: car)
    for bad in ("04", "0902", "ATMA", "AT SP 0; 04", "01 0C"):
        with pytest.raises(obd.ObdError):
            elm.ask(bad)
    assert car.sent == []


def test_public_address_and_unreachable():
    assert "private address" in obd.check("8.8.8.8")["message"]
    def boom(addr, t):
        raise OSError("no route")
    assert "ignition ON" in obd.check("192.168.0.10", _connect=boom)["message"]


def test_car_not_answering():
    car = FakeCar()
    car.REPLIES = dict(FakeCar.REPLIES, **{"010C": "UNABLE TO CONNECT"})
    assert "Turn the ignition ON" in obd.check("192.168.0.10", _connect=lambda a, t: car)["message"]


def test_route_refuses_public_host_and_audits(web, store):
    r = web("/api/automotive/obd", {"host": "8.8.8.8"})
    assert not r["ok"] and "private address" in r["message"]
    assert any(a["event"] == "auto.obd" for a in store.audit_log())
