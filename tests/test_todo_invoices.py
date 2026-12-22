"""Build 194: invoice reminders in the To-do tab — a Paid button, and "Do all" / "Do it" never touch them
(the job ticks its to-do off when done, which would silently mark the invoice PAID)."""
from bravo import todochat as tc
from bravo import web as webmod
from tests.test_web import web  # noqa: F401


def test_do_all_skips_invoices(web, store):  # noqa: F811
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    store.add_todo("Order lumber")
    r = web("/api/todo/do-all", {"pop": False})
    assert r["count"] == 1
    assert any(t["text"].startswith("Get paid: Bob Smith") and not t["done"] for t in store.todos(include_done=True))


def test_do_it_refuses_an_invoice(web, store):  # noqa: F811
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    tid = store.todos()[0]["id"]
    r = web("/api/todo/do", {"id": tid})
    assert "job" not in r and "Paid" in r["message"]


def test_page_shows_paid_on_invoice_rows():
    assert 'const inv=/^get paid:/i.test(t.text)' in webmod.PAGE and 'main=el("button","btn","💵 Paid")' in webmod.PAGE


def test_done_by_name_never_ticks_an_invoice(store):
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    out = tc.run(tc.parse("done: bob smith"), store)
    assert "couldn't find" in out and store.todos()[0]["done"] == 0


def test_done_get_paid_still_works(store):
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    p = tc.parse("done: get paid bob smith")
    assert p.get("done") and "Ticked off" in tc.run(p, store)


def test_finished_job_never_ticks_an_invoice(store, tmp_path):
    tc.run({"invoice": "Bob Smith", "amount": 4500}, store)
    tid = store.todos()[0]["id"]
    jobs = webmod.Jobs.__new__(webmod.Jobs)
    jobs.settings = type("S", (), {"db_path": store.path})()
    jobs._finish_todo({"todo": tid, "status": "done"})
    assert store.todo(tid)["done"] == 0
