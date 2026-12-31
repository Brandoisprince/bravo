"""Build 409: a trip logged by mistake could only be taken back with an immediate "undo" — after that it stayed in
the accountant's spreadsheet. Now "show my trips" and "delete the 45 mile trip" / "delete the last trip"."""
from tests.test_web import wait, web  # noqa: F401


def test_list_and_delete(web, store):
    say = lambda t: wait(web, web("/api/chat", {"text": t})["job"])["result"]  # noqa: E731
    store.add_todo("Plan the trip", None)
    assert "No trips logged yet" in say("show my trips")
    say("drove 45 miles to the Smith job")
    say("drove 30 miles to home depot")
    say("drove 12 miles to the bank")
    out = say("show my trips")
    assert "• " in out and "45 mi — the smith job" in out and "12 mi — the bank" in out
    assert say("delete the 30 mile trip to home depot").startswith("🗑️ Deleted the 30 mi trip")
    assert say("delete the last trip").startswith("🗑️ Deleted the 12 mi trip")
    assert "I don't see that trip" in say("delete the 99 mile trip")
    assert [t["miles"] for t in store.trips()] == [45]
    assert any(t["text"] == "Plan the trip" for t in store.todos())  # the to-do was never touched
