"""The chat brain is told the real date/time (it can't know it on its own)."""
import time

from bravo import director


def test_now_line():
    t = time.mktime((2026, 12, 18, 15, 5, 0, 0, 0, -1))
    s = director.now_line(t)
    assert "Friday, December 18th, 2026, 3:05 PM" in s and "never guess" in s
    assert "12:00 AM" in director.now_line(time.mktime((2026, 1, 1, 0, 0, 0, 0, 0, -1)))
    assert "12:30 PM" in director.now_line(time.mktime((2026, 1, 1, 12, 30, 0, 0, 0, -1)))


def test_director_prompt_carries_the_date(monkeypatch):
    seen = {}

    def fake_run_agent(llm, ctx, role, prompt, **kw):
        seen["prompt"] = prompt
        return type("R", (), {"text": "ok"})()
    monkeypatch.setattr(director, "run_agent", fake_run_agent)

    class Store:
        def chat_append(self, *a):
            pass
    orch = type("O", (), {"store": Store(), "llm": None, "ctx": lambda self, *a: None})()
    monkeypatch.setattr(director, "owner_profile", lambda store: [])
    monkeypatch.setattr(director, "_history", lambda store: [])
    director.director_turn(orch, "what day is it?")
    assert "Right now it is" in seen["prompt"] and "what day is it?" in seen["prompt"]


def test_every_agent_gets_the_date_once(settings, store):
    from bravo import agents
    from bravo.clock import MARK
    seen = []

    class LLM:
        def respond(self, **kw):
            seen.append(kw["messages"][-1]["content"])
            raise StopIteration  # we only need the first request

    import pytest
    for p in ("plan the job", director.now_line() + "\n\nalready dated"):
        with pytest.raises(StopIteration):
            from bravo import tools as toolbox
            agents.run_agent(LLM(), toolbox.ToolContext(settings, store, None, "director", None),
                             "director", p)
    assert seen[0].startswith(MARK) and seen[0].endswith("plan the job")
    assert seen[1].count(MARK) == 1
