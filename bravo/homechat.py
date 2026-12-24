"""Home-device words in chat ("turn off the lights", "unlock the front door", "is the garage door closed?").

BRAVO doesn't control home devices from chat — taps in the 🏠 Home Assistant card do, with a confirm for locks
and garage doors and a read-back to verify. Without this, the AI would answer these, and could say "Done!"
when nothing happened. So they get a fixed, honest reply here; nothing is ever sent from this module."""
import re

_LEAD = r"^(?:(?:hey |ok |okay )?bravo,? )?(?:please |pls |can you |could you |would you |will you |go )*"
_DEV = (r"(?:lights?|lamps?|bulbs?|heat|heater|heating|furnace|a/?c|air(?: conditioning| conditioner)?|"
        r"thermostat|temperature|temp|fans?|garage(?: door)?|(?:front |back |side )?doors?|locks?|deadbolt|"
        r"plugs?|outlets?|switch(?:es)?|blinds|shades|sprinklers?|alarm|security system|camera|cameras|"
        r"porch light|vacuum|roomba)")
_ACT = re.compile(_LEAD + r"(?:turn|switch|flip|shut|put|set|dim|brighten|raise|lower|crank|bump|kill|"
                  r"open|close|shut|lock|unlock|arm|disarm|start|stop|run|flash|blink|flicker)\b(?:\s+\w+){0,4}?\s+"
                  r"(?:the |my |all (?:the )?|both )?(?:\w+ )?" + _DEV + r"\b", re.I)
_ACT2 = re.compile(_LEAD + r"(?:lights?|lamps?|heat|a/?c|fans?) (?:on|off|up|down)\b", re.I)  # "lights off"
_DID = re.compile(r"^did (?:i|you|we) (?:lock|close|shut|turn off|leave on) (?:the |my )?(?:\w+ )?" + _DEV + r"$", re.I)
_ASK = re.compile(r"^(?:is|are|did (?:i|you|we) leave)\s+(?:the |my |all (?:the )?)?(?:\w+ )?"
                  + _DEV + r"\b(?:\s+\w+){0,3}?\s*(?:on|off|open|closed|shut|locked|unlocked|running|armed|"
                  r"disarmed|up|down|set to \d+)$", re.I)
_NOT = re.compile(r"\b(?:tv|television|roku|truck|car|van|jeep|engine|remind|reminder|to-?do|how (?:do|to|much)|"
                  r"should|quote|estimate|price|cost|install|replace|repair|fix|job|client|customer|bid|"
                  r"when you|advice|tip|always|never|is good|is smart)\b", re.I)


def parse(text: str) -> dict | None:
    t = re.sub(r"\s+", " ", (text or "").strip().lower().replace("’", "'")).rstrip("?.! ")
    if not t or len(t) > 90 or _NOT.search(t):
        return None
    if _ASK.search(t) or _DID.search(t):
        return {"ask": "check"}
    if _ACT.search(t) or _ACT2.search(t):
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


def reply(msg: dict, ha_connected: bool, text: str = "", client=None) -> str:
    where = "💻 PC tab → 🏠 Home Assistant"
    if msg.get("ask") == "check" and client is not None:
        try:  # reading is safe: the same states the PC tab already shows; nothing is sent to a device
            found = look(text, client.states())
        except Exception:  # noqa: BLE001
            return f"I couldn't reach Home Assistant just now, so I can't say. {where} shows the live state."
        return found or (f"I couldn't tell which device you mean — none of the names in Home Assistant match. "
                         f"{where} lists them all with their live state.")
    if not ha_connected:
        return ("Your home devices aren't connected to BRAVO yet, so I didn't do anything. To connect them: "
                f"{where} (it needs Home Assistant running at home). Your TV already works from chat.")
    if msg.get("ask") == "check":
        return f"I don't check home devices from chat yet. {where} shows each one's live state."
    return ("I don't change home devices from chat, so nothing was sent. Tap it in "
            f"{where} — locks and garage doors ask “are you sure?”, and BRAVO checks it really happened.")
