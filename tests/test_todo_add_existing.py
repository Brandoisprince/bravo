"""Build 260: adding a to-do that's already listed — keep the new time instead of dropping it, and treat
"the inspection" and "Inspection" as the same thing instead of making a copy."""
import time

from bravo import todochat as tc


def say(store, t):
    return tc.run(tc.parse(t), store)


def test_time_is_kept_on_an_existing_todo(store):
    tid = store.add_todo("Call the supplier")
    t0 = time.time()
    out = say(store, "remind me in 2 hours to call the supplier")
    assert "was already on your list — now due" in out
    due = store.todo(tid)["due"]
    assert due and 7000 < due - t0 < 7400 and len(store.todos()) == 1


def test_article_does_not_make_a_copy(store):
    tid = store.add_todo("Inspection")
    out = say(store, "don't let me forget the inspection friday")
    assert len(store.todos()) == 1 and store.todo(tid)["due"] and "“Inspection”" in out


def test_same_time_twice(store):
    say(store, "remind me to order drywall tomorrow at 10am")
    out = say(store, "remind me to order drywall tomorrow at 10am")
    assert "already on your list, due" in out and len(store.todos()) == 1


def test_plain_duplicate_still_says_so(store):
    store.add_todo("Buy screws")
    assert "already on your to-do list" in say(store, "add buy screws to my list")
    assert len(store.todos()) == 1


def test_different_things_stay_separate(store):
    store.add_todo("Call the supplier")
    say(store, "remind me to call the supplier's driver tomorrow")
    assert len(store.todos()) == 2
