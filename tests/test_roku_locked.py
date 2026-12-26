"""Build 197: a Roku with 'Control by mobile apps' off answers 403 — say how to fix it, not "answered 403"."""
import pytest

from bravo import commands, smarthome


@pytest.fixture
def tv(store):
    smarthome.add_device(store, "Living Room TV", "roku", "192.168.0.50", "")
    return smarthome.list_devices(store)[0]


def locked(m, u, t):
    return 403, ""


@pytest.mark.parametrize("action", ["volume_up", "power_off", "status"])
def test_locked_tv_explains_the_setting(tv, action):
    out = commands.run({"device": tv, "action": action, "repeat": 1}, _http=locked, _sleep=lambda x: None)
    assert "Control by mobile apps" in out and "Network access" in out and "✓" not in out


def test_launch_explains_too(tv):
    out = commands.run({"device": tv, "action": "launch", "app": "YouTube", "repeat": 1}, _http=locked)
    assert "Control by mobile apps" in out


def test_other_failures_unchanged(tv):
    out = commands.run({"device": tv, "action": "volume_up", "repeat": 1}, _http=lambda m, u, t: (500, ""))
    assert "had a problem of its own" in out and "500" not in out  # plain words, not a code (290)


def test_partial_repeat_says_how_many_got_through(tv):
    calls = []

    def flaky(m, u, t):
        calls.append(u)
        return (200, "") if len(calls) <= 2 else (500, "")
    out = commands.run({"device": tv, "action": "volume_up", "repeat": 5}, _http=flaky)
    assert "(2 sent before that.)" in out and "✓" not in out
