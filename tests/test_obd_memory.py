"""Build 167: the last engine check is kept, so chat can quote coolant temp and codes with their age."""
import time

from bravo import carchat, obd
from tests.test_web import web  # noqa: F401

V = [{"id": 1, "name": "Truck"}]


def _ok(coolant=201, codes=None):
    return {"ok": True, "live": {"coolant_f": coolant, "rpm": 750}, "codes": codes or [], "message": "x"}


def test_remember_and_read_back(store):
    obd.remember(store, _ok(), now=1000.0)
    d = obd.last(store)
    assert d["at"] == 1000.0 and d["live"]["coolant_f"] == 201


def test_a_failed_check_does_not_overwrite_the_last_good_one(store):
    obd.remember(store, _ok(199), now=1000.0)
    obd.remember(store, {"ok": False, "message": "no adapter"})
    assert obd.last(store)["live"]["coolant_f"] == 199


def test_running_hot_quotes_a_recent_normal_reading(store):
    now = time.time()
    obd.remember(store, _ok(201), now=now - 20 * 60)
    out = carchat.run(carchat.parse("is the truck running hot", V), store, now=now)
    assert out.startswith("🔧 Last engine check (20 min ago): coolant 201°F — a normal range")
    assert "pull over" in out  # the safety basics are always there


def test_running_hot_flags_a_hot_reading(store):
    now = time.time()
    obd.remember(store, _ok(238), now=now - 60)
    out = carchat.run({"engine_hot": True}, store, now=now)
    assert "238°F — that's HOT" in out


def test_an_old_reading_says_its_old(store):
    now = time.time()
    obd.remember(store, _ok(205), now=now - 5 * 3600)
    out = carchat.run({"engine_hot": True}, store, now=now)
    assert "5 hours ago" in out and "run 🔧 Engine check again" in out


def test_no_reading_still_gives_the_safety_answer(store):
    out = carchat.run({"engine_hot": True}, store)
    assert out.startswith("🌡️ I can't see engine temperature")


def test_codes_question_lists_the_last_codes(store, monkeypatch):
    monkeypatch.setattr(carchat.au, "status", lambda store, vid, now=None: {
        "ok": True, "vehicle": "Truck", "readings": {"maintenance_alerts": {
            "supported": True, "permitted": True, "value": []}}})
    now = time.time()
    obd.remember(store, _ok(codes=[{"code": "P0442", "meaning": "Small EVAP leak", "pending": False}]),
                 now=now - 2 * 3600)
    out = carchat.run(carchat.parse("any codes on the truck", V), store, now=now)
    assert "Last engine check (2 hours ago) found: P0442 Small EVAP leak" in out


def test_ago_wording():
    assert obd.ago(0, 30) == "just now" and obd.ago(0, 3 * 86400) == "3 days ago" and obd.ago(0, 3600) == "1 hour ago"


def test_route_keeps_a_good_check(web, store, monkeypatch):
    monkeypatch.setattr(obd, "check", lambda host: _ok(204))
    assert web("/api/automotive/obd", {"host": "192.168.0.10"})["ok"]
    assert obd.last(store)["live"]["coolant_f"] == 204
