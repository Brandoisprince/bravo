"""Build 137: the brief names who replied, and the spoken version skips emoji/markdown."""
from bravo import morning


def test_replied_leads_are_named(store):
    for n in ("Ace Plumbing", "Bay Builders"):
        store.set_lead_status(store.add_lead(n), "replied")
    msg = morning.money_nudge(store)
    assert ("Ace Plumbing and 1 more replied" in msg) or ("Bay Builders and 1 more replied" in msg)


def test_say_strips_emoji_and_markdown():
    assert morning._say("**Roof** job 🔥 won 🏆 after 3+ days") == "Roof job won after 3 days or more"


def test_only_the_greeting_ranks_first():
    assert morning._speak_rank("Good morning.") == 0
    assert morning._speak_rank("Finished: Good news from the supplier.") == 9
    assert morning._speak_rank("Security: new login.") == 1


def test_spoken_has_no_emoji():
    text = "Good morning. It's Monday.\n\nFinished: roof quote 🔥.\n\nQuestion for you: what's next?"
    out = morning.spoken(text)
    assert "🔥" not in out and "roof quote" in out
