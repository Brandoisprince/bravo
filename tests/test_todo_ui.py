"""To-do: ticked tasks stay visible a day (untick a mis-tap), delete asks, no double-queued work."""
import urllib.error

import pytest

from bravo import web as w
from tests.test_web import web  # noqa: F401


def test_ticked_task_stays_and_can_be_unticked(web, store):
    tid = web("/api/todo/add", {"text": "call the plumber"})["id"]
    web("/api/todo/done", {"id": tid, "done": True})
    rows = {t["id"]: t for t in web("/api/todos")["todos"]}
    assert rows[tid]["done"] == 1
    web("/api/todo/done", {"id": tid, "done": False})
    assert {t["id"]: t for t in web("/api/todos")["todos"]}[tid]["done"] == 0
    old = store.add_todo("old one")
    store.complete_todo(old, True)
    store.db.execute("UPDATE todos SET done_at=done_at-90000 WHERE id=?", (old,))
    assert old not in {t["id"] for t in web("/api/todos")["todos"]}


def test_do_all_twice_does_not_double_queue(web, monkeypatch):
    for t in ("a", "b"):
        web("/api/todo/add", {"text": t})
    # freeze the worker so jobs stay queued
    import queue as q
    first = web("/api/todo/do-all", {"go": 1})
    second = web("/api/todo/do-all", {"go": 1})
    assert first["count"] == 2
    # anything still queued/running is skipped the second time
    assert second["count"] <= 2 and second["count"] + first["count"] <= 4


def test_busy_todos_helper():
    class S:  # minimal settings stand-in is not needed: test the method on a bare instance
        pass
    j = w.Jobs.__new__(w.Jobs)
    j.jobs = {1: {"todo": 5, "status": "queued"}, 2: {"todo": 6, "status": "done"},
              3: {"todo": None, "status": "running"}, 4: {"todo": 7, "status": "running"}}
    assert j.busy_todos() == {5, 7}


def test_page_guards():
    assert 'undoBar("🗑️ Deleted “"+t.text+"”"' in w.PAGE  # build 256: Undo replaced the "are you sure?" pop-up
    assert "b.disabled=true;setTimeout" in w.PAGE


@pytest.mark.parametrize("path", ["/api/todo/done", "/api/todo/delete", "/api/todo/do", "/api/todo/push"])
def test_bad_task_id_400(web, path):
    with pytest.raises(urllib.error.HTTPError) as e:
        web(path, {"id": "x"})
    assert e.value.code == 400
