"""Build 163: one dropped connection doesn't mark a paired PC offline."""
import json
import urllib.error

from bravo import fleet
from bravo.config import Settings


def _settings(tmp_path):
    s = Settings(home=tmp_path / "d", sandbox="subprocess")
    s.ensure_dirs()
    (s.home / "fleet.json").write_text(json.dumps([{"name": "laptop", "url": "http://10.0.0.5:8765", "key": "k"}]))
    return s


def test_a_quick_blip_is_retried(tmp_path, monkeypatch):
    calls = []

    def flaky(n, path, body=None, timeout=8):
        calls.append(path)
        if len(calls) == 1:
            raise ConnectionResetError("blip")
        return {"cpu": 5}
    monkeypatch.setattr(fleet, "call_node", flaky)
    [item] = fleet.overview(_settings(tmp_path))
    assert item["online"] and item["pc"] == {"cpu": 5} and len(calls) == 2


def test_a_pc_that_stays_down_is_offline_after_one_retry(tmp_path, monkeypatch):
    calls = []

    def down(n, path, body=None, timeout=8):
        calls.append(path)
        raise ConnectionRefusedError()
    monkeypatch.setattr(fleet, "call_node", down)
    [item] = fleet.overview(_settings(tmp_path))
    assert not item["online"] and len(calls) == 2


def test_a_slow_timeout_is_not_retried(tmp_path, monkeypatch):
    calls, clock = [], [1000.0]
    monkeypatch.setattr(fleet.time, "time", lambda: clock[0])

    def slow(n, path, body=None, timeout=8):
        calls.append(path)
        clock[0] += 5  # the 5 s timeout ran out
        raise TimeoutError()
    monkeypatch.setattr(fleet, "call_node", slow)
    [item] = fleet.overview(_settings(tmp_path))
    assert not item["online"] and len(calls) == 1


def test_a_refusal_is_not_retried(tmp_path, monkeypatch):
    calls = []

    def no(n, path, body=None, timeout=8):
        calls.append(path)
        raise urllib.error.HTTPError("u", 401, "no", {}, None)
    monkeypatch.setattr(fleet, "call_node", no)
    [item] = fleet.overview(_settings(tmp_path))
    assert not item["online"] and len(calls) == 1
