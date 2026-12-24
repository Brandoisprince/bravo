"""Build 225: on the holiday itself the brief doesn't say "To chase today" — Christmas morning isn't for chasing."""
import time

from bravo import morning


def at(y, m, d, h, mi=0):
    return time.mktime((y, m, d, h, mi, 0, 0, 0, -1))


def setup(store):
    store.add_lead("Ace Plumbing", "")
    store.set_lead_status(store.leads()[0]["id"], "replied")


def test_christmas_day(store):
    setup(store)
    b = morning.compose(store, now=at(2026, 12, 25, 7))
    assert "Merry Christmas!" in b and "To chase today" not in b
    assert "When you're back at it: Ace Plumbing replied — follow up." in b


def test_christmas_eve_still_chases(store):
    setup(store)
    b = morning.compose(store, now=at(2026, 12, 24, 7))
    assert "To chase today: Ace Plumbing replied — follow up. People go quiet over Christmas" in b


def test_ordinary_day(store):
    setup(store)
    assert "To chase today: Ace Plumbing replied — follow up." in morning.compose(store, now=at(2027, 1, 12, 7))


def test_spoken_on_christmas_keeps_it_last(store):
    setup(store)
    said = morning.spoken(morning.compose(store, now=at(2026, 12, 25, 7)))
    assert said.startswith("Good morning. It's Friday, December 25th. Merry Christmas!")
