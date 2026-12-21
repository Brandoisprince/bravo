"""Build 158: a to-do coming due pops up on the PC (and is spoken if PC voice is on, daytime only)."""
import time

import pytest

from bravo.web import Jobs


@pytest.fixture
def jobs(settings):
    return Jobs(settings)


def _day(h):
    return time.mktime((2026, 12, 21, h, 0, 30, 0, 0, -1))


@pytest.fixture
def calls():
    return []


def test_pops_up_once(jobs, store, calls, monkeypatch):
    monkeypatch.delenv("BRAVO_MORNING_SPEAK", raising=False)
    now = _day(15)
    tid = store.add_todo("Call the inspector", due=now - 30)
    act = lambda a, x: calls.append((a, x))  # noqa: E731
    assert jobs.due_tick(store, now=now, act=act) == [tid]
    assert calls == [("notify", "⏰ Due now: Call the inspector")]          # voice is off by default
    assert jobs.due_tick(store, now=now + 60, act=act) == [] and len(calls) == 1  # once only


def test_spoken_when_voice_on_daytime_only(jobs, store, calls, monkeypatch):
    monkeypatch.setenv("BRAVO_MORNING_SPEAK", "on")
    act = lambda a, x: calls.append((a, x))  # noqa: E731
    store.add_todo("Call Ace", due=_day(15) - 10)
    jobs.due_tick(store, now=_day(15), act=act)
    assert ("speak", "Reminder. Call Ace.") in calls
    calls.clear()
    store.add_todo("Night thing", due=_day(23) - 10)
    jobs.due_tick(store, now=_day(23), act=act)
    assert [c[0] for c in calls] == ["notify"]                              # no voice at 11 PM


def test_old_or_done_not_announced(jobs, store, calls):
    now = _day(15)
    store.add_todo("Last week", due=now - 3 * 86400)
    t = store.add_todo("Done already", due=now - 10)
    store.complete_todo(t)
    assert jobs.due_tick(store, now=now, act=lambda a, x: calls.append(a)) == [] and calls == []
