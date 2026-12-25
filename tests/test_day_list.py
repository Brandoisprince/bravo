"""Build 262: "what do I have tomorrow?", "what's on for Friday?", "what's happening this week?" — answered from
the to-do list, no AI. Pinned to Wed Jan 13 2027 noon."""
import time

import pytest

from bravo import todochat as tc
from tests.test_web import no_proxy, wait, web  # noqa: F401


def at(y, m, d, h, mi=0):
    return time.mktime((y, m, d, h, mi, 0, 0, 0, -1))


NOW = at(2027, 1, 13, 12)


def _seed(store):
    store.add_todo("Call the supplier", at(2027, 1, 14, 9))
    store.add_todo("Order drywall", at(2027, 1, 14, 7, 30))
    store.add_todo("Pick up permits", at(2027, 1, 15, 14))
    store.add_todo("Fix the trailer hitch")


def test_tomorrow_sorted_by_time(store):
    _seed(store)
    out = tc._day_list("tomorrow", store, NOW)
    assert out.startswith("📅 2 tomorrow:") and out.index("Order drywall") < out.index("Call the supplier")
    assert "Pick up permits" not in out


def test_friday_and_week(store):
    _seed(store)
    assert "📅 1 on Friday, January 15:" in tc._day_list("friday", store, NOW)
    assert tc._day_list("this week", store, NOW).startswith("📅 3 in the next 7 days:")


def test_empty_day_points_at_the_list(store):
    _seed(store)
    out = tc._day_list("sunday", store, NOW)
    assert out.startswith("📅 Nothing scheduled on Sunday, January 17.") and "1 to-do on your list" in out


@pytest.mark.parametrize("text", ["what do I have tomorrow?", "what's on for friday", "anything due next monday?",
                                  "what's happening this week", "what's my day look like tomorrow"])
def test_through_chat_without_the_ai(web, store, text):  # noqa: F811
    web("/api/smart/add", {"name": "Living room TV", "protocol": "roku", "host": "192.168.1.20"})  # TV router present
    _seed(store)
    r = web("/api/chat", {"text": text})
    assert r.get("handled") and wait(web, r["job"])["result"].startswith("📅"), text


@pytest.mark.parametrize("text", ["what's on tv tomorrow", "what's the weather tomorrow", "what are you doing friday"])
def test_not_these(text):
    assert tc.parse(text) is None
