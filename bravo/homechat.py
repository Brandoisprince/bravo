"""Home-device words in chat ("turn off the lights", "unlock the front door", "is the garage door closed?").

BRAVO doesn't control home devices from chat — taps in the 🏠 Home Assistant card do, with a confirm for locks
and garage doors and a read-back to verify. Without this, the AI would answer these, and could say "Done!"
when nothing happened. So they get a fixed, honest reply here; nothing is ever sent from this module."""
import re

_LEAD = r"^(?:(?:hey |ok |okay )?bravo,? )?(?:please |pls |can you |could you |would you |will you |go )*"
_DEV = (r"(?:lights?|lamps?|bulbs?|heat|heater|heating|furnace|a/?c|air(?: conditioning| conditioner)?|"
        r"thermostat|temperature|temp|fans?|garage(?: door)?|(?:front |back |side )?doors?|locks?|deadbolt|"
        r"plugs?|outlets?|switch(?:es)?|blinds|shades|sprinklers?|alarm|security system|camera|cameras|"
        r"porch light|vacuum|roomba|dishwasher|washer|dryer|washing machine|oven|stove|coffee maker|water heater|"
        r"space heater|humidifier|dehumidifier)")
_ACT = re.compile(_LEAD + r"(?:turn|switch|flip|shut|put|dim|brighten|raise|lower|crank|bump|kill|"
                  r"open|close|shut|lock|unlock|arm|disarm|start|stop|run|flash|blink|flicker)\b(?:\s+\w+){0,4}?\s+"
                  r"(?:the |my |all (?:the )?|both )?(?:\w+ )?" + _DEV + r"\b", re.I)
# "set" only for things you set to a number/mode — "set the doors" is a carpenter hanging doors (build 285)
_SET = re.compile(_LEAD + r"set (?:the |my )?(?:\w+ )?(?:thermostat|heat|heater|a/?c|air|temp|temperature|alarm|security system)\b", re.I)
# build 322: "set the lights to blue", "bedroom lights 50%", "lights to 30", "make it warmer in here"
_SET2 = re.compile(_LEAD + r"(?:set |make |turn )?(?:the |my )?(?:\w+ )?(?:lights?|lamps?|bulbs?) (?:to |at )?"
                   r"(?:\d{1,3} ?(?:%|percent)|red|blue|green|white|warm|cool|yellow|purple|pink|orange|dim|bright)$|"
                   + _LEAD + r"make it (?:warmer|cooler|colder|hotter) (?:in here|in the house|inside|at home)$", re.I)
_ALEXA = re.compile(r"^(?:hey |ok )?(?:alexa|echo)(?:,|\s+(?:turn|switch|play|stop|pause|set|what|whats|what's|"
                    r"who|how|tell|open|close|lock|unlock|dim|start|shuffle|volume|resume|skip|add|remind|call|"
                    r"announce|drop in|show|can you|please)\b)", re.I)
_ALL_OFF = re.compile(_LEAD + r"(?:turn|switch|shut) (?:off )?(?:everything|it all|all the lights|all lights)(?: off)?(?: in the house)?$", re.I)
# "is anything left on?", "did I leave anything on", "what's on in the house" → a read of Home Assistant
_ANY = re.compile(r"^(?:is|did i leave|did we leave|are) (?:there )?(?:anything|any lights?|something)(?: still| left)? (?:on|open|running)"
                  r"(?: in the house| at home)?$|^what(?:'?s| is) (?:still )?(?:on|open) (?:in the house|at home)$|"
                  # build 344: "any lights on", "which lights are on", "are any doors unlocked", "what lights are on"
                  r"^(?:are )?any (?:of the )?(?:lights?|lamps?|doors?|windows?) (?:still |left )?(?:on|open|unlocked)"
                  r"(?: in the house| at home| right now)?$|"
                  r"^(?:which|what) (?:lights?|lamps?|doors?|windows?) (?:are|is) (?:still |left )?(?:on|open|unlocked)"
                  r"(?: in the house| at home| right now)?$", re.I)
_TEMP = re.compile(r"^(?:what(?:'?s| is) the (?:temp(?:erature)?|thermostat)(?: (?:inside|in the house|at home|set to|on))?|"
                   r"how (?:warm|cold|hot) is (?:it )?(?:inside|in the house|at home|the house)|"
                   r"what(?:'?s| is) the thermostat (?:at|set (?:to|at)))$", re.I)
_ACT2 = re.compile(_LEAD + r"(?:lights?|lamps?|heat|a/?c|fans?) (?:on|off|up|down)\b", re.I)  # "lights off"
_DID = re.compile(r"^did (?:i|you|we) (?:lock|close|shut|turn off|leave on) (?:the |my )?(?:\w+ )?" + _DEV + r"$", re.I)
_ASK = re.compile(r"^(?:is|are|did (?:i|you|we) leave)\s+(?:the |my |all (?:the )?)?(?:\w+ )?"
                  + _DEV + r"\b(?:\s+\w+){0,3}?\s*(?:on|off|open|closed|shut|locked|unlocked|running|armed|"
                  r"disarmed|up|down|set to \d+)$", re.I)
_NOT = re.compile(r"\b(?:tv|television|roku|truck|car|van|jeep|engine|remind|reminder|to-?do|how (?:do|to|much)|"
                  r"should|quote|estimate|price|cost|install|replace|repair|fix|job|client|customer|bid|"
                  r"when you|advice|tip|always|never|is good|is smart|gfci|afci|wiring|rewire|"
                  r"to (?:led|leds|smart|lever|levers)|supplier|order|buy|pick up)\b", re.I)


def parse(text: str) -> dict | None:
    t = re.sub(r"\s+", " ", (text or "").strip().lower().replace("’", "'")).rstrip("?.! ")
    if not t or len(t) > 90:
        return None
    if _ALEXA.match(t + " "):  # build 322: typed to Alexa — BRAVO can't pass it on (no unofficial Alexa logins)
        return {"ask": "alexa"}
    if _NOT.search(t):
        return None
    if _ANY.search(t):
        return {"ask": "check", "mode": "anything"}
    if _TEMP.search(t):
        return {"ask": "check", "mode": "temp"}
    if _ASK.search(t) or _DID.search(t):
        return {"ask": "check"}
    if _ACT.search(t) or _ACT2.search(t) or _SET.search(t) or _SET2.search(t) or _ALL_OFF.search(t):
        return {"ask": "change"}
    return None


_FILLER = {"is", "are", "the", "my", "a", "on", "off", "did", "i", "we", "lock", "locked", "unlocked", "leave", "left",
           "still", "open", "closed", "shut", "turned", "turn", "up", "down", "what", "whats", "what's", "status", "of",
           "in", "it", "how", "check", "light", "lights", "lamp", "door", "doors", "switch", "fan", "any", "all",
           "running", "running?", "thermostat", "set", "to", "at", "there", "anything", "home", "house"}
_KIND = {"light": ("light", "switch"), "lights": ("light", "switch"), "lamp": ("light", "switch"),
         "lock": ("lock",), "locked": ("lock",), "unlocked": ("lock",), "door": ("lock", "cover", "binary_sensor"),
         "garage": ("cover",), "fan": ("fan",), "thermostat": ("climate",), "switch": ("switch",)}
_SAY = {"on": "on", "off": "off", "locked": "locked", "unlocked": "UNLOCKED", "open": "OPEN", "closed": "closed",
        "opening": "opening", "closing": "closing", "unavailable": "not answering Home Assistant"}


def look(text: str, states: list[dict]) -> str:
    """Read-only answer from Home Assistant's own state list: "🏠 Porch Light is on." '' = no clear match."""
    words = set(re.findall(r"[a-z0-9']+", (text or "").lower().replace("’", "'")))
    kinds = {d for w in words for d in _KIND.get(w, ())}
    keys = words - _FILLER
    hits = []
    for st in states:
        eid = str(st.get("entity_id", ""))
        dom = eid.split(".", 1)[0]
        name = (st.get("attributes") or {}).get("friendly_name") or eid
        nw = set(re.findall(r"[a-z0-9']+", name.lower()))
        if kinds and dom not in kinds:
            continue
        if keys and not keys & nw:
            continue
        if not keys and not kinds:
            continue
        hits.append((len(keys & nw), name, st.get("state", "")))
    if not hits:
        return ""
    best = max(h[0] for h in hits)
    hits = sorted([h for h in hits if h[0] == best], key=lambda h: h[1].lower())
    line = lambda h: f"{h[1]} is {_SAY.get(h[2], h[2])}"  # noqa: E731
    if len(hits) == 1:
        return f"🏠 {line(hits[0])} (Home Assistant, just now)."
    out = "🏠 " + "; ".join(line(h) for h in hits[:6]) + (f"; and {len(hits) - 6} more" if len(hits) > 6 else "")
    return out + " (Home Assistant, just now)."


def look_any(states: list[dict]) -> str:
    """'Is anything left on?' — lights/switches/fans on, locks unlocked, garage doors/covers open. Read-only."""
    bad = {"light": ("on",), "switch": ("on",), "fan": ("on",), "lock": ("unlocked",), "cover": ("open", "opening")}
    hits = []
    for st in states:
        dom = str(st.get("entity_id", "")).split(".", 1)[0]
        if st.get("state") in bad.get(dom, ()):
            name = (st.get("attributes") or {}).get("friendly_name") or st.get("entity_id")
            hits.append(f"{name} is {_SAY.get(st['state'], st['state'])}")
    if not hits:
        return "🏠 Nothing's left on — no lights, switches or fans on, nothing unlocked or open (Home Assistant, just now)."
    hits.sort(key=str.lower)
    return ("🏠 Still on: " + "; ".join(hits[:8]) + (f"; and {len(hits) - 8} more" if len(hits) > 8 else "")
            + " (Home Assistant, just now). To change them: 💻 PC tab → 🏠 Home Assistant.")


def look_temp(states: list[dict]) -> str:
    """Inside temperature from thermostats (current + set point) or temperature sensors. Read-only."""
    out = []
    for st in states:
        eid, a = str(st.get("entity_id", "")), st.get("attributes") or {}
        name = a.get("friendly_name") or eid
        if eid.startswith("climate."):
            cur, want = a.get("current_temperature"), a.get("temperature")
            if cur is not None or want is not None:
                out.append(f"{name}: " + (f"{cur:g}° now" if isinstance(cur, (int, float)) else "")
                           + (", " if cur is not None and want is not None else "")
                           + (f"set to {want:g}°" if isinstance(want, (int, float)) else "")
                           + (f" ({st.get('state')})" if st.get("state") not in (None, "", "unknown") else ""))
        elif eid.startswith("sensor.") and a.get("device_class") == "temperature":
            try:
                out.append(f"{name}: {float(st.get('state')):g}{a.get('unit_of_measurement', '°')}")
            except (TypeError, ValueError):
                continue
    if not out:
        return ""
    return "🌡️ " + "; ".join(sorted(out)[:6]) + " (Home Assistant, just now)."


def reply(msg: dict, ha_connected: bool, text: str = "", client=None) -> str:
    where = "💻 PC tab → 🏠 Home Assistant"
    if msg.get("ask") == "alexa":
        return ("🗣 I can't pass things on to Alexa — BRAVO doesn't use unofficial Alexa logins, so nothing was sent. "
                "Say it out loud to your Echo. (A device that's also in Home Assistant shows in "
                f"{where}.)")
    if msg.get("ask") == "check" and client is not None:
        try:  # reading is safe: the same states the PC tab already shows; nothing is sent to a device
            states = client.states()
            found = (look_any(states) if msg.get("mode") == "anything" else
                     look_temp(states) if msg.get("mode") == "temp" else look(text, states))
        except Exception:  # noqa: BLE001
            return f"I couldn't reach Home Assistant just now, so I can't say. {where} shows the live state."
        return found or (f"I couldn't tell which device you mean — none of the names in Home Assistant match. "
                         f"{where} lists them all with their live state.")
    if not ha_connected:
        if msg.get("ask") == "check":  # build 452: a question — "I didn't do anything" read oddly
            return ("I can't check that — your home devices aren't connected to BRAVO yet. To connect them: "
                    f"{where} (it needs Home Assistant running at home). Your TV already works from chat.")
        return ("Your home devices aren't connected to BRAVO yet, so I didn't do anything. To connect them: "
                f"{where} (it needs Home Assistant running at home). Your TV already works from chat.")
    if msg.get("ask") == "check":
        return f"I don't check home devices from chat yet. {where} shows each one's live state."
    return ("I don't change home devices from chat, so nothing was sent. Tap it in "
            f"{where} — locks and garage doors ask “are you sure?”, and BRAVO checks it really happened.")
