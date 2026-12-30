"""Build 369: "delete the gas expense" went to the AI (which can't delete anything and might say it did), and
"what did I spend on gas" / "total spending" did too. Now chat removes the most recent expense with that word (undo puts
it back) and answers the questions from your records."""
from tests.test_web import wait, web  # noqa: F401


def say(web, t):
    r = web("/api/chat", {"text": t})
    return wait(web, r["job"])["result"] if r.get("handled") else "→AI"


def test_delete_by_name_and_undo(web, store):
    say(web, "spent 300 on lumber")
    say(web, "spent 45.50 on gas")
    say(web, "bought nails for 20")
    assert say(web, "delete the gas expense").startswith("🧾 Removed $45.50 — gas (")
    assert sorted(e["what"] for e in store.expenses()) == ["lumber", "nails"]
    assert say(web, "undo") == "↩️ Put the expense back: $45.50 — gas."
    assert sorted(e["what"] for e in store.expenses()) == ["gas", "lumber", "nails"]


def test_unknown_removes_nothing(web, store):
    say(web, "spent 300 on lumber")
    assert "nothing removed" in say(web, "delete the pizza expense") and len(store.expenses()) == 1


def test_questions(web, store):
    say(web, "spent 45.50 on gas")
    say(web, "spent 300 on lumber")
    assert say(web, "what did I spend on gas").startswith("🧾 $45.50 spent on gas")
    assert say(web, "total spending").startswith("🧾 $345.50 spent this month")


def test_last_expense_still_works(web, store):
    say(web, "spent 300 on lumber")
    assert say(web, "delete the last expense") == "🧾 Removed the last expense: $300 — lumber."
