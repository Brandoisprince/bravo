"""Build 376: "this weekend" on a Wednesday only showed Saturday (4 forecast days), and a forecast with no weekend days
labelled a weekday as the weekend. "rain tomorrow?" and "temperature outside" went to the AI."""
from bravo import weather as wx

DAYS = ["2026-12-30", "2026-12-31", "2027-01-01", "2027-01-02", "2027-01-03", "2027-01-04", "2027-01-05"]


def test_asks_for_seven_days(store):
    urls = []

    def get(u, **_):
        urls.append(u)
        return {"daily": {}}
    wx.forecast(1.0, 2.0, "fahrenheit", get)
    assert "forecast_days=7" in urls[0]


def test_weekend_is_sat_and_sun():
    fc = {"daily": {"time": DAYS, "weather_code": [0, 0, 0, 71, 0, 0, 0], "temperature_2m_max": [40] * 7,
                    "temperature_2m_min": [30] * 7, "precipitation_probability_max": [0, 0, 0, 60, 10, 0, 0]}}
    r = wx.describe(fc, "this weekend", "X", "fahrenheit")
    assert "Saturday: light snow" in r and "Sunday: clear" in r and "Monday" not in r and "Tomorrow" not in r


def test_no_weekend_in_range_says_so():
    fc = {"daily": {"time": DAYS[:2], "weather_code": [0, 0], "temperature_2m_max": [1, 1], "temperature_2m_min": [0, 0]}}
    assert wx.describe(fc, "this weekend", "X", "fahrenheit").startswith("🌤 This weekend isn't in the forecast yet")


def test_short_questions():
    assert wx.parse("rain tomorrow?") == {"ask": True, "day": "tomorrow", "city": ""}
    assert wx.parse("temperature outside") == {"ask": True, "day": "today", "city": ""}
    assert wx.parse("snow tires") is None
