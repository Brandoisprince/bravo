"""Build 317: from the workday probe — "what do I gotta do today", "what's tomorrow look like", "got the screws"
(to-do "Pick up screws"), "clear the done ones" all went to the AI."""
import pytest

from bravo import chatfix, todochat as tc


@pytest.fixture
def two(store):
    store.add_todo("Pick up screws", None)
    store.add_todo("Call Bob", None)
    return store


def say(store, q):
    c = tc.parse(chatfix.tidy(q) or q)
    return (tc.run(c, store) if c else None) or ""


def test_gotta(two):
    assert say(two, "what do I gotta do today").startswith("✅ 2 on your list")


@pytest.mark.parametrize("q", ["what's tomorrow look like", "what does tomorrow look like", "how's tomorrow looking",
                               "what's friday look like"])
def test_day_look(two, q):
    assert say(two, q).startswith("📅 ")


@pytest.mark.parametrize("q", ["grabbed the screws", "bought the screws"])
def test_fetch_words(two, q):
    assert say(two, q).startswith("✅ Ticked off: “Pick up screws”")


@pytest.mark.parametrize("q", ["got the screws", "got screws"])
def test_got_asks_first(two, q):  # "got the permits" may mean they were issued — ask, don't tick
    assert say(two, q).startswith("✅ Did you mean “Pick up screws”?")
    assert len(two.todos()) == 2
    assert say(two, "done with pick up screws").startswith("✅ Ticked off: “Pick up screws”")


@pytest.mark.parametrize("q", ["got Bob", "got the call"])
def test_fetch_words_only_for_fetch_todos(two, q):
    assert not say(two, q).startswith("✅ Ticked")
    assert len(two.todos()) == 2


@pytest.mark.parametrize("q", ["clear the done ones", "clear done", "remove finished ones", "delete the done ones"])
def test_clear_done_explains_and_deletes_nothing(two, q):
    two.complete_todo(two.todos()[0]["id"])
    assert say(two, q).startswith("✅ Ticked-off to-dos drop off your list by themselves")
    assert len(two.todos(include_done=True)) == 2
