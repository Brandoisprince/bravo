"""Build 167: counting the temp folder never makes /api/pc wait (it made paired PCs look offline)."""
import threading
import time

from bravo import pc


def test_a_slow_count_does_not_block(monkeypatch):
    gate = threading.Event()

    def slow(dirs):
        gate.wait(5)
        return 123
    monkeypatch.setattr(pc, "_walk_mb", slow)
    monkeypatch.setattr(pc, "_TEMP_CACHE", [0.0, 40])  # stale, but we have an old number
    t = time.time()
    assert pc.temp_size_mb() == 40 and time.time() - t < 0.2  # answers at once with the last count
    gate.set()
    for _ in range(50):
        if pc._TEMP_CACHE[1] == 123:
            break
        time.sleep(0.05)
    assert pc.temp_size_mb() == 123


def test_first_count_waits_only_briefly(monkeypatch):
    gate = threading.Event()
    monkeypatch.setattr(pc, "_walk_mb", lambda dirs: (gate.wait(5), 7)[1])
    monkeypatch.setattr(pc, "_TEMP_CACHE", [0.0, None])
    t = time.time()
    assert pc.temp_size_mb(wait=0.2) is None and time.time() - t < 1
    gate.set()


def test_only_one_count_runs_at_a_time(monkeypatch):
    calls, gate = [], threading.Event()
    monkeypatch.setattr(pc, "_walk_mb", lambda dirs: (calls.append(1), gate.wait(5), 1)[2])
    monkeypatch.setattr(pc, "_TEMP_CACHE", [0.0, 5])
    # its own lock: a real background count started by another test (web server tests) can still be
    # holding the shared one under load — then no count starts here and this test flaked (build 199)
    monkeypatch.setattr(pc, "_TEMP_BUSY", threading.Lock())
    for _ in range(5):
        pc.temp_size_mb()
    gate.set()
    time.sleep(0.1)
    assert len(calls) == 1


def test_explicit_dirs_count_directly(tmp_path):
    (tmp_path / "f").write_bytes(b"x" * 2_000_000)
    assert pc.temp_size_mb([tmp_path]) == 2


def test_page_shows_counting():
    from bravo import web
    assert 's.temp_mb==null?"counting…"' in web.PAGE
