"""Build 253: the TV drops off the Wi-Fi mid-use — plain words, no "(OSError)", no name said twice,
and "turn it off" while it's unplugged says it's already off."""
from bravo import smarthome
from tests.test_web import no_proxy, wait, web  # noqa: F401


def _dead(method, url, timeout):
    raise OSError("timed out")


def test_remote_buttons_plain_words(web, monkeypatch):  # noqa: F811
    web("/api/smart/add", {"name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"})
    monkeypatch.setattr(smarthome, "_default_http", _dead)
    dev = smarthome.list_devices(web.store)[0] if hasattr(web, "store") else None
    did = dev["id"] if dev else 1
    up = web("/api/smart/do", {"id": did, "action": "volume_up"})
    assert not up["ok"] and "Error" not in up["message"] and "isn't answering" in up["message"]
    off = web("/api/smart/do", {"id": did, "action": "power_off"})
    assert not off["ok"] and "it's already off" in off["message"] and "Error" not in off["message"]


def test_chat_says_name_once(web, monkeypatch):  # noqa: F811
    web("/api/smart/add", {"name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"})
    monkeypatch.setattr(smarthome, "_default_http", _dead)
    for q in ("pause the tv", "is the tv on?", "turn off the tv", "open youtube on the tv"):
        out = wait(web, web("/api/chat", {"text": q})["job"])["result"]
        assert "Error" not in out and out.count("Living room TV") == 1, (q, out)


def test_search_once_a_minute_not_every_tap(store, monkeypatch):
    import time as _t
    calls = []
    monkeypatch.setattr(smarthome, "_SEARCHED_LATELY", {})
    dev = {"id": 7, "name": "TV", "protocol": "roku", "host": "192.168.1.20"}
    find = lambda *a, **k: calls.append(1) or {"ok": True, "rokus": []}  # noqa: E731
    for _ in range(4):
        smarthome.ensure_reachable(store, dev, _http=_dead, _find=find)
    assert len(calls) == 1
    monkeypatch.setattr(_t, "time", lambda real=_t.time: real() + 61)
    smarthome.ensure_reachable(store, dev, _http=_dead, _find=find)
    assert len(calls) == 2
