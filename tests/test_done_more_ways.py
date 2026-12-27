"""Build 314: "done calling the inspector", "done the drywall order", "drywall done", "got the drywall ordered"
went to the AI. Everyday talk ("I'm done for the day", "all done", "get it done") still ticks nothing off."""
import pytest

from bravo import chatfix, todochat as tc


@pytest.fixture
def three(store):
    for t in ["Call the inspector", "Order drywall", "Sign the permit"]:
        store.add_todo(t, None)
    return store


def say(store, q):
    c = tc.parse(chatfix.tidy(q) or q)
    return (tc.run(c, store) if c else None) or ""


@pytest.mark.parametrize("q,item", [("done calling the inspector", "Call the inspector"),
                                    ("done the drywall order", "Order drywall"), ("drywall done", "Order drywall"),
                                    ("got the drywall ordered", "Order drywall"),
                                    ("I got the inspector called", "Call the inspector"),
                                    ("we got the permit signed", "Sign the permit")])
def test_ticks(three, q, item):
    assert say(three, q).startswith(f"✅ Ticked off: “{item}”")
    assert item not in [t["text"] for t in three.todos()]


@pytest.mark.parametrize("q", ["I'm done for the day", "done", "done now", "all done", "that's done", "I'm done",
                               "get it done", "got it done", "done deal", "the tv is done", "I got paid"])
def test_everyday_talk_ticks_nothing(three, q):
    assert not say(three, q).startswith("✅ Ticked")
    assert len(three.todos()) == 3
