"""Build 397: skipping (or ticking off late) an every-other-Monday reminder counted two weeks from NOW, so it could
land on the off week — "Call the bank" due Mon Dec 28 → skipped → Jan 11 instead of Jan 11's partner rhythm."""
import time

from bravo import when
from tests.test_web import wait, web  # noqa: F401


def test_keeps_the_rhythm():
    due = time.mktime((2026, 12, 28, 9, 0, 0, 0, 0, -1))  # a Monday, missed
    now = time.mktime((2026, 12, 31, 10, 0, 0, 0, 0, -1))
    assert time.localtime(when.next_after("biweekly:0", due, now, 9, 0))[:3] == (2027, 1, 11)
    due2 = time.mktime((2026, 12, 21, 9, 0, 0, 0, 0, -1))  # rhythm Dec 21 → Jan 4 → Jan 18
    assert time.localtime(when.next_after("biweekly:0", due2, now, 9, 0))[:3] == (2027, 1, 4)
    assert time.localtime(when.next_after("days:3", time.mktime((2026, 12, 29, 7, 0, 0, 0, 0, -1)), now, 7, 0))[:3] \
        == (2027, 1, 1)
    assert time.localtime(when.next_after("daily", due, now, 9, 0))[:3] == (2027, 1, 1)  # unchanged for daily


def test_skip_in_chat_keeps_rhythm(web, store):
    now = time.time()
    first = when.next_due("biweekly:0", now, 9, 0, first=True)
    tid = store.add_todo("Call the bank", first, "biweekly:0")
    r = wait(web, web("/api/chat", {"text": "skip the call the bank reminder"})["job"])["result"]
    assert r.startswith("⏭ Skipped one"), r  # build 397: this used to DELETE the repeating reminder
    nxt = store.todo(tid)["due"]
    assert round((nxt - first) / 86400) == 14, r


def test_tick_off_keeps_rhythm(store):
    now = time.time()
    first = when.next_due("biweekly:0", now, 9, 0, first=True)
    tid = store.add_todo("Call the bank", first, "biweekly:0")
    store.complete_todo(tid, True)
    nxt = [t for t in store.todos() if t["text"] == "Call the bank"][0]["due"]
    assert round((nxt - first) / 86400) == 14


def test_skip_one_off_still_removes(web, store):
    store.add_todo("Call the plumber", None)
    r = wait(web, web("/api/chat", {"text": "skip call the plumber"})["job"])["result"]
    assert r.startswith("🗑 Removed “Call the plumber”")
