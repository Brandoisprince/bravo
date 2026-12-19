"""Build 110: chat power on/off is read back from the TV before BRAVO says it worked."""
from tests.test_web import web  # noqa: F401,E402
from bravo import commands

DEV = {"id": "d1", "protocol": "roku", "name": "Living Room TV", "host": "192.168.0.50"}


def tv(power_after, report=True, dead_reads=0):
    state = {"power": "PowerOn", "reads": 0}

    def http(method, url, timeout):
        if method == "POST":
            state["power"] = power_after
            return 200, b""
        state["reads"] += 1
        if state["reads"] <= dead_reads:
            raise OSError("going to standby")
        tag = f"<power-mode>{state['power']}</power-mode>" if report else ""
        return 200, f"<device-info><model-name>Roku TV</model-name>{tag}</device-info>".encode()
    return http


def run(action, http):
    return commands.run({"device": DEV, "action": action, "repeat": 1}, _http=http, _sleep=lambda s: None)


def test_verified_off():
    assert "turned off. ✓ (checked)" in run("power_off", tv("DisplayOff"))


def test_verified_off_even_if_tv_blinks_out_for_a_moment():
    assert "(checked)" in run("power_off", tv("DisplayOff", dead_reads=2))


def test_still_on_is_reported_not_claimed():
    out = run("power_off", tv("PowerOn"))
    assert "still reports on" in out and "✓" not in out


def test_no_power_report_means_cannot_confirm():
    out = run("power_on", tv("PowerOn", report=False))
    assert "can't confirm" in out and "✓" not in out


def test_phone_remote_power_is_checked_and_bad_ids_are_400(web, monkeypatch):
    import urllib.error

    import pytest

    from bravo import smarthome
    did = web("/api/smart/add", {"name": "Den TV", "protocol": "roku", "host": "192.168.1.21"})["device"]["id"]
    monkeypatch.setattr(smarthome, "ensure_reachable", lambda store, dev, *a, **k: (dev, ""))
    real = smarthome.check_power
    monkeypatch.setattr(smarthome, "check_power",
                        lambda host, want_on, **k: real(host, want_on, _sleep=lambda s: None, **k))
    monkeypatch.setattr(smarthome, "_default_http", tv("DisplayOff"))
    r = web("/api/smart/do", {"id": did, "action": "power_off"})
    assert r["ok"] and r["verified"] and "off (checked)" in r["message"]
    monkeypatch.setattr(smarthome, "_default_http", tv("PowerOn"))
    r = web("/api/smart/do", {"id": did, "action": "power_off"})
    assert not r["ok"] and "still reports on" in r["message"]
    for path in ("/api/smart/do", "/api/smart/remove", "/api/smart/check"):
        with pytest.raises(urllib.error.HTTPError) as e:
            web(path, {"id": "abc", "action": "home"})
        assert e.value.code == 400
