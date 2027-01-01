"""Build 420: more ways to ask what's in the pipeline (they went to the AI)."""
import pytest

from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t", ["how much work do i have lined up", "what are my open quotes",
                               "total value of my leads", "show me my pending bids"])
def test_pipeline(web, store, t):
    wait(web, web("/api/chat", {"text": "new lead: Ace Plumbing"})["job"])
    wait(web, web("/api/chat", {"text": "ace plumbing is worth 5000"})["job"])
    r = web("/api/chat", {"text": t})
    assert r.get("handled"), t
    assert "1 open lead worth $5,000" in wait(web, r["job"])["result"]
