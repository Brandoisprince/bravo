"""Build 319: a repeating reminder never ticked piled up — "Check the job board" (daily) read "3 days overdue" in the
morning brief, and after a week it dropped out of the brief altogether. Now a missed one moves to its latest time
(today's, if it comes round today); a missed Monday still shows until next Monday."""
import time

from bravo import morning, todochat as tc


def at(days, h=6, m=30):
    lt = time.localtime()
    return time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday + days, h, m, 0, 0, 0, -1))


def due_line(store, now):
    return morning.compose(store, now=now).split("\n\n")[2]


def test_daily_is_due_today_not_days_overdue(store):
    tc.run(tc.parse("remind me every day at 7 to check the job board"), store)
    for d in (2, 4, 9, 15):
        line = due_line(store, at(d))
        assert "Check the job board (7:00 AM)" in line and "overdue" not in line


def test_missed_weekly_still_shows_until_the_next_one(store):
    tc.run(tc.parse("remind me to send invoices every monday"), store)
    t = store.todos()[0]
    first = t["due"]
    store.roll_repeats(first + 3 * 86400)
    assert store.todo(t["id"])["due"] == first  # Thursday: Monday's is still the one to do
    store.roll_repeats(first + 7 * 86400 + 60)
    assert store.todo(t["id"])["due"] == first + 7 * 86400 or abs(store.todo(t["id"])["due"] - first - 7 * 86400) <= 3600


def test_one_offs_untouched(store):
    store.add_todo("Call the inspector", time.time() - 3 * 86400)
    before = store.todos()[0]["due"]
    store.roll_repeats()
    assert store.todos()[0]["due"] == before
