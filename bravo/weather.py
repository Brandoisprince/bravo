"""Weather by chat (build 374) — "what's the weather?", "is it going to rain tomorrow?".

Uses Open-Meteo (free, no key): only the city the owner typed ("my weather city is Austin TX") is ever sent, never a
phone or PC location. Nothing is fetched until a city is set; until then BRAVO says how to set one instead of letting
the AI guess the weather.
"""
from __future__ import annotations

import json
import re
import time
import urllib.parse
import urllib.request
from typing import Any, Callable

GEO = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST = "https://api.open-meteo.com/v1/forecast"
_CACHE: dict = {}  # (lat, lon, unit) -> (fetched_at, data) — 20 minutes

# WMO weather codes → plain words
CODES = {0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "cloudy", 45: "foggy", 48: "freezing fog",
         51: "light drizzle", 53: "drizzle", 55: "heavy drizzle", 56: "freezing drizzle", 57: "freezing drizzle",
         61: "light rain", 63: "rain", 65: "heavy rain", 66: "freezing rain", 67: "freezing rain",
         71: "light snow", 73: "snow", 75: "heavy snow", 77: "snow grains", 80: "rain showers", 81: "rain showers",
         82: "heavy rain showers", 85: "snow showers", 86: "heavy snow showers", 95: "thunderstorms",
         96: "thunderstorms with hail", 99: "thunderstorms with hail"}
WET = {51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 71, 73, 75, 77, 80, 81, 82, 85, 86, 95, 96, 99}

_SET = re.compile(r"^(?:set |change )?(?:my |the )?(?:weather )?(?:city|town|location) (?:is|to|for (?:the )?weather is) "
                  r"(?P<city>[a-z][a-z .,'-]{1,60})$|^(?:i (?:live|work) in|i'?m (?:based )?in|use) (?P<city2>[a-z][a-z .,'-]{1,60}?)"
                  r" for (?:the )?weather$|^(?:set )?(?:the )?weather (?:city|location) (?:to )?(?P<city3>[a-z][a-z .,'-]{1,60})$")
_UNIT = re.compile(r"^(?:use |show |switch (?:the )?weather to |weather in )(celsius|fahrenheit|°?c|°?f)(?: for (?:the )?weather)?$")
_ASK = re.compile(
    r"^(?:so |hey |ok )?(?:what(?:'?s| is) the (?:weather|forecast|temperature|temp)(?: like)?(?: outside| out)?"
    r"|how(?:'?s| is) the weather(?: looking)?|weather|forecast|(?:the )?weather (?:report|forecast|update)"
    r"|how (?:hot|cold|warm) is it(?: outside| out)?|is it (?:hot|cold|warm|raining|snowing|windy) (?:outside|out)"
    r"|is it (?:going to|gonna|supposed to) (?:rain|snow|storm|be (?:hot|cold|nice|windy))"
    r"|will it (?:rain|snow|storm)|any (?:rain|snow|storms?) (?:coming|in the forecast)"
    r"|(?:any )?(?:rain|snow)(?: coming)?|(?:the )?temp(?:erature)? (?:outside|out)"  # build 376: "rain tomorrow?"
    r"|do i need (?:an umbrella|a jacket|a coat)|should i (?:pour|pour concrete|paint outside|roof|work outside))"
    r"(?: (?P<day>today|tonight|tomorrow|this weekend))?(?: (?:in|for|at) (?P<city>[a-z][a-z .,'-]{1,40}))?"
    r"(?: (?P<day2>today|tonight|tomorrow|this weekend))?$")


def parse(text: str) -> dict | None:
    t = " ".join((text or "").lower().replace("’", "'").split()).rstrip("?!. ")
    m = _SET.match(t)
    if m:
        city = (m.group("city") or m.group("city2") or m.group("city3")).strip(" ,.")
        return {"set_city": city}
    u = _UNIT.match(t)
    if u:
        return {"unit": "celsius" if "c" in u.group(1) and "f" not in u.group(1) and u.group(1) != "fahrenheit"
                else "fahrenheit"}
    a = _ASK.match(t)
    if a and re.match(r"(?:the|my|our|this|here|there|your)\b", a.group("city") or ""):
        return None  # "temperature in the oven / in the house" — not a town
    if a:
        return {"ask": True, "day": a.group("day") or a.group("day2") or "today", "city": (a.group("city") or "").strip(" ,.")}
    return None


def _fetch(url: str, timeout: int = 12) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": "BRAVO-home-assistant"})
    with urllib.request.urlopen(req, timeout=timeout) as r:  # noqa: S310 - fixed https hosts above
        return json.loads(r.read(400_000).decode("utf-8", errors="replace"))


_ABBR = dict(x.split(":") for x in (
    "al:alabama ak:alaska az:arizona ar:arkansas ca:california co:colorado ct:connecticut de:delaware fl:florida "
    "ga:georgia hi:hawaii id:idaho il:illinois in:indiana ia:iowa ks:kansas ky:kentucky la:louisiana me:maine "
    "md:maryland ma:massachusetts mi:michigan mn:minnesota ms:mississippi mo:missouri mt:montana ne:nebraska "
    "nv:nevada nh:new_hampshire nj:new_jersey nm:new_mexico ny:new_york nc:north_carolina nd:north_dakota oh:ohio "
    "ok:oklahoma or:oregon pa:pennsylvania ri:rhode_island sc:south_carolina sd:south_dakota tn:tennessee tx:texas "
    "ut:utah vt:vermont va:virginia wa:washington wv:west_virginia wi:wisconsin wy:wyoming dc:district_of_columbia "
    "on:ontario qc:quebec bc:british_columbia ab:alberta mb:manitoba sk:saskatchewan ns:nova_scotia nb:new_brunswick"
).split())


def geocode(city: str, get: Callable[[str], Any] | None = None) -> dict | None:
    get = get or _fetch
    q = city.split(",")[0].strip()
    data = get(f"{GEO}?{urllib.parse.urlencode({'name': q, 'count': 5, 'language': 'en', 'format': 'json'})}")
    res = (data or {}).get("results") or []
    if not res:
        return None
    rest = [w.strip().lower() for w in city.split(",")[1:] if w.strip()] or city.lower().split()[1:]
    rest = [_ABBR.get(w, w).replace("_", " ") for w in rest]  # "austin, mn" → minnesota
    pick = next((r for r in res if rest and any(w in (str(r.get("admin1", "")) + " " + str(r.get("country", "")) + " "
                                                       + str(r.get("country_code", ""))).lower() for w in rest)), res[0])
    label = ", ".join(x for x in (pick.get("name"), pick.get("admin1"), pick.get("country_code")) if x)
    return {"lat": float(pick["latitude"]), "lon": float(pick["longitude"]), "label": label}


def forecast(lat: float, lon: float, unit: str = "fahrenheit", get: Callable[[str], Any] | None = None,
             now: float | None = None) -> dict:
    get = get or _fetch
    now = time.time() if now is None else now
    key = (round(lat, 3), round(lon, 3), unit)
    hit = _CACHE.get(key)
    if hit and now - hit[0] < 1200:
        return hit[1]
    params = {"latitude": lat, "longitude": lon, "current": "temperature_2m,weather_code,wind_speed_10m",
              "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
              "temperature_unit": unit, "wind_speed_unit": "mph" if unit == "fahrenheit" else "kmh",
              "timezone": "auto", "forecast_days": 7}
    data = get(f"{FORECAST}?{urllib.parse.urlencode(params)}")
    _CACHE[key] = (now, data)
    return data


def _num(v: Any) -> int | None:
    try:
        return round(float(v))
    except (TypeError, ValueError):
        return None


def describe(data: dict, day: str, label: str, unit: str) -> str:
    deg = "°F" if unit == "fahrenheit" else "°C"
    wind_u = "mph" if unit == "fahrenheit" else "km/h"
    d = data.get("daily") or {}
    idx = {"today": 0, "tonight": 0, "tomorrow": 1}.get(day, 0)
    lines = []
    if day in ("today", "tonight"):
        c = data.get("current") or {}
        t, code, wind = _num(c.get("temperature_2m")), c.get("weather_code"), _num(c.get("wind_speed_10m"))
        if t is not None:
            lines.append(f"Now: {t}{deg}, {CODES.get(code, 'mixed')}" + (f", wind {wind} {wind_u}" if wind else "") + ".")
    days = [idx] if day != "this weekend" else _weekend_idx(d.get("time") or [])
    for i in days:
        try:
            hi, lo = _num(d["temperature_2m_max"][i]), _num(d["temperature_2m_min"][i])
            code, rain = d["weather_code"][i], _num((d.get("precipitation_probability_max") or [None] * 9)[i])
        except (KeyError, IndexError, TypeError):
            continue
        name = "Today" if i == 0 else "Tomorrow" if i == 1 else time.strftime("%A", time.strptime(d["time"][i], "%Y-%m-%d"))
        rain_txt = f", {rain}% chance of rain/snow" if rain is not None else ""
        lines.append(f"{name}: {CODES.get(code, 'mixed')}, high {hi}{deg} / low {lo}{deg}{rain_txt}.")
        if code in WET or (rain or 0) >= 50:
            lines.append("🌧 Wet day — plan inside work or cover materials.")
    if not lines and day == "this weekend":
        return "🌤 This weekend isn't in the forecast yet — ask again in a day or two."
    if not lines:
        return "🌤 I got the forecast but couldn't read it — try again in a few minutes."
    return f"🌤 Weather for {label}:\n" + "\n".join(lines) + "\n(Forecast from Open-Meteo.)"


def _weekend_idx(days: list[str]) -> list[int]:
    out = []
    for i, ds in enumerate(days):
        try:
            if time.strptime(ds, "%Y-%m-%d").tm_wday >= 5:
                out.append(i)
        except ValueError:
            pass
    return out[:2]  # build 376: Saturday + Sunday only — never a weekday labelled as the weekend


def run(cmd: dict, store: Any, get: Callable[[str], Any] | None = None) -> str:
    if "set_city" in cmd:
        try:
            place = geocode(cmd["set_city"], get)
        except Exception:  # noqa: BLE001 - offline
            return "🌤 I couldn't look that town up — the PC may be offline. Try again in a bit."
        if not place:
            return f"🌤 I couldn't find “{cmd['set_city']}”. Try “my weather city is Austin, TX”."
        store.set_setting("weather_place", json.dumps(place))
        return f"🌤 Got it — weather for {place['label']}. Ask “what's the weather?” or “will it rain tomorrow?”."
    if "unit" in cmd:
        store.set_setting("weather_unit", cmd["unit"])
        return f"🌤 Weather in {cmd['unit']} from now on."
    unit = store.get_setting("weather_unit", "fahrenheit") or "fahrenheit"
    try:
        place = geocode(cmd["city"], get) if cmd.get("city") else json.loads(store.get_setting("weather_place", "") or "null")
    except Exception:  # noqa: BLE001
        place = None
    if not place:
        if cmd.get("city"):
            return f"🌤 I couldn't find “{cmd['city']}” (or the PC is offline)."
        return ("🌤 I don't know your town yet, so I can't check the weather (and I won't guess). "
                "Tell me once: “my weather city is Austin, TX”.")
    try:
        data = forecast(place["lat"], place["lon"], unit, get)
    except Exception:  # noqa: BLE001 - offline is normal
        return "🌤 I couldn't reach the weather service — the PC may be offline. Try again in a bit."
    return describe(data, cmd.get("day", "today"), place["label"], unit)


def brief_line(store: Any, get: Callable[[str], Any] | None = None) -> str:
    """One line for the morning brief (build 375) — '' if no town is set or the forecast can't be had quickly."""
    try:
        place = json.loads(store.get_setting("weather_place", "") or "null")
    except ValueError:
        return ""
    if not place:
        return ""
    unit = store.get_setting("weather_unit", "fahrenheit") or "fahrenheit"
    try:
        data = forecast(place["lat"], place["lon"], unit, get or (lambda u: _fetch(u, timeout=4)))
        d = data["daily"]
        code, hi, lo = d["weather_code"][0], _num(d["temperature_2m_max"][0]), _num(d["temperature_2m_min"][0])
        rain = _num((d.get("precipitation_probability_max") or [None])[0])
    except Exception:  # noqa: BLE001 - offline / odd reply: the brief goes on without it
        return ""
    if hi is None or lo is None:
        return ""
    deg = "°F" if unit == "fahrenheit" else "°C"
    line = f"Weather: {CODES.get(code, 'mixed')} today, high {hi}{deg}, low {lo}{deg}"
    line += f", {rain}% chance of rain or snow." if rain is not None else "."
    if code in WET or (rain or 0) >= 50:
        line += " Wet day — plan inside work or cover materials."
    return line
