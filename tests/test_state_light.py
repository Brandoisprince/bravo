"""Build 154: the phone's 1-second check answers in a few bytes when nothing changed."""
from tests.test_web import web  # noqa: F401


def test_unchanged_state_is_tiny_and_changes_come_through(web):  # noqa: F811
    s = web("/api/state")
    assert s["v"] and "chat" in s
    again = web("/api/state?v=" + s["v"])
    assert again == {"same": True, "v": s["v"]}
    web("/api/chat", {"text": "todo: bump it"})
    changed = web("/api/state?v=" + s["v"])
    assert "same" not in changed and changed["v"] != s["v"]


def test_wrong_or_missing_version_gets_full_state(web):  # noqa: F811
    assert "chat" in web("/api/state?v=nope")
