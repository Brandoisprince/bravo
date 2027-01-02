"""Build 457: the brief, truck readings and "is the TV on?" only look — they keep the undo too (build 456)."""
from bravo import automotive, smarthome
from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_readings_keep_undo(web, store, monkeypatch):
    automotive.enroll(store, "Truck", "simulated")
    _say(web, "gas 60")
    _say(web, "what's my range?")
    _say(web, "good morning")
    assert _say(web, "undo").startswith("↩️ Took back the expense")


def test_car_command_ends_it(web, store):
    automotive.enroll(store, "Truck", "simulated")
    _say(web, "gas 60")
    _say(web, "lock the truck")  # a change (it asks for the Car tab) — not a read
    assert _say(web, "undo").startswith("↩️ Nothing for me to undo")


def test_reads_only_tv_status(store):
    from bravo import web as w
    smarthome.add_device(store, "Living Room TV", "roku", "192.168.0.50", "")
    assert w._reads_only("is the tv on", None, None, store)
    assert not w._reads_only("turn off the tv", None, None, store)
