"""Build 297: two customers named Bob. "Bob paid 1000" asked "Which one?" and said "Tick it in the ✅ To-do tab"
— but a tick marks the WHOLE invoice paid, losing the $1,000. Now it names who owes what and the exact words."""
from bravo import chatfix, todochat as tc


def say(store, q):
    return tc.run(tc.parse(chatfix.tidy(q) or q), store)


def two_bobs(store):
    say(store, "billed Bob Smith 3000")
    say(store, "billed Bob Jones 5000.50")


def test_part_payment_names_both_and_keeps_the_amount(store):
    two_bobs(store)
    out = say(store, "Bob paid 1000")
    assert out == ("💵 Which Bob? Bob Jones owes $5,000.50; Bob Smith owes $3,000. Say “Bob Jones paid 1,000” "
                   "(or the other name) and I'll log it.")
    assert "To-do tab" not in out and len(tc.open_invoices(store)) == 2  # nothing logged yet


def test_the_suggested_words_work(store):
    two_bobs(store)
    assert say(store, "Bob Jones paid 1,000").startswith("💵 Got it — $1,000 in from Bob Jones. $4,000.50 still owed")
    assert "Bob Jones owes $4,000.50" in say(store, "Bob sent 200")


def test_half_and_full_and_change_order(store):
    two_bobs(store)
    assert "Say “Bob Jones paid half”" in say(store, "Bob paid half")
    assert "Say “Bob Jones paid”" in say(store, "Bob paid")
    assert "Say “change order 200 for Bob Jones”" in say(store, "change order 200 for Bob")
