"""Build 371: "rename pick up permit to pick up building permit" went to the AI (nothing changed). Now chat renames
the one matching to-do (due time kept), undo changes it back, and anything that isn't a to-do still goes to the AI."""
import time

from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_rename_and_undo(web, store):
    due = time.time() + 86400
    tid = store.add_todo("Pick up permit", due)
    assert say(web, "rename pick up permit to pick up building permit") == \
        "✏️ Renamed “Pick up permit” → “Pick up building permit” (its due time stays). (Wrong? Say “undo”.)"
    assert store.todo(tid)["text"] == "Pick up building permit" and store.todo(tid)["due"] == due
    assert say(web, "undo") == "↩️ Changed it back to “Pick up permit”."
    assert store.todo(tid)["text"] == "Pick up permit"


def test_exact_wins_and_keeps_case(web, store):
    store.add_todo("Call Bob")
    store.add_todo("Call Bobby")
    assert say(web, "rename call bob to call Bob Smith re: deck").startswith("✏️ Renamed “Call Bob” → “Call Bob Smith re: deck”")


def test_not_a_todo(web, store):
    store.add_todo("Call Bob")
    assert say(web, "rename my file to report.docx") == "→AI"
