"""Build 375: the morning brief says today's weather once a town is set (and nothing about it before)."""
import json

from bravo import morning, weather as wx


def wet(url):
    if "geocoding" in url:
        return {"results": []}
    return {"current": {}, "daily": {"time": ["2026-12-30"], "weather_code": [63], "temperature_2m_max": [51.6],
                                     "temperature_2m_min": [40.2], "precipitation_probability_max": [85]}}


def test_no_town_no_line(store):
    assert wx.brief_line(store) == "" and "Weather:" not in morning.compose(store)


def test_line_and_brief(store):
    store.set_setting("weather_place", json.dumps({"lat": 30.27, "lon": -97.74, "label": "Austin, Texas, US"}))
    assert wx.brief_line(store, wet) == ("Weather: rain today, high 52°F, low 40°F, 85% chance of rain or snow. "
                                         "Wet day — plan inside work or cover materials.")
    wx._CACHE.clear()
    body = morning.compose(store)  # the conftest's fake forecast: clear, 65/45
    assert "Weather: clear today, high 65°F, low 45°F, 0% chance of rain or snow." in body


def test_offline_brief_still_works(store, monkeypatch):
    store.set_setting("weather_place", json.dumps({"lat": 1.0, "lon": 2.0, "label": "X"}))

    def down(url, timeout=12):
        raise OSError("offline")
    monkeypatch.setattr(wx, "_fetch", down)
    body = morning.compose(store)
    assert body.split("\n")[0].strip() and "Weather:" not in body  # any hour: "Good…" or "You're up late…"
