"""Build 405: unticking a written-off invoice in the ✅ To-do tab left a plain to-do "Written off: Ace…" — not an
invoice, not on "who owes me". Now it reopens the invoice and says so."""
from bravo import web as webmod
from tests.test_web import wait, web  # noqa: F401


def test_untick_reopens(web, store):
    say = lambda t: wait(web, web("/api/chat", {"text": t})["job"])["result"]  # noqa: E731
    say("invoice ace plumbing 1200")
    say("write off ace plumbing")
    tid = store.todos(include_done=True)[0]["id"]
    r = web("/api/todo/done", {"id": tid, "done": False})
    assert r["message"].startswith("🧾 Invoice reopened")
    assert store.todo(tid)["text"].startswith("Get paid: ace plumbing $1,200") and not store.todo(tid)["done"]
    assert "$1,200 owed" in say("who owes me")


def test_normal_untick_quiet(web, store):
    tid = store.add_todo("Call the bank", None)
    store.complete_todo(tid, True)
    assert web("/api/todo/done", {"id": tid, "done": False}) == {"ok": True}


def test_page_toasts_the_message():
    assert 'const y=await api("/api/todo/done",{id:t.id,done:!t.done});if(y&&y.message)toast(y.message);' in webmod.PAGE
