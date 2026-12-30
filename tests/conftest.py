import json

import pytest

from bravo.config import Settings
from bravo.llm import ScriptedLLM, block_text, block_tool, fake_response
from bravo.store import Store


@pytest.fixture(autouse=True)
def private_keyring(tmp_path, monkeypatch):
    """Every test gets its own empty keyring and backup folder: never the machine's real ones."""
    from bravo import store as store_mod, vault
    monkeypatch.setenv("BRAVO_KEYRING_DIR", str(tmp_path / "keyring"))
    monkeypatch.setenv("BRAVO_BACKUP_DIR", str(tmp_path / "backups"))
    monkeypatch.setenv("BRAVO_KDF_FAST", "1")
    vault._ACTIVE[0] = None
    store_mod.DB_KEYS.clear()
    yield
    vault._ACTIVE[0] = None
    store_mod.DB_KEYS.clear()


@pytest.fixture
def settings(tmp_path, monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    s = Settings(home=tmp_path / "data", sandbox="subprocess", max_usd_per_objective=5.0)
    s.ensure_dirs()
    return s


@pytest.fixture
def store(settings):
    return Store(settings.db_path)


def last_is_tool_result(messages) -> bool:
    last = messages[-1]
    return (last["role"] == "user" and isinstance(last["content"], list)
            and any(isinstance(c, dict) and c.get("type") == "tool_result" for c in last["content"]))


class Team:
    """Scripted stand-in for the model: each role behaves plausibly and uses
    real tools, so the pipeline, sandbox, memory and critic loop all run."""

    def __init__(self, critic_first_verdict="revise"):
        self.reviews = 0
        self.critic_first_verdict = critic_first_verdict

    def __call__(self, agent, system, messages, tools, schema):
        done = last_is_tool_result(messages)
        if agent == "architect":
            return fake_response(block_text(json.dumps({
                "summary": "Build and verify a slugify utility, then research alternatives.",
                "tasks": [
                    {"agent": "engineer", "title": "Write slugify.py with tests",
                     "detail": "slugify(s) lowercases and hyphenates; tests must pass.", "depends_on": []},
                    {"agent": "researcher", "title": "Survey existing slug libraries",
                     "detail": "Compare python-slugify and alternatives.", "depends_on": [0]},
                ]})))
        if agent == "engineer":
            if not done and not any(m["role"] == "assistant" for m in messages):
                return fake_response(block_tool("write_file", {
                    "path": "slugify.py",
                    "content": "import re\n\ndef slugify(s):\n    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')\n"}))
            if sum(1 for m in messages if m["role"] == "assistant") == 1:
                return fake_response(block_tool("run_python", {
                    "code": "from slugify import slugify\nassert slugify('Hello, World!') == 'hello-world'\nprint('tests ok')"}))
            return fake_response(block_text("DEMONSTRATED: slugify.py written; sandbox test printed 'tests ok'."))
        if agent == "researcher":
            return fake_response(block_text("SOURCED: python-slugify (MIT) is the common choice."))
        if agent == "critic":
            self.reviews += 1
            verdict = self.critic_first_verdict if self.reviews == 1 else "pass"
            return fake_response(block_text(json.dumps({
                "verdict": verdict, "issues": ["add a unicode test"] if verdict == "revise" else [],
                "summary": f"review {self.reviews}"})))
        if agent == "memory":
            if not done:
                return fake_response(block_tool("memory_write", {
                    "title": "slugify utility", "body": "Workspace has a tested slugify(s).",
                    "kind": "finding", "tags": "engineering"}))
            return fake_response(block_text("Stored 1 entry."))
        if agent == "director":
            return fake_response(block_text("Done: slugify.py built and tested; research attached."))
        return fake_response(block_text(f"{agent} ok"))


@pytest.fixture
def team():
    return Team()


@pytest.fixture
def llm(settings, store, team):
    return ScriptedLLM(settings=settings, store=store, handler=team)


@pytest.fixture(autouse=True)
def _fresh_tv_search_memory():
    """smarthome remembers a failed TV search for a minute (build 253) — start every test clean."""
    from bravo import smarthome
    smarthome._SEARCHED_LATELY.clear()
    yield
    smarthome._SEARCHED_LATELY.clear()


@pytest.fixture(autouse=True)
def _fresh_chat_undo():
    """todochat remembers the last to-do chat removed, for "undo" (build 263) — start every test clean."""
    from bravo import todochat
    todochat._LAST_REMOVED.clear()
    yield
    todochat._LAST_REMOVED.clear()


@pytest.fixture(autouse=True)
def _fresh_car_adapters():
    """automotive keeps one live adapter per vehicle id while BRAVO runs — tests share a process, so a
    pretend truck from one test must not answer in the next (found in build 270)."""
    from bravo import automotive
    automotive._LIVE.clear()
    yield
    automotive._LIVE.clear()


@pytest.fixture(autouse=True)
def _no_real_weather(monkeypatch):
    """Build 374: weather uses Open-Meteo — tests must never touch the real network. A canned town + forecast."""
    from bravo import weather
    weather._CACHE.clear()

    def fake(url, **_kw):
        if "geocoding" in url:
            return {"results": [{"name": "Austin", "admin1": "Texas", "country_code": "US",
                                 "latitude": 30.27, "longitude": -97.74}]}
        return {"current": {"temperature_2m": 60, "weather_code": 0, "wind_speed_10m": 5},
                "daily": {"time": ["2026-12-30", "2026-12-31"], "weather_code": [0, 0],
                          "temperature_2m_max": [65, 66], "temperature_2m_min": [45, 46],
                          "precipitation_probability_max": [0, 0]}}
    monkeypatch.setattr(weather, "_fetch", fake)
    yield
    weather._CACHE.clear()


@pytest.fixture(autouse=True)
def _no_tv_waits(monkeypatch):
    """Build 381: after a press BRAVO waits ~1 s and reads the TV back (that's real). The fake TV in tests answers at
    once, so the waits only made the suite slow (3 s a test)."""
    from bravo import smarthome
    monkeypatch.setattr(smarthome, "_pause", lambda s: None)
