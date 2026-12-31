"""Build 416: "how am I doing this year?", "how was 2026?", "how was my year?" went to the AI, which can't see the
owner's numbers. Now they're the year summary (build 401). "How was the game?" / "how was your year?" stay chat."""
import pytest

from bravo import todochat
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,want", [("how am i doing this year", "this"), ("hows business this year", "this"),
                                    ("how was 2026", 2026), ("how did 2026 go", 2026), ("how was last year", "last")])
def test_year(t, want):
    assert todochat.parse(t) == {"year_of": want}


@pytest.mark.parametrize("t", ["how was my year", "year in review"])
def test_default_year(t):
    assert todochat.parse(t)["year_of"] in ("this", "last")


@pytest.mark.parametrize("t", ["how was the game", "how was your year", "how was the year for you"])
def test_left_alone(t):
    assert todochat.parse(t) is None


def test_chat(web, store):
    r = wait(web, web("/api/chat", {"text": "how was 2026?"})["job"])["result"]
    assert r.startswith("📊 2026")
