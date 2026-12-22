"""Build 196: an adapter that drops out part-way must NEVER produce "No trouble codes stored ✓"
(it used to: empty replies parsed as zero codes — a false all-clear, and it was saved as the last check)."""
from bravo import obd
from tests.test_obd import FakeCar


class DropsAfter(FakeCar):
    def __init__(self, n):
        super().__init__()
        self.n = n

    def sendall(self, data):
        super().sendall(data)
        self.n -= 1
        if self.n < 0:
            self.out = b""  # hung up: recv returns b""


class SilentCodes(FakeCar):
    REPLIES = {**FakeCar.REPLIES, "03": "SEARCHING...", "07": "STOPPED"}


class NoCodes(FakeCar):
    REPLIES = {**FakeCar.REPLIES, "03": "NO DATA", "07": "NO DATA"}


def run(car):
    return obd.check("192.168.0.10", _connect=lambda a, t: car)


def test_dropout_at_every_step_is_never_all_clear():
    steps = len(obd.SETUP) + len(obd.LIVE) + 2
    for n in range(steps):
        r = run(DropsAfter(n))
        assert r["ok"] is False, (n, r)
        assert "✓" not in r["message"] and "part-way" in r["message"]


def test_garbled_codes_reply_is_not_all_clear():
    r = run(SilentCodes())
    assert r["ok"] is False and "can't say it's all clear" in r["message"]


def test_real_no_data_is_all_clear():
    r = run(NoCodes())
    assert r["ok"] and r["codes"] == [] and "✓" in r["message"]


def test_full_check_still_finds_codes():
    r = run(FakeCar())
    assert r["ok"] and len(r["codes"]) >= 2


def test_failed_check_is_not_remembered(store):
    obd.remember(store, run(DropsAfter(3)))
    assert obd.last(store) is None
