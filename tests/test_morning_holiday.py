"""Build 183: the morning brief counts down to a big holiday and warns that leads go quiet over it."""
import time

from bravo import clock, morning


def at(y, m, d, h=7):
    return time.mktime((y, m, d, h, 0, 0, 0, 0, -1))


def test_holiday_dates():
    assert clock.next_holiday(at(2026, 12, 22)) == ("Christmas", 3)
    assert clock.next_holiday(at(2026, 12, 28)) == ("New Year's Day", 4)
    assert clock.next_holiday(at(2026, 11, 23)) == ("Thanksgiving", 3)      # 4th Thursday: Nov 26
    assert clock.next_holiday(at(2026, 5, 20)) == ("Memorial Day", 5)       # last Monday: May 25
    assert clock.next_holiday(at(2026, 9, 1)) == ("Labor Day", 6)           # 1st Monday: Sep 7
    assert clock.next_holiday(at(2026, 6, 10)) is None


def test_countdown_on_the_date_line(store):
    first = morning.compose(store, now=at(2026, 12, 22)).split("\n\n")[0]
    assert first.endswith("It's Tuesday, December 22nd. 3 days to Christmas.")
    assert morning.compose(store, now=at(2026, 12, 24)).split("\n\n")[0].endswith("Christmas is tomorrow.")
    assert morning.compose(store, now=at(2026, 12, 25)).split("\n\n")[0].endswith("Merry Christmas!")
    assert "days to" not in morning.compose(store, now=at(2026, 6, 10))


def test_leads_warning_only_when_someone_is_waiting(store):
    store.add_lead("Ace Plumbing")
    b = morning.compose(store, now=at(2026, 12, 22))
    assert "go quiet" not in b  # only a new lead — nobody to reach before the holiday
    i = store.add_lead("Bob Smith")
    store.set_lead_status(i, "replied")
    b = morning.compose(store, now=at(2026, 12, 22))
    assert "People go quiet over Christmas — reach them before then." in b
    assert "go quiet" not in morning.compose(store, now=at(2026, 12, 25))  # too late on the day itself


def test_new_years_greeting(store):
    assert morning.compose(store, now=at(2027, 1, 1)).split("\n\n")[0].endswith("Happy New Year!")


def test_spoken_brief_never_drops_the_money_line(store):
    """Build 184: with a holiday line + a due to-do + today's question, the hot $4,500 lead was cut from
    the read-aloud brief while filler was read. Now the must-act line is read (shortened if needed)."""
    i = store.add_lead("Ace Plumbing")
    store.set_lead_value(i, 4500)
    store.set_lead_status(i, "replied")
    store.add_todo("Call the supplier", due=at(2026, 12, 22, 15))
    for day in [(2026, 12, 22), (2026, 12, 31), (2026, 7, 3)]:
        said = morning.spoken(morning.compose(store, now=at(*day)))
        assert "Ace Plumbing ($4,500) replied" in said, said
        assert len(said) <= 380
        assert "Turn on free thinking" not in said or "To chase today" in said


def test_shorten_keeps_whole_clauses():
    p = "To chase today: A replied — follow up, 3 new leads to pitch, 2 to-dos. People go quiet over Christmas."
    assert morning._shorten(p, 60) == "To chase today: A replied — follow up, 3 new leads to pitch."
    assert morning._shorten(p, 10) == ""
