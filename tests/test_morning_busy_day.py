"""Build 281: on a busy day the brief listed 4 of 6 to-dos due today and silently dropped the rest."""
import time

from bravo import clock, morning


def test_says_how_many_more(store, monkeypatch):
    monkeypatch.setattr(clock, "next_holiday", lambda now=None: None)
    now = time.mktime((2027, 1, 12, 7, 0, 0, 0, 0, -1))
    for h, t in [(9, "Call Bob"), (10, "Order drywall"), (13, "Pick up permits"), (14, "Meet the inspector"),
                 (16, "Send the quote"), (17, "Buy screws")]:
        store.add_todo(t, now + (h - 7) * 3600)
    text = morning.compose(store, now=now)
    assert "Meet the inspector (2:00 PM). Plus 2 more — see the ✅ To-do tab." in text
    assert "Plus 2 more" in morning.spoken(text)


def test_four_or_fewer_unchanged(store, monkeypatch):
    monkeypatch.setattr(clock, "next_holiday", lambda now=None: None)
    now = time.mktime((2027, 1, 12, 7, 0, 0, 0, 0, -1))
    store.add_todo("Call Bob", now + 3600)
    assert "Plus" not in morning.compose(store, now=now)
