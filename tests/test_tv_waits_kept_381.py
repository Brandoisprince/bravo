"""Build 381: tests skip the wait between a TV press and reading the TV back — the real app must still wait."""
import importlib
import inspect


def test_real_pause_still_sleeps():
    fresh = importlib.import_module("bravo.smarthome")
    src = inspect.getsource(fresh)
    assert "def _pause(seconds: float) -> None:\n" in src and "    time.sleep(seconds)\n" in src
    assert src.count("sleep = _sleep or _pause") == 2 and "sleep(0.8)" in src and "sleep(1.0)" in src
