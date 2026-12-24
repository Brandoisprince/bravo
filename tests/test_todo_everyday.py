"""Build 212: everyday ways to tick off, move and remove to-dos ("done with the drywall", "push the supplier
call to friday", "delete the lumber reminder"). No match on the list → "" so the AI answers instead."""
import pytest

from bravo import todochat as tc


@pytest.fixture
def listed(store):
    for t in ["Order lumber for the deck", "Call the supplier", "Hang drywall at the Smith job",
              "Get paid: Bob Smith $4,500 (invoiced Dec 9)"]:
        store.add_todo(t)
    return store


def say(store, s):
    c = tc.parse(s)
    return tc.run(c, store) if c else None


def by_text(store, txt):
    return next(t for t in store.todos(include_done=True) if t["text"] == txt)


@pytest.mark.parametrize("s", ["done with the drywall", "I'm done with the drywall", "finished the drywall",
                               "the drywall is done", "drywall's done", "the drywall is taken care of"])
def test_done(listed, s):
    assert "Ticked off: “Hang drywall at the Smith job”" in say(listed, s)
    assert by_text(listed, "Hang drywall at the Smith job")["done"]


@pytest.mark.parametrize("s,said", [("push the supplier call to friday", "Friday at 9:00 AM"),
                                    ("move the supplier call to tomorrow at 2pm", "tomorrow at 2:00 PM"),
                                    ("snooze the supplier call", "")])
def test_move(listed, s, said, monkeypatch):
    import time
    wed_noon = time.mktime((2026, 12, 23, 12, 0, 0, 0, 0, -1))  # pinned: words like "tomorrow" depend on the hour
    monkeypatch.setattr(time, "time", lambda: wed_noon)
    out = say(listed, s)
    assert out.startswith("⏰ Moved “Call the supplier” — due") and said in out
    assert by_text(listed, "Call the supplier")["due"]


@pytest.mark.parametrize("s", ["delete the lumber reminder", "remove the lumber", "forget about the lumber",
                               "never mind the lumber"])
def test_remove(listed, s):
    assert "Removed “Order lumber for the deck”" in say(listed, s)
    assert all(t["text"] != "Order lumber for the deck" for t in listed.todos(include_done=True))


@pytest.mark.parametrize("s", ["move the truck to the shop", "push Bob Smith to monday", "Bob Smith is done",
                               "forget about the paint", "finished my coffee", "never mind", "delete everything",
                               "cancel the order", "drop the kids off at school", "everything's done"])
def test_left_for_the_ai(listed, s):
    assert say(listed, s) in (None, "")
    assert len(listed.todos()) == 4 and all(t["due"] is None for t in listed.todos())


def test_invoice_needs_paid_word(listed):
    assert say(listed, "the Bob Smith invoice is done") in (None, "")


@pytest.mark.parametrize("s", ["the job is done", "done with work", "I'm done with this", "finished the job",
                               "done with it", "we're done for the day"])
def test_vague_chatter(listed, s):
    assert tc.parse(s) is None or say(listed, s) in (None, "")
    assert not any(t["done"] for t in listed.todos(include_done=True))
