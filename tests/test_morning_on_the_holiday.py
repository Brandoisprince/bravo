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


def test_christmas_unpaid_softened_and_spoken_clean(store, monkeypatch):  # build 248
    from bravo import todochat as tc
    monkeypatch.setattr(time, "time", lambda: at(2026, 12, 5, 12))
    tc.run(tc.parse("billed Bob Smith 4500"), store)
    monkeypatch.undo()
    b = morning.compose(store, now=at(2026, 12, 25, 7))
    assert "Still unpaid, for after the holiday: Bob Smith $4,500 (6 days late)." in b and "Say “" not in b
    said = morning.spoken(b)
    assert "<name" not in said and "Say “" not in said
    normal = morning.compose(store, now=at(2027, 1, 5, 7))
    assert "Unpaid: Bob Smith" in normal and "Say “<name> paid”" in normal  # typed hint stays on the screen…
    assert "<name" not in morning.spoken(normal)                             # …but is never read aloud


def test_quiet_christmas_no_nag(store):
    b = morning.compose(store, now=at(2026, 12, 25, 7))
    assert "Merry Christmas!" in b and "free thinking" not in b
    assert "free thinking" in morning.compose(store, now=at(2027, 1, 12, 7))
