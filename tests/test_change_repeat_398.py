"""Build 398: "change the invoices reminder to thursdays" set a ONE-OFF date (or went to the AI), and "make the
stretch reminder every other day" / "switch payroll to every other friday" went to the AI. Now they change how it
repeats, keep its time of day, and "undo" puts it back."""
from bravo import todochat, when
from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_parse():
    assert todochat.parse("make the stretch reminder every other day") == \
        {"move": "stretch", "when": "every other day", "loose": True}
    assert todochat.parse("switch payroll to every other friday")["when"] == "every other friday"


def test_change_rule_keeps_time_and_undo(web, store):
    say(web, "remind me every monday at 7am to send invoices")
    r = say(web, "change the invoices reminder to thursdays")
    t = store.todos()[0]
    assert r.startswith("🔁 “Send invoices” now repeats every Thursday (was every Monday). Next one: ")
    assert t["repeat"] == "weekly:3" and "7:00 AM" in when.say(t["due"])
    assert "back the way it was" in say(web, "undo")
    assert store.todos()[0]["repeat"] == "weekly:0"


def test_one_off_becomes_repeating(web, store):
    store.add_todo("Check payroll", None)
    r = say(web, "switch check payroll to every other friday")
    assert "now repeats every other Friday" in r and store.todos()[0]["repeat"] == "biweekly:4"


def test_one_off_dates_still_move(web, store):
    store.add_todo("Call the bank", None)
    assert say(web, "move call the bank to friday").startswith("⏰ Moved “Call the bank”")
    assert store.todos()[0]["repeat"] is None


def test_nothing_matching_goes_to_the_ai(web, store):
    assert say(web, "make the bed every morning") == "→AI"
