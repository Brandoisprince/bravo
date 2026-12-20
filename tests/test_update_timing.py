"""Build 147: auto-update never restarts BRAVO while the owner is using it on the phone."""
import time

from bravo import BUILD, updater
from bravo import web as w
from tests.test_update import feed  # noqa: F401
from tests.test_update_safety import FakeJobs


def _u(settings, feed_url, monkeypatch, launched):  # noqa: F811
    monkeypatch.setenv("BRAVO_UPDATE_URL", feed_url)
    monkeypatch.setattr(updater, "launch_installer", lambda p, s: launched.append(p))
    return w.Updates(settings, FakeJobs(), [])


def test_waits_while_phone_in_use(settings, feed, monkeypatch):  # noqa: F811
    launched = []
    u = _u(settings, feed(BUILD + 1), monkeypatch, launched)
    monkeypatch.setitem(w.REACH, "visit", {"at": time.time() - 30, "ok": True})
    assert u.auto_tick(every_seconds=21600) == u.RETRY_SECS and not launched


def test_updates_when_phone_idle(settings, feed, monkeypatch):  # noqa: F811
    launched = []
    u = _u(settings, feed(BUILD + 1), monkeypatch, launched)
    monkeypatch.setitem(w.REACH, "visit", {"at": time.time() - 3600, "ok": True})
    assert u.auto_tick(every_seconds=21600) == 21600 and launched


def test_wrong_key_visit_does_not_block(settings, feed, monkeypatch):  # noqa: F811
    launched = []
    u = _u(settings, feed(BUILD + 1), monkeypatch, launched)
    monkeypatch.setitem(w.REACH, "visit", {"at": time.time(), "ok": False})  # not the owner
    u.auto_tick()
    assert launched


def test_nothing_new_waits_full_interval(settings, feed, monkeypatch):  # noqa: F811
    launched = []
    u = _u(settings, feed(BUILD), monkeypatch, launched)
    assert u.auto_tick(every_seconds=21600) == 21600 and not launched
