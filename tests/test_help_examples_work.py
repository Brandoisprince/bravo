"""Build 182: every example in "what can I say without a brain?" really works — end to end through the server,
with no AI involved. If someone edits the help list, this test makes them prove the new example too."""
import re

import pytest

from bravo import automotive as au, clock, smarthome
from tests.test_web import wait, web  # noqa: F401

EXAMPLES = re.findall(r"“([^”]+)”", clock.HELP_TEXT)


def test_help_has_examples():
    assert len(EXAMPLES) >= 15


@pytest.fixture
def ready(web, store, monkeypatch):  # noqa: F811
    """A home with a TV, a test car and a lead, so every example has something to act on."""
    store.add_lead("Ace Plumbing")
    store.add_todo("Call the supplier")
    store.add_todo("Get paid: Ace Plumbing $4,500 (invoiced Dec 30)")  # build 400: won't pay / write off
    import time as _t
    store.add_todo("Send invoices", _t.time() + 86400, "weekly:0")  # build 400: change the invoices reminder
    v = au.enroll(store, "Truck", "simulated")
    smarthome.add_device(store, "Living Room TV", "roku", "192.168.0.50", "")
    def roku(method, url, timeout):  # a real Roku answers each question with its own small XML page
        if url.endswith("/query/device-info"):
            return 200, "<device-info><power-mode>PowerOn</power-mode></device-info>"
        if url.endswith("/query/apps"):
            return 200, '<apps><app id="837">YouTube</app><app id="tvinput.hdmi2" type="tvin">HDMI 2</app></apps>'
        if url.endswith("/query/active-app"):
            return 200, '<active-app><app id="837">YouTube</app></active-app>'
        return 200, ""
    monkeypatch.setattr(smarthome, "_default_http", roku)
    monkeypatch.setattr(smarthome, "ensure_reachable", lambda store, dev: (dev, ""), raising=False)
    return web


@pytest.mark.parametrize("example", EXAMPLES)
def test_example_is_answered_without_the_ai(ready, example):
    r = ready("/api/chat", {"text": example})
    assert r.get("handled"), f"help promises “{example}” works without a brain, but it went to the AI: {r}"
    out = wait(ready, r["job"])
    assert out["status"] == "done" and (out.get("result") or "").strip(), out
    low = out["result"].lower()
    if example.startswith("what's new"):  # quotes past fixes ("Couldn't reach …") — just check it's the list
        assert out["result"].startswith("🆕 The latest"), out["result"]
        return
    assert "no brain" not in low and "isn't answering" not in low and "couldn't" not in low, out["result"]



@pytest.mark.parametrize("ask", ["what can you do?", "help me", "Bravo, what can you do", "how do I use you?",
                                 "what should I ask?", "what are your commands"])
def test_more_ways_to_ask_for_help(ask):
    assert clock.help_answer(ask) == clock.HELP_TEXT


@pytest.mark.parametrize("ask", ["help me write an estimate", "what can you do about my taxes"])
def test_real_requests_still_go_to_the_ai(ask):
    assert clock.help_answer(ask) == ""
