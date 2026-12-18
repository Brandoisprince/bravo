"""The to-do list, the desktop pop-up, and handing a task to BRAVO — all from the phone."""
from bravo import pc
from tests.test_web import web, wait  # noqa: F401  (reuse the live-server fixture)


# ---- the store keeps the list ----

def test_store_add_list_complete_delete(store):
    a = store.add_todo("Call the bank")
    b = store.add_todo("Water the plants")
    texts = [t["text"] for t in store.todos()]
    assert texts == ["Water the plants", "Call the bank"]  # newest first, not-done only

    store.complete_todo(a)
    assert [t["id"] for t in store.todos()] == [b]              # done ones drop off
    assert len(store.todos(include_done=True)) == 2             # unless you ask for them
    done = store.todo(a)
    assert done["done"] == 1 and done["done_at"] is not None

    store.complete_todo(a, done=False)                          # un-tick it
    assert store.todo(a)["done"] == 0 and store.todo(a)["done_at"] is None

    store.delete_todo(b)
    assert store.todo(b) is None


def test_empty_text_is_trimmed_and_capped(store):
    tid = store.add_todo("  spaced  ")
    assert store.todo(tid)["text"] == "spaced"


# ---- the PowerShell pop-up is built safely ----

def test_notify_command_escapes_quotes():
    cmd = pc.notify_command("Brando's task & <stuff>")
    assert cmd[0] == "powershell"
    joined = " ".join(cmd)
    assert "Brando''s task & <stuff>" in joined   # single quote doubled for PowerShell
    assert "ShowBalloonTip" in joined and "BRAVO" in joined


def test_notify_is_windows_only_here():
    assert pc.act("notify", "hi") == "That one works on Windows only."


# ---- the phone drives it all over the web API ----

def test_todo_roundtrip_from_phone(web):
    assert web("/api/todos")["todos"] == []
    tid = web("/api/todo/add", {"text": "Pay rent"})["id"]
    assert [t["text"] for t in web("/api/todos")["todos"]] == ["Pay rent"]

    web("/api/todo/done", {"id": tid, "done": True})
    assert [t for t in web("/api/todos")["todos"] if not t["done"]] == []  # ticked off (shown struck-through a day)

    web("/api/todo/delete", {"id": tid})
    assert web("/api/todos")["todos"] == []


def test_add_rejects_empty(web):
    try:
        web("/api/todo/add", {"text": "   "})
        raise AssertionError("expected a 400")
    except Exception as e:  # urllib raises HTTPError on 400
        assert "400" in str(e)


def test_say_and_push_pop_on_the_pc(web):
    # off Windows the pop-up politely declines, but the route still answers cleanly
    assert "Windows only" in web("/api/say", {"text": "Hello on screen"})["message"]
    tid = web("/api/todo/add", {"text": "Take out trash"})["id"]
    assert "Windows only" in web("/api/todo/push", {"id": tid})["message"]
    assert web("/api/todo/push", {"id": 99999})["message"] == "That task is gone."


def test_bravo_do_it_hands_the_task_to_the_team(web):
    tid = web("/api/todo/add", {"text": "Build a slugify helper"})["id"]
    jid = web("/api/todo/do", {"id": tid})["job"]
    job = wait(web, jid)
    assert job["status"] == "done"
    assert job["kind"] == "chat"              # the reliable Director path, not the heavy engine
    assert job["result"]                      # it actually produced an answer
    assert web("/api/todo/do", {"id": 99999})["message"] == "That task is gone."


def test_do_all_runs_every_open_task(web, store):
    for t in ("one", "two", "three"):
        web("/api/todo/add", {"text": t})
    r = web("/api/todo/do-all", {"pop": False})
    assert r["count"] == 3 and len(r["jobs"]) == 3
    for jid in r["jobs"]:
        wait(web, jid)
    assert [t for t in web("/api/todos")["todos"] if not t["done"]] == []  # all worked and ticked off
    assert web("/api/todo/do-all", {"pop": False})["count"] == 0   # nothing left to do


def test_do_it_ticks_the_task_off_when_it_succeeds(web, store):
    tid = web("/api/todo/add", {"text": "Make a slugify helper"})["id"]
    assert store.todo(tid)["done"] == 0
    wait(web, web("/api/todo/do", {"id": tid})["job"])
    assert store.todo(tid)["done"] == 1          # done automatically once BRAVO finished it


def test_finish_todo_leaves_a_failed_task_open(settings):
    from bravo.web import Jobs
    jobs = Jobs(settings)
    store = __import__("bravo.store", fromlist=["Store"]).Store(settings.db_path)
    tid = store.add_todo("something")
    jobs._finish_todo({"todo": tid, "status": "error"})
    assert store.todo(tid)["done"] == 0          # a failed task stays on the list
    jobs._finish_todo({"todo": tid, "status": "done"})
    assert store.todo(tid)["done"] == 1


def test_finished_task_pops_on_the_pc(settings, monkeypatch):
    """A job submitted with notify=True fires the PC pop-up with its result when it lands."""
    from bravo.web import Jobs

    popped = []
    import bravo.pc as pcmod
    monkeypatch.setattr(pcmod, "act", lambda action, text="": popped.append((action, text)) or "ok")

    jobs = Jobs(settings)
    job = {"id": 1, "kind": "do", "input": "Tidy the notes", "status": "done",
           "result": "All tidy.", "notify": True}
    jobs._maybe_notify(job)
    assert popped == [("notify", "Done: Tidy the notes\nAll tidy.")]

    popped.clear()
    jobs._maybe_notify({"id": 2, "kind": "do", "input": "x", "status": "done", "notify": False})
    assert popped == []   # not asked for -> no pop

    popped.clear()
    jobs._maybe_notify({"id": 3, "kind": "do", "input": "Risky", "status": "error",
                        "error": "boom", "notify": True})
    assert popped == [("notify", "Couldn't finish: Risky\nboom")]


def test_todo_is_ticked_before_the_job_is_announced_done():
    """Regression (build 65): the phone refreshes the instant a job reads "done", so the to-do tick
    and the saved document must already be in place by then — never after."""
    import inspect

    from bravo.web import Jobs
    src = inspect.getsource(Jobs)
    blk = src[src.index('fin = dict(job, status="done")'):]
    blk = blk[:blk.index("self._maybe_notify(job)")]
    announce = blk.index('job["status"] = "done"')
    assert blk.index("self._finish_todo(fin)") < announce
    assert blk.index("self._save_document(fin)") < announce
