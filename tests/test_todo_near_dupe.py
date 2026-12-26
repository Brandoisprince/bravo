"""Build 269: a typo'd copy ("Cal the supplier" next to "Call the supplier") is still added — never blocked —
but BRAVO points it out, and "undo" takes it back off. Names and numbers are never treated as typos."""
import pytest

from bravo import todochat as tc


def say(store, t):
    return tc.run(tc.parse(t), store)


@pytest.mark.parametrize("have,typed", [("Call the supplier", "remind me to cal the supplier"),
                                        ("Order drywall", "add order drywal to my list"),
                                        ("Pick up permits", "remind me to pick up permit")])
def test_flags_and_undo(store, have, typed):
    store.add_todo(have)
    out = say(store, typed)
    assert "Added to your to-do list" in out and f"Looks a lot like “{have}”" in out and len(store.todos()) == 2
    assert say(store, "undo").startswith("↩️ Took") and [t["text"] for t in store.todos()] == [have]


@pytest.mark.parametrize("have,typed", [("Call Bob", "remind me to call Rob"), ("Order 2x4s", "add order 2x6s to my list"),
                                        ("Call the supplier", "remind me to email the supplier"),
                                        ("Buy screws", "add buy nails to my list")])
def test_different_jobs_are_not_typos(store, have, typed):
    store.add_todo(have)
    assert "Looks a lot like" not in say(store, typed)


def test_undo_after_a_plain_add(store):
    say(store, "add buy screws to my list")
    assert say(store, "undo") == "↩️ Took “Buy screws” back off your list." and not store.todos()
    assert say(store, "undo").startswith("↩️ Nothing for me to undo")  # only once (292)
