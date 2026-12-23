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


def reply(msg: dict, ha_connected: bool) -> str:
    where = "💻 PC tab → 🏠 Home Assistant"
    if not ha_connected:
        return ("Your home devices aren't connected to BRAVO yet, so I didn't do anything. To connect them: "
                f"{where} (it needs Home Assistant running at home). Your TV already works from chat.")
    if msg.get("ask") == "check":
        return f"I don't check home devices from chat yet. {where} shows each one's live state."
    return ("I don't change home devices from chat, so nothing was sent. Tap it in "
            f"{where} — locks and garage doors ask “are you sure?”, and BRAVO checks it really happened.")
