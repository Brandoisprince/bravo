"""Device commands typed in chat — "pause the TV", "TV volume up 3", "what's on the TV?".

OMNILINK command router (step 1). Deliberately NO AI in this path:
  * a fixed parser reads only the owner's own typed message, so nothing the AI reads (web pages,
    emails, files) can ever trigger a device;
  * it only fires on SHORT messages that clearly name the TV and one action — anything longer or
    ambiguous returns None and goes to the AI as a normal chat message;
  * it works even when no AI brain is set up.
Execution reuses smarthome.control (home-network guard, documented Roku ECP) and is audited.
"""
from __future__ import annotations

import re
from typing import Any

from . import smarthome

MAX_WORDS = 9
MAX_REPEAT = 10
_NUM = {"a lot": 5, "lots": 5, "way": 5, "twice": 2, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
        "nine": 9, "ten": 10, "a couple": 2, "couple": 2, "a few": 3, "few": 3}
_GENERIC = ("tv", "television", "roku", "telly")

# (action, pattern) — checked on the cleaned message; exactly one action must match.
_ACTIONS = [
    ("status", r"\bwhat(?:'?s| is) (?:on|playing)\b|\bstatus\b|\bis (?:the )?\w* ?on\b\??$"),
    ("volume_up", r"\bvolume up\b|\bturn (?:it |the volume )?up\b|\bturn (?:\w+ ){1,5}up(?: by)?(?: \w+)?$|\bturn (?:\w+ ){1,5}up (?:a bit|a little(?: bit)?|a lot|some)$|\bup the volume\b|\blouder\b|\bvol up\b|\braise (?:the )?(?:\w+ )?volume\b|\btoo quiet\b|\bcan'?t hear\b|^ztvz up$"),
    ("volume_down", r"\bvolume down\b|\bturn (?:it |the volume )?down\b|\bturn (?:\w+ ){1,5}down(?: by)?(?: \w+)?$|\bturn (?:\w+ ){1,5}down (?:a bit|a little(?: bit)?|a lot|some)$|\bquieter\b|\bsofter\b|\bvol down\b|\blower (?:the )?(?:\w+ )?(?:volume|ztvz)\b|\btoo loud\b|^ztvz down$"),
    ("mute", r"\b(?:un)?mute\b"),
    ("channel_up", r"\bchannel up\b|\bnext channel\b|\bup a channel\b|\bchannel \+$"),
    ("channel_down", r"\bchannel down\b|\bprevious channel\b|\bprev channel\b|\bdown a channel\b|\blast channel\b"),
    ("up", r"^arrow up\b"), ("down", r"^arrow down\b"), ("left", r"^arrow left\b"), ("right", r"^arrow right\b"),
    ("replay", r"^instant replay(?: on (?:the )?ztvz)?$|^instant replay$"),
    ("rewind", r"\brewind\b"),
    ("fast_forward", r"\bfast ?forward\b|\bskip ahead\b|\bskip forward\b"),
    ("play", r"\bpause\b|\bplay\b|\bresume\b|\bunpause\b"),
    ("home", r"\bhome\b|\bhome screen\b"),
    ("back", r"\bgo back\b|\bback\b"),
    ("select", r"^(?:press |hit |push )?(?:ok|select)(?: button)?$|\bpress (?:ok|select)\b"),
    # "turn on …" / "turn the TV on" (must END with on) — never "turn the volume on the TV up"
    ("power_on", r"\b(?:turn|switch|power) on\b|\b(?:turn|switch|power) (?:\w+ ){1,4}on$|^ztvz on$"),
    ("power_off", r"\b(?:turn|switch|power|shut) off\b|\b(?:turn|switch|power|shut) (?:\w+ ){1,4}off$|^ztvz off$"),
]


_EXACT_VOL = re.compile(r"\bvolume (?:to|at|on) (?:\d+|" + "|".join(k for k in [
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "zero", "max", "maximum",
    "half", "fifty", "twenty", "thirty", "forty", "fifteen", "eleven", "twelve"]) + r")\b|\bvolume \d+$")
_COMPLAINT = re.compile(r"\b(?:stuck|keeps|broken|frozen|glitch\w*|acting up)\b")  # "volume is stuck at 10"
_NEGATED = re.compile(r"\b(?:don'?t|do not|never|won'?t|will not|can'?t|cannot|can not|doesn'?t|does not|"
                      r"didn'?t|did not|isn'?t|wasn'?t|shouldn'?t|wouldn'?t|not|no longer|"
                      r"stop (?:turning|changing|opening|switching|muting))\b")
_NEGATED_OK = re.compile(r"\bcan'?t hear\b|\bcannot hear\b|\bcan not hear\b")  # "can't hear the TV" = louder


def _clean(text: str) -> str:
    t = (text or "").lower().replace("’", "'")
    t = re.sub(r"^(?:hey |ok |okay )?bravo[,:]?\s*", "", t.strip())
    t = re.sub(r"\b(?:please|pls|can you|could you|would you|will you|now)\b", " ", t)
    t = re.sub(r"[^\w' ]", " ", t)
    return re.sub(r"\s+", " ", t).strip()


_PLACE = re.compile(r"\b(?:in|at) (?:the |my |our )?((?:break|waiting|living|family|dining|game|guest|"
                    r"conference|meeting|bed|class|show|front|back|spare|club|media|tv) ?room|kitchen|bedroom|"
                    r"office|shop|garage|basement|den|lobby|bar|gym|work|site|job ?site|hotel|store|warehouse|"
                    r"trailer|cabin|lake house|mom'?s|dad'?s|\w+'s(?: house| place)?)\b")


def _elsewhere(t: str, tvs: list[dict]) -> bool:
    """'the TV is too loud in the break room' — a place none of the owner's TVs is named for: not ours."""
    m = _PLACE.search(t)
    if not m:
        return False
    place = m.group(1).replace(" ", "")
    return not any(place in _clean(d.get("name", "")).replace(" ", "") for d in tvs)


_BARE_REMOTE = re.compile(r"^(?:(?:hey |ok )?bravo,? )?(?:please )?(?:pause|unpause|resume|mute|unmute|"
                          r"(?:volume|turn it|turn the volume) (?:up|down)(?: (?:\d{1,2}|a bit|a little|some))?|"
                          r"louder|quieter|softer|rewind|instant replay|arrow (?:up|down|left|right)(?: \d{1,2}(?: times)?| once| twice| two times| three times| one)?|fast forward|skip ahead|go home|home screen|go back|"
                          r"channel (?:up|down)(?: \d{1,2})?|next channel|previous channel|press (?:ok|select)|ok button|select button|"
                          r"(?:it'?s |that'?s |this is |the tv is |tv'?s )?(?:way |a bit |a little |kinda |so )?too "
                          r"(?:loud|quiet)|i can'?t hear (?:it|that|anything|the show|the game))(?: please)?$")


# build 278: "open netflix" with no "on the TV" — only well-known TV streaming apps (never a music app or
# anything that could mean the PC or the phone), only when the owner has a TV
_STREAMING = (r"netflix|youtube(?: tv)?|hulu|disney(?: plus|\+)?|(?:amazon )?prime(?: video)?|hbo(?: max)?|max|espn|"
              r"peacock(?: tv)?|paramount(?: plus|\+)?|pluto(?: tv)?|tubi|sling(?: tv)?|apple tv|the roku channel|"
              r"roku channel|crunchyroll|fubo(?: tv)?|starz|showtime|discovery plus|vudu|fandango at home|plex|philo|"
              r"frndly(?: tv)?|britbox|acorn tv|amc plus|bet plus|nba app|nfl(?: app| plus)?|mlb(?: tv| app)?|nhl app")
# what people say → what the app is called on the Roku now (tried only if the first name isn't installed)
_APP_ALIAS = {"amazon prime": "prime video", "amazon": "prime video", "prime": "prime video", "hbo max": "max",
              "hbo": "max", "disney": "disney plus", "paramount": "paramount plus", "discovery": "discovery plus",
              "roku channel": "the roku channel", "vudu": "fandango at home"}
_BARE_APP = re.compile(rf"^(?:open|launch|start|put on|throw on|pull up|go to|turn on|switch to|watch|play) "
                       rf"(?:the )?(?:{_STREAMING})(?: app)?$")


_GAMING = r"(?:the )?(?:ps5|ps4|playstation(?: 5| 4)?|xbox|nintendo switch|cable box|cable|firestick|fire stick|apple tv box|dvd player|blu ?ray)"
_INPUT_VERB = r"(?:switch|change|set|flip|turn|put|go)(?: (?:the )?(?:tv|television|roku))?(?: (?:the )?input)?(?: over)? to "


# build 294: how people actually talk to the TV → the forms the parser already knows
_EVERYDAY = [
    (re.compile(rf"^(?:put|throw|stick) (?:the )?({_STREAMING}) on(?P<tv> (?:the )?(?:tv|television|roku))?$"), r"open \1\g<tv>"),
    (re.compile(rf"^(?:put on|throw on|pull up|stick on) (?:the )?({_STREAMING})(?: app)?$"), r"open \1"),
    (re.compile(r"^(?:put|turn|switch|flip) (?:the |my )?(tv|television|roku) (?:back )?on$"), r"turn on the \1"),
    (re.compile(r"^(?:make|get) it (?:a (?:bit|little) )?(louder|quieter|softer)$"), r"\1"),
    (re.compile(r"^crank it(?: up)?$"), "volume up 3"),
    (re.compile(r"^(?:quiet|turn) down the (tv|television|roku)$"), r"turn the \1 down"),
    (re.compile(r"^mute (?:it|that|this)$"), "mute"),
    # build 364: "pause it", "hit pause", "press play", "pause the show" went to the AI, which can't press anything
    (re.compile(r"^(?:hit |press |push )?(pause|unpause|resume)(?: (?:it|that|this|the (?:show|movie|game|episode|video)))?$"), r"\1"),
    (re.compile(r"^(?:hit|press|push) (?:the )?play(?: button)?$"), "resume"),
    (re.compile(r"^(?:hit|press|push) (?:the )?pause(?: button)?$"), "pause"),
    # never bare "play": a Roku has one play/pause button, so "play" during a show would PAUSE it
    (re.compile(r"^what(?:'?s| is) playing(?: right now| now)?(?: on the (?:tv|television|roku))?$"), "what's on the tv"),
    # build 335: "i want to watch netflix", "let's watch youtube", "can you put on hulu"
    (re.compile(rf"^(?:i (?:want|wanna|would like) to watch|i wanna watch|let'?s watch|let me watch|"
                rf"(?:can|could) you (?:put on|open|play)|please (?:put on|open|play)) (?:the )?({_STREAMING})(?: app)?"
                rf"(?: on the (?:tv|television|roku))?(?: please)?$"), r"open \1"),
    # build 320: everyday words from the TV probe
    (re.compile(rf"^(?:put|throw|stick) ({_GAMING}) on$"), r"switch to \1"),  # switches the TV's input only
    (re.compile(r"^(?:lower|drop|bring down|bring) (?:the )?(?:volume|sound)(?: down)?(?: (?:a (?:bit|little|touch)))?$"),
     "volume down"),
    (re.compile(r"^(?:raise|bring up) (?:the )?(?:volume|sound)(?: up)?(?: (?:a (?:bit|little|touch)))?$"), "volume up"),
    (re.compile(rf"^(?:close|exit|quit|leave|get out of|back out of) (?:the )?({_STREAMING})(?: app)?$"), "go home"),
    # build 388: the arrows and the plain buttons, said like a person — "press down 3 times", "hit back", "go home screen"
    (re.compile(r"^(?:press|hit|push|tap|click) (?:the )?(up|down|left|right)(?: arrow| button| key)?"
                r"(?: on the (?:tv|remote|roku))?( \d{1,2} times| (?:once|twice|two times|three times))?$"), r"arrow \1\2"),
    (re.compile(r"^(?:go|move) (up|down|left|right)( one| \d{1,2})?(?: on the (?:tv|roku))?$"), r"arrow \1\2"),
    (re.compile(r"^arrow (up|down|left|right)( \d{1,2}(?: times)?| once| twice)?$"), r"arrow \1\2"),
    (re.compile(r"^(?:press|hit|push|tap|click) (?:the )?back(?: button| key)?(?: on the (?:tv|remote|roku))?$"), "go back"),
    (re.compile(r"^(?:press|hit|push|tap|click) (?:the )?home(?: button| key)?(?: on the (?:tv|remote|roku))?$|"
                r"^(?:go|take me|bring me|head|get me)(?: back)? to (?:the )?home(?: screen| page)?(?: on the (?:tv|roku))?$"),
     "go home"),
    (re.compile(r"^(?:hit|push|tap|click) (?:the )?(?:ok|select)(?: button| key)?(?: on the (?:tv|remote|roku))?$"),
     "press ok"),
    # build 387: the remote's ↺ instant-replay button — "go back 10 seconds", "replay that", "rewind a bit"
    # build 391: "go back a bit" / "back up a little" are also how people ask BRAVO to re-explain — the TV only when
    # they say seconds, or use a TV word (rewind / skip back / jump back), or name the TV
    (re.compile(r"^(?:rewind|go back|skip back|back up|jump back) (?:\d{1,2}|a few|a couple(?: of)?|ten|fifteen|"
                r"twenty|thirty) ?(?:seconds?|secs?)(?: on (?:the )?(?:tv|roku))?$|"
                r"^(?:rewind|skip back|jump back) a (?:bit|little|touch)(?: on (?:the )?(?:tv|roku))?$|"
                r"^(?:go back|back up) a (?:bit|little|touch) on (?:the )?(?:tv|roku)$|"
                r"^replay (?:that|it|the last (?:bit|part|few seconds))$|^instant replay$"), "instant replay"),
    # build 435: "skip ahead a bit", "fast forward a little" → ⏩; "shut the tv up" → mute
    (re.compile(r"^(?:fast ?forward|skip ahead|skip forward|jump ahead) a (?:bit|little|touch)(?: on (?:the )?(?:tv|roku))?$"),
     "fast forward"),
    (re.compile(r"^(?:shut|hush) (?:the tv|the roku|the tv sound) up$|^(?:shut|hush) up the tv$|^silence the tv$"), "mute"),
]
# build 320: things a Roku can't do as asked — say so plainly instead of guessing (or going to the AI)
_CANT = [
    (re.compile(r"^(?:set |turn |put )?(?:the )?(?:volume|sound)(?: to| at)? (\d{1,3})(?: percent|%)?$"),
     "🔊 A Roku can't jump to a set volume — I can only press volume up or down. Say “volume up 5” or “volume down 3”."),
    (re.compile(r"^(?:rewind|go back|skip back|back up|jump back) (?:\d{1,3}|a few|a couple(?: of)?) ?(?:seconds?|secs?|minutes?|mins?)$"),
     "⏪ I can't skip back a set time. “rewind” presses ⏪ (it scans backwards — press ▶ “play” to stop)."),
    # build 435: a Roku has no jump-forward button — say so instead of guessing
    (re.compile(r"^(?:fast ?forward|skip(?: ahead| forward)?|jump ahead) (?:\d{1,3}|a few|a couple(?: of)?|ten|fifteen|twenty|"
                r"thirty) ?(?:seconds?|secs?|minutes?|mins?)(?: on (?:the )?(?:tv|roku))?$"),
     "⏩ I can't skip ahead a set time — a Roku has no jump-forward button. “fast forward” presses ⏩ (it scans "
     "forward — say “play” to stop)."),
]
_GAME = re.compile(r"^(?:put|turn|throw|get|pull) (?:on )?the (?:game|match|fight|race)(?: on)?(?: on the tv)?$")


def _everyday(t: str) -> str:
    for rx, to in _EVERYDAY:
        if rx.match(t):
            return rx.sub(to, t)
    return t


def _console(name: str) -> str:
    """One name per box: 'the playstation 5' / 'ps5' → 'ps5'."""
    n = re.sub(r"^the ", "", name.strip())
    n = {"playstation": "ps5", "playstation 5": "ps5", "playstation 4": "ps4", "cable": "cable box",
         "fire stick": "firestick", "bluray": "blu ray"}.get(n, n)
    return n


_SAY = {"ps5": "the PS5", "ps4": "the PS4", "xbox": "the Xbox", "nintendo switch": "the Switch"}
INPUT_ASK_WINDOW = 5 * 60  # "switch to the ps5" → "which HDMI?" → "hdmi 2" within 5 min = remember it


def _input_cmd(t: str) -> str:
    """'switch to hdmi 2' → 'hdmi 2' (opened like an app); 'switch to the ps5' → 'ask:…' (which HDMI?); '' if not an input change."""
    t = re.sub(r"\s+(?:on|for) (?:the |my )?(?:tv|television|roku)$", "", t)
    m = re.match(rf"^(?:{_INPUT_VERB}|(?:the )?input |(?:tv|television|roku) (?:to |on )?)?hdmi ?([1-4])(?: input)?$", t)
    if m:
        return f"hdmi {m.group(1)}"  # a Roku TV lists its inputs as apps (tvinput.hdmiN), renamed or not
    if re.match(rf"^{_INPUT_VERB}hdmi(?: input)?$|^(?:change|switch) (?:the )?input$", t):
        return "ask:Which HDMI number? Say “switch to HDMI 1” (it's printed next to the plug on the back of the TV)."
    g = re.match(rf"^(?:{_INPUT_VERB}|put on |turn on |put the tv on )({_GAMING})$", t)
    if g:
        return "console:" + _console(g.group(1))
    r = re.match(rf"^(?:the |my )?({_GAMING}) (?:is|'s|goes) (?:on|in|plugged into|plugged in to|hooked (?:up )?to|connected to) "
                 r"(?:the )?(?:tv'?s )?hdmi ?([1-4])$", t)
    if r:
        return f"remember:{_console(r.group(1))}:{r.group(2)}"
    return ""


def _pick_device(t: str, tvs: list[dict]) -> tuple[dict | None, bool]:
    """(device, mentioned): the TV the message refers to. A device's own name wins."""
    for d in sorted(tvs, key=lambda d: -len(d.get("name", ""))):
        nm = _clean(d.get("name", ""))
        if nm and re.search(rf"\b{re.escape(nm)}\b", t):
            return d, True
    mentioned = any(re.search(rf"\b{w}\b", t) for w in _GENERIC)
    if not mentioned:
        return None, False
    m = _PLACE.search(t)  # "the TV in the kitchen" → the one named Kitchen TV
    if m:
        place = m.group(1).replace(" ", "")
        hits = [d for d in tvs if place in _clean(d.get("name", "")).replace(" ", "")]
        if len(hits) == 1:
            return hits[0], True
    return (tvs[0] if len(tvs) == 1 else None), True


def _repeat(t: str) -> int:
    m = re.search(r"\b(\d{1,2})\b", t)
    if m:
        return max(1, min(MAX_REPEAT, int(m.group(1))))
    for w, n in _NUM.items():
        if re.search(rf"\b{w}\b", t):
            return n
    return 1


_LAUNCH_RE = re.compile(r"^(?:open|launch|start|watch|play|put on|go to|turn on|put|"
                        r"(?:switch|change|turn|set|flip)(?: the \w+)? to|put(?: the \w+)? on)\s+(.+)$")
_FILLER = r"\b(?:on|the|app|channel|tv|television|roku|telly|my|up)\b"


def _launch_query(t: str, tvs: list[dict]) -> str:
    """'watch youtube on the tv' -> 'youtube'; '' if this isn't an open-an-app command."""
    m = _LAUNCH_RE.match(t)
    if not m:
        return ""
    q = m.group(1)
    for d in tvs:
        nm = _clean(d.get("name", ""))
        if nm:
            q = re.sub(rf"\b{re.escape(nm)}\b", " ", q)
    # "the office on netflix (on the tv)" → the app is Netflix; a Roku can't search inside it for the show
    q = re.sub(r"\s+(?:on|in) (?:the |my )?(?:tv|television|roku|telly)\s*$", "", q.strip())
    q = re.sub(r"\s+(?:on|in)(?: the| my)?\s*$", "", q)  # what's left once the TV's own name is cut out
    two = re.match(r"^(.+?) (?:on|in) (\w+(?: \w+)?)$", q)
    if two and not re.search(r"\b(?:and|then|also)\b", two.group(1)):
        q = two.group(2)
    q = re.sub(r"\s+", " ", re.sub(_FILLER, " ", q)).strip()
    if (q in ("", "home", "home screen", "back", "mute", "unmute", "pause", "play", "off", "it",
              "the show", "the movie", "show", "movie", "something", "music")
            or len(q.split()) > 3 or re.search(r"\b(?:and|then|also)\b", q)):
        return ""  # app names are short; a long phrase is a sentence for the AI, not an app
    return q


# a message that ASKS something must never switch the TV
_QUESTION = re.compile(r"^(?:is|are|was|were|did|does|do|how|why|when|where|who|which|has|have|"
                       r"should|shall|what|whats|what's)\b")


# "in 5 minutes", "at 10", "tonight", "later" — a timed command must never run right now
_LATER = re.compile(r"\b(?:in (?:a|an|\d+|\w+) (?:min|mins|minute|minutes|hour|hours|hr|hrs|sec|seconds)|"
                    r"at (?:midnight|noon)|at \d{1,2}(?::\d\d)?(?: ?(?:am|pm|a\.m\.|p\.m\.|o'?clock))?|later|tonight|tomorrow|"
                    r"before bed|after (?:this|the)|"
                    r"when (?:it|this|the)|until|for (?:a|an|\d+|\w+) (?:min|mins|minutes|hour|hours))\b")


def _tv_token(t: str, tvs: list[dict]) -> str:
    """Replace the TV's name / 'the tv' with ztvz so 'tv off' style commands can be exact."""
    for d in sorted(tvs, key=lambda d: -len(d.get("name", ""))):
        nm = _clean(d.get("name", ""))
        if nm:
            t = re.sub(rf"\b{re.escape(nm)}\b", "ztvz", t)
    t = re.sub(r"\b(?:the |my )?(?:tv|television|roku|telly)\b", "ztvz", t)
    t = re.sub(r"\b(?:the |my )ztvz\b", "ztvz", t)
    return re.sub(r"(?:\bztvz\b ?)+", "ztvz ", t).strip()


_AND = re.compile(r"^(.+?),? (?:and then|and|then|& then|&) (.+)$")


def parse(text: str, devices: list[dict]) -> dict | None:
    """{'device', 'action', 'repeat'} / {'ask': '...'} for a clear TV command; None otherwise.
    Build 389: two TV commands in one message — "turn the TV on and open Netflix" — run one after the other, but
    only when BOTH halves are clear TV commands on the same TV (else it's left exactly as before)."""
    out = _parse_two(text, devices)
    m = _AND.match(_clean(text))
    first = _parse_one(m.group(1), devices) if m and not out else None
    if (out and out.get("device") or first and first.get("device")) and _LATER.search(_clean(text)) \
            and not _QUESTION.match(_clean(text)):
        # build 410: "mute the TV at midnight" pressed Mute right away. BRAVO can't time a button press, so it
        # presses nothing and says so — the owner can set a reminder instead.
        return {"ask": LATER_SAY}
    return out


LATER_SAY = ("I can't time TV commands yet, so I didn't do anything. Say it again when you want it done "
             "(e.g. “turn off the TV”), or set a reminder: “remind me at 11:59pm to mute the TV”.")


def _parse_two(text: str, devices: list[dict]) -> dict | None:
    m = _AND.match(_clean(text))
    if m:
        first = _parse_one(m.group(1), devices)
        if first and first.get("device") and first.get("action") not in ("status",):
            name = first["device"].get("name", "the tv")
            second = _parse_one(m.group(2), devices) or _parse_one(f"{m.group(2)} on {name}", devices)
            if (second and second.get("device") and second["device"].get("id") == first["device"].get("id")
                    and second.get("action") not in ("status",) and _known_app(first) and _known_app(second)):
                return {"device": first["device"], "action": "steps", "steps": [first, second], "repeat": 1}
    return _parse_one(text, devices)


def _known_app(cmd: dict) -> bool:
    """Build 390: in a two-part message an "app" must be a real one — "go home and play with the kids" is not
    Home + an app called "with kids", and "pause it and go to the bathroom" isn't an app called "bathroom"."""
    if cmd.get("action") != "launch":
        return True
    q = (cmd.get("app") or "").strip()
    return bool(re.fullmatch(rf"(?:{_STREAMING})|hdmi [1-4]|{_GAMING}", q) or q in _APP_ALIAS)


def _parse_one(text: str, devices: list[dict]) -> dict | None:
    t = _everyday(_clean(text))
    if not t or len(t.split()) > MAX_WORDS:
        return None
    tvs = [d for d in devices if d.get("protocol") == "roku"]
    for rx, say in _CANT:
        if tvs and rx.match(t):
            return {"ask": say}
    if tvs and _GAME.match(t):  # "put the game on" — which app has it is the owner's call, not a guess
        return {"ask": "Which app has the game — ESPN, YouTube TV, Fox Sports, Peacock…? Say e.g. “open ESPN on the "
                       "TV” and I'll put it on."}
    dev, mentioned = _pick_device(t, tvs)
    if not mentioned and len(tvs) == 1 and _input_cmd(t):  # "switch to hdmi 2": only a TV has HDMI inputs
        dev, mentioned = tvs[0], True
    if not mentioned and len(tvs) == 1 and _BARE_APP.match(t.replace("disney+", "disney plus")):
        dev, mentioned = tvs[0], True
    if not mentioned and tvs and _BARE_REMOTE.match(t):
        # the whole message is a remote button ("pause", "volume up 3", "mute") and the owner has a TV:
        # the TV is the only thing it can mean. Never power (could be anything), never with 0 TVs.
        dev, mentioned = (tvs[0] if len(tvs) == 1 else None), True
    if not mentioned:
        return None
    if not any(_clean(d.get("name", "")) and re.search(rf"\b{re.escape(_clean(d['name']))}\b", t) for d in tvs) \
            and _elsewhere(t, tvs):
        return None  # a TV somewhere else (work, a friend's) — never press buttons on the home one
    if _QUESTION.match(t) and re.search(r"\b(?:tonight|tomorrow|later|this (?:evening|weekend|week)|"
                                        r"on (?:sunday|monday|tuesday|wednesday|thursday|friday|saturday))\b", t):
        return None  # "what's on TV tonight?" is about shows — the AI, not the TV's status
    if _NEGATED.search(_NEGATED_OK.sub(" ", t)) or _COMPLAINT.search(t):
        return None  # "don't turn off the TV", "my TV won't turn on" → never press a button
    if _EXACT_VOL.search(t) and not _QUESTION.match(t):
        return {"ask": "A Roku can't jump to an exact volume number — it only has up and down buttons, "
                       "so I didn't press anything. Say “turn the TV up 5” or “turn the TV down 5” instead."}
    if re.match(r"^(?:please )?(?:stop|kill|end) (?:the |my |that )?(?:(?!about|talking|watching|buying|using|looking)\w+ ){0,3}?(?:tv|television|roku)(?: please)?$", t):
        return {"ask": "Pause it or turn it off? Say “pause the TV” or “turn off the TV” and I'll press it."}
    inp = _input_cmd(t)
    if inp and (mentioned or len(tvs) == 1) and not _QUESTION.match(t):
        if not tvs:
            return {"ask": "You haven't added a TV yet. PC tab → 🔎 Find my Roku automatically → ＋ Add."}
        if dev is None:
            dev = tvs[0] if len(tvs) == 1 else None
        if dev is None:
            return {"ask": "Which TV — " + " or ".join(f"“{d['name']}”" for d in tvs) + "? Say its name."}
        if inp.startswith("ask:"):
            return {"ask": inp[4:]}
        if inp.startswith("console:"):
            return {"device": dev, "action": "console", "console": inp[8:], "repeat": 1}
        if inp.startswith("remember:"):
            _, box, n = inp.split(":")
            return {"device": dev, "action": "remember_input", "console": box, "hdmi": int(n), "repeat": 1}
        return {"device": dev, "action": "launch", "app": inp, "repeat": 1}
    app = _launch_query(t, tvs)
    if app:
        if not tvs:
            return {"ask": "You haven't added a TV yet. PC tab → 🔎 Find my Roku automatically → ＋ Add."}
        if dev is None:
            names = " or ".join(f"“{d['name']}”" for d in tvs)
            return {"ask": f"Which TV — {names}? Say its name, e.g. “open {app} on {tvs[0]['name']}”."}
        return {"device": dev, "action": "launch", "app": app, "repeat": 1}
    if _LATER.search(t) and not _QUESTION.match(t):
        return {"ask": LATER_SAY}
    if re.search(r"\b(?:should|what|why|which|whether)\b", t) and not _QUESTION.match(t):
        return None  # "the TV in the waiting room should play what" is a question, not a button
    if re.search(r"\b(?:and|then|also)\b", t) and not _QUESTION.match(t):
        return None  # two things at once ("turn on the TV and open Netflix") → let the AI ask
    if _QUESTION.match(t):
        # "is the TV on/off?", "what's on the TV?" → look only. Any other question → the AI.
        if (not re.search(r"\b(?:turn|switch|power|change|open|put)\b", t)
                and (re.search(r"\b(?:on|off|playing|status)$", t) or re.search(_ACTIONS[0][1], t))):
            hits = ["status"]
        else:
            return None
    else:
        tt = _tv_token(t, tvs)
        hits = [a for a, pat in _ACTIONS
                if re.search(pat, tt if a.startswith("power") else t)
                or (a.startswith("volume") and re.search(pat, tt))]
        if "back" in hits and re.search(r"\bback (?:on|off)$", t):
            hits.remove("back")             # "turn the TV back on" = power, not the Back button
        if "status" in hits:
            hits = ["status"]
    if len(hits) != 1:
        return None                              # nothing clear → let the AI handle it
    if not tvs:
        return {"ask": "You haven't added a TV yet. PC tab → 🔎 Find my Roku automatically → ＋ Add."}
    if dev is None:
        names = " or ".join(f"“{d['name']}”" for d in tvs)
        return {"ask": f"Which TV — {names}? Say its name, e.g. “{tvs[0]['name']} volume up”."}
    action = hits[0]
    rep = _repeat(t) if action in ("volume_up", "volume_down", "channel_up", "channel_down",
                                   "rewind", "fast_forward", "up", "down", "left", "right") else 1
    if rep == 1 and re.search(r"\btoo (?:loud|quiet)\b|\bcan'?t hear\b", t):
        rep = 3  # "too loud" needs more than one click
    return {"device": dev, "action": action, "repeat": rep}


_SAID = {"power_on": "turned on", "power_off": "turned off", "home": "went to the home screen",
         "back": "went back", "select": "pressed OK", "play": "play/pause pressed", "mute": "mute toggled",
         "volume_up": "volume up", "volume_down": "volume down",
         "rewind": "rewind pressed", "fast_forward": "fast-forward pressed",
         "up": "pressed ▲ up", "down": "pressed ▼ down", "left": "pressed ◀ left", "right": "pressed ▶ right",
         "replay": "jumped back a few seconds (↺ instant replay — say it again to go further back)",
         "channel_up": "channel up (antenna/Live TV only)", "channel_down": "channel down (antenna/Live TV only)"}


def run(cmd: dict, _http: Any = None, _sleep: Any = None, store: Any = None) -> str:
    """Carry out a parsed command and say plainly what happened. Never raises."""
    if "ask" in cmd:
        return cmd["ask"]
    dev, action = cmd["device"], cmd["action"]
    if action == "steps":  # build 389: "turn the TV on and open Netflix"
        outs = []
        for step in cmd["steps"]:
            out = run(dict(step, device=dev), _http=_http, _sleep=_sleep, store=store)
            outs.append(out)
            if re.search(r"couldn'?t|isn'?t answering|didn'?t|not responding|can'?t", out, re.I):
                break  # a step failed — don't carry on blind
        return "\n".join(outs)
    if action in ("console", "remember_input"):  # build 280: remember which HDMI the PS5 (etc.) is on
        box = cmd["console"]
        key = f"tv_input:{dev.get('id')}:{box}"
        who = _SAY.get(box, "the " + box)
        if action == "remember_input":
            if store is not None:
                store.set_setting(key, str(cmd["hdmi"]))
            return (f"📺 Got it — {who} is on HDMI {cmd['hdmi']}. Next time just say “switch to {box}”. "
                    "(I only switch the TV's input — I don't control the console.)")
        saved = store.get_setting(key, "") if store is not None else ""
        if saved:
            out = run({"device": dev, "action": "launch", "app": f"hdmi {saved}", "repeat": 1}, _http=_http, _sleep=_sleep)
            return out + f" ({who} is on HDMI {saved} — if that's changed, say “{box} is on HDMI 3”.)"
        if store is not None:
            import time as _t
            store.set_setting("tv_input_pending", f"{dev.get('id')}|{box}|{_t.time():.0f}")
        return (f"Which HDMI is {who} plugged into? Say “HDMI 1” (or 2, 3, 4 — it's printed next to the plug on the TV) "
                "and I'll switch to it and remember it. I switch the TV's input; I don't control the console itself.")
    name, host = dev.get("name", "TV"), dev.get("host", "")
    if action == "status":
        try:
            info = smarthome.roku_info(host, _http=_http)
        except Exception as e:  # noqa: BLE001
            return (f"📺 {name}: {smarthome.roku_problem(e)}" if smarthome.roku_problem(e) else
                    f"📺 {name} isn't answering. Is it plugged in and on the Wi-Fi?")
        if info.get("power") != "PowerOn":
            return f"📺 {name} is in standby (screen off)."
        try:
            app = smarthome.roku_active_app(host, _http=_http)
        except Exception:  # noqa: BLE001
            app = ""
        return f"📺 {name} is on" + (f", showing {app}." if app else ".")
    if action == "launch":
        try:
            apps = smarthome.roku_apps(host, _http=_http)
        except Exception as e:  # noqa: BLE001
            return (f"📺 {name}: {smarthome.roku_problem(e)}" if smarthome.roku_problem(e) else
                    f"📺 {name} isn't answering. Is it plugged in and on the Wi-Fi?")
        q = cmd.get("app", "")
        app = smarthome.match_app(q, apps) or (smarthome.match_app(_APP_ALIAS[q], apps) if q in _APP_ALIAS else None)
        if not app and re.match(r"^hdmi [1-4]$", q) and not any(a["id"].startswith("tvinput.") for a in apps):
            # build 292: a Roku stick/box has no inputs to switch — "Installed: YouTube" was no help
            return (f"📺 {name} doesn't have HDMI inputs BRAVO can switch — that's a Roku stick or box, not a Roku TV. "
                    "Switch inputs with the TV's own remote.")
        if not app:
            some = ", ".join(a["name"] for a in apps[:8])
            return (f"📺 Couldn't find “{cmd.get('app', '')}” on {name}."
                    + (f" Installed: {some}." if some else ""))
        said = "📺 " + smarthome.roku_launch(dev, app, _http=_http)["message"]
        m = re.match(r"^hdmi ([1-4])$", q)
        if m and store is not None:  # answering "which HDMI is the PS5 on?" → remember it
            import time as _t
            pend = (store.get_setting("tv_input_pending", "") or "").split("|")
            if len(pend) == 3 and pend[0] == str(dev.get("id")) and _t.time() - float(pend[2]) < INPUT_ASK_WINDOW:
                store.set_setting(f"tv_input:{pend[0]}:{pend[1]}", m.group(1))
                store.set_setting("tv_input_pending", "")
                said += f" I'll remember {_SAY.get(pend[1], 'the ' + pend[1])} is on HDMI {m.group(1)}."
        return said
    done = 0
    for _ in range(cmd.get("repeat", 1)):
        r = smarthome.control(dev, action, _http=_http)
        if not r["ok"]:
            msg = r["message"] if r["message"].startswith(f"Couldn't reach {name}") else f"{name}: {r['message']}"
            return f"📺 {msg}" + (f" ({done} sent before that.)" if done else "")
        done += 1
    times = f" ×{done}" if done > 1 else ""
    if action in ("power_on", "power_off"):  # never claim the screen changed without reading it back
        seen = smarthome.check_power(host, action == "power_on", _http=_http, _sleep=_sleep)
        if seen == "yes":
            return f"📺 {name}: {_SAID[action]}. ✓ (checked)"
        if seen == "no":
            return (f"📺 {name}: I pressed power, but it still reports "
                    f"{'standby' if action == 'power_on' else 'on'}. Try again in a moment"
                    + (" — Roku sticks and boxes can't switch the TV itself off." if action == "power_off" else "."))
        return f"📺 {name}: power {'on' if action == 'power_on' else 'off'} sent — this one doesn't report power, so I can't confirm."
    return f"📺 {name}: {_SAID.get(action, action)}{times}. ✓"
