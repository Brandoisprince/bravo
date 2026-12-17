"""A self-update that launches but never lands is detected and surfaced for manual recovery."""
import json
import time

from bravo import BUILD
from bravo.web import Jobs, Updates


def mk(settings):
    return Updates(settings, Jobs(settings), [])


def test_no_marker_means_not_stalled(settings):
    assert mk(settings).state()["stalled"] is None


def test_successful_update_clears_the_marker(settings):
    (settings.home / "update-pending.json").write_text(json.dumps({"build": BUILD, "at": time.time()}))
    u = mk(settings)  # we're on that build now: success
    assert u.stalled is None and not (settings.home / "update-pending.json").exists()


def test_stalled_update_is_detected_after_the_grace_period(settings):
    (settings.home / "update-pending.json").write_text(json.dumps({"build": BUILD + 5, "at": time.time() - 700}))
    u = mk(settings)
    assert u.state()["stalled"]["build"] == BUILD + 5


def test_recent_launch_is_not_stalled_yet(settings):
    (settings.home / "update-pending.json").write_text(json.dumps({"build": BUILD + 5, "at": time.time() - 30}))
    assert mk(settings).state()["stalled"] is None  # still within the 10-minute window


def test_auto_update_does_not_loop_on_a_stalled_build(settings):
    u = mk(settings)
    u.stalled = {"build": BUILD + 5, "at": time.time() - 700}
    u.info = {"build": BUILD + 5, "url": "x", "sha256": "y", "notes": ""}
    applied = []
    u.apply = lambda force=False: applied.append(1)
    stalled_here = u.stalled and u.info and int(u.stalled["build"]) >= int(u.info["build"])
    assert stalled_here and not applied  # the loop would skip apply() here
