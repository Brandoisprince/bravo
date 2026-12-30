"""Build 374: weather questions went to the AI, which has no live weather and could make it up. Now BRAVO asks
Open-Meteo for the owner's town (only the town they typed is sent). Tests use a fake network — never the real one."""
import json

import pytest

from bravo import weather as wx
from tests.test_web import wait, web  # noqa: F401

GEO = {"results": [{"name": "Austin", "admin1": "Texas", "country_code": "US", "latitude": 30.27, "longitude": -97.74},
                   {"name": "Austin", "admin1": "Minnesota", "country_code": "US", "latitude": 43.67, "longitude": -92.97}]}
FC = {"current": {"temperature_2m": 61.4, "weather_code": 2, "wind_speed_10m": 9.6},
      "daily": {"time": ["2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02"], "weather_code": [2, 63, 0, 0],
                "temperature_2m_max": [66, 58, 60, 62], "temperature_2m_min": [44, 49, 40, 41],
                "precipitation_probability_max": [5, 80, 0, 10]}}


def fake(calls):
    def get(url):
        calls.append(url)
        return GEO if "geocoding" in url else FC
    return get


@pytest.fixture(autouse=True)
def _clear():
    wx._CACHE.clear()


def test_parse():
    assert wx.parse("is it going to rain tomorrow?") == {"ask": True, "day": "tomorrow", "city": ""}
    assert wx.parse("my weather city is Austin, MN") == {"set_city": "austin, mn"}
    assert wx.parse("use celsius") == {"unit": "celsius"}
    for t in ["the weather was nice", "forecast my revenue", "what's the temperature in the oven"]:
        assert wx.parse(t) is None


def test_no_town_no_guess(store):
    calls = []
    r = wx.run({"ask": True, "day": "today", "city": ""}, store, fake(calls))
    assert "I don't know your town yet" in r and "won't guess" in r and calls == []


def test_set_town_picks_state(store):
    calls = []
    assert wx.run({"set_city": "austin, mn"}, store, fake(calls)) == \
        "🌤 Got it — weather for Austin, Minnesota, US. Ask “what's the weather?” or “will it rain tomorrow?”."
    assert json.loads(store.get_setting("weather_place"))["lat"] == 43.67
    assert "name=austin" in calls[0] and "mn" not in calls[0].split("name=")[1].split("&")[0]


def test_today_and_tomorrow(store):
    calls = []
    wx.run({"set_city": "austin"}, store, fake(calls))
    r = wx.run({"ask": True, "day": "today", "city": ""}, store, fake(calls))
    assert r.startswith("🌤 Weather for Austin, Texas, US:\nNow: 61°F, partly cloudy, wind 10 mph.\nToday: partly cloudy, high 66°F / low 44°F, 5% chance")
    r = wx.run({"ask": True, "day": "tomorrow", "city": ""}, store, fake(calls))
    assert "Tomorrow: rain, high 58°F / low 49°F, 80% chance of rain/snow." in r and "🌧 Wet day" in r
    assert sum("forecast" in c for c in calls) == 1  # cached for 20 minutes


def test_offline(store):
    def down(url):
        raise OSError("no network")
    store.set_setting("weather_place", json.dumps({"lat": 1.0, "lon": 2.0, "label": "X"}))
    assert "couldn't reach the weather service" in wx.run({"ask": True, "day": "today", "city": ""}, store, down)


def test_through_chat_without_town(web):
    r = web("/api/chat", {"text": "what's the weather?"})
    assert r.get("handled") and "I don't know your town yet" in wait(web, r["job"])["result"]
