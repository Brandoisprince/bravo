"""Build 299: "Bob paid 1000" logged it against Bob Smith but said "$1,000 in from Bob" — with several customers
you couldn't see which invoice it went to. Replies now use the invoice's full name."""
from bravo import chatfix, todochat as tc


def say(store, q):
    return tc.run(tc.parse(chatfix.tidy(q) or q), store)


def test_part_payment_says_the_full_name(store):
    say(store, "billed Bob Smith 3000")
    assert say(store, "Bob paid 1000") == "💵 Got it — $1,000 in from Bob Smith. $2,000 still owed; it stays on your list."
    assert say(store, "Bob sent 500").startswith("💵 Got it — $500 in from Bob Smith.")


def test_did_they_pay_says_the_full_name(store):
    say(store, "billed Bob Smith 3000")
    say(store, "Bob paid")
    assert say(store, "did Bob pay").startswith("✅ Yes — you marked Bob Smith's invoice paid on ")
