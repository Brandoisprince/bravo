"""Build 389: "turn the TV on and open Netflix" went to the AI (two commands in one message). Now both run, one
after the other — only when BOTH halves are clear TV commands on the same TV."""
import pytest

from bravo import commands, smarthome
from tests.test_commands import TV
from tests.test_web import wait, web  # noqa: F401


def steps(t):
    r = commands.parse(t, [TV])
    return [(x["action"], x.get("app"), x["repeat"]) for x in r["steps"]] if r and r.get("action") == "steps" else r


@pytest.mark.parametrize("t,want", [
    ("turn the tv on and open netflix", [("power_on", None, 1), ("launch", "netflix", 1)]),
    ("turn on the tv then put on youtube", [("power_on", None, 1), ("launch", "youtube", 1)]),
    ("open netflix and turn it up", [("launch", "netflix", 1), ("volume_up", None, 1)]),
    ("press down 2 times then hit ok", [("down", None, 2), ("select", None, 1)])])
def test_two_steps(t, want):
    assert steps(t) == want


@pytest.mark.parametrize("t", ["turn off the tv and the lights", "turn the tv on and tell me a joke",
                               "don't turn off the tv and pause", "turn on the tv and what's on"])
def test_not_both_tv(t):
    r = commands.parse(t, [TV])
    assert not r or r.get("action") != "steps"


def test_runs_in_order_and_stops_on_failure(monkeypatch):
    pressed = []
    monkeypatch.setattr(smarthome, "control", lambda dev, a, _http=None: pressed.append(a) or {"ok": True, "message": ""})
    out = commands.run(commands.parse("press down 2 times then hit ok", [TV]))
    assert pressed == ["down", "down", "select"] and len(out.split("\n")) == 2
    pressed.clear()
    monkeypatch.setattr(smarthome, "control", lambda dev, a, _http=None: pressed.append(a) or
                        {"ok": False, "message": "Couldn't reach Living room TV — it isn't answering."})
    out = commands.run(commands.parse("mute the tv and pause", [TV]))
    assert pressed == ["mute"] and "Couldn't reach" in out  # the second step never ran


def test_chat_goes_to_the_tv(web, store):
    smarthome.add_device(store, "Living Room TV", "roku", "192.168.0.50", "")
    r = web("/api/chat", {"text": "turn the tv on and open netflix"})
    assert r.get("handled") and "Living Room TV" in wait(web, r["job"])["result"]
