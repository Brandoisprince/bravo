"""Build 171: the brief never says 'nothing new' above a due to-do or a hot lead."""
import time

from bravo import morning


def test_quiet_night_when_really_nothing(store):
    b = morning.compose(store, now=time.time())
    assert "Quiet night: nothing new." in b


def test_due_todo_means_not_nothing_new(store):
    now = time.time()
    store.add_todo("Call the inspector", due=now - 60)  # always "today" (now+1h fails after 11 PM)
    b = morning.compose(store, now=now)
    assert "Quiet night" not in b and "Nothing new from me overnight." in b and "Due today: Call the inspector" in b


def test_hot_lead_means_not_nothing_new(store):
    lid = store.add_lead("Kitchen Remodel")
    store.set_lead_status(lid, "replied")
    b = morning.compose(store, now=time.time())
    assert "Quiet night" not in b and "Kitchen Remodel replied" in b


def test_the_quiet_line_comes_right_after_the_greeting(store):
    store.add_todo("Order 2x4s")
    parts = morning.compose(store, now=time.time()).split("\n\n")
    assert parts[0].startswith(("Good ", "You're up late")) and parts[1].startswith("Nothing new from me overnight.")
