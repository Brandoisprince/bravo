"""Build 373: "what build are you?", "are you up to date?", "check for updates" went to the AI — which can't know
BRAVO's build and could make one up. They answer from the real updater now. "morning brief" opens the brief."""
import pytest

from bravo import BUILD, morning, web as webmod
from tests.test_web import wait, web  # noqa: F401


class FakeUpdates:
    def __init__(self, **st):
        self.st, self.forced = st, None

    def state(self, force=False):
        self.forced = force
        return {"current": BUILD, "available": None, "error": "", "status": "", "feed": True, "stalled": None, **self.st}


@pytest.mark.parametrize("t", ["what build are you", "what version are you on?", "are you up to date",
                               "check for updates", "is there an update", "what's your build number"])
def test_matches(t):
    assert webmod._version_answer(t, None) == f"🔢 I'm BRAVO build {BUILD}."


def test_up_to_date_and_force():
    u = FakeUpdates()
    assert webmod._version_answer("check for updates", u).endswith("you're up to date. ✅") and u.forced is True
    webmod._version_answer("what build are you", u)
    assert u.forced is False


def test_newer_ready():
    r = webmod._version_answer("are you up to date?", FakeUpdates(available={"build": BUILD + 1}))
    assert f"Build {BUILD + 1} is ready" in r and "Update now" in r


def test_offline():
    r = webmod._version_answer("check for updates", FakeUpdates(error="the PC has no internet right now (check its Wi-Fi)"))
    assert "couldn't check" in r and "Wi-Fi" in r


def test_not_version():
    assert webmod._version_answer("what version of windows should I get", None) == ""


def test_through_chat(web):
    r = web("/api/chat", {"text": "what build are you?"})
    assert r.get("handled") and wait(web, r["job"])["result"].startswith(f"🔢 I'm BRAVO build {BUILD}.")


@pytest.mark.parametrize("t", ["morning brief", "my daily brief", "morning report"])
def test_brief_words(t):
    assert morning._ASK_BRIEF.match(t)
