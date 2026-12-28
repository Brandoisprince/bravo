"""Tidy everyday typing and voice-dictation slips before chat decides who answers (build 268).

Only the ROUTING sees the tidied text — chat history and the AI keep exactly what the owner typed.
Every fix here is narrow on purpose: a slip that's obviously a slip, never a guess at meaning."""
from __future__ import annotations

import re

_UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                     "fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_TENS = {w: 10 * i for i, w in enumerate("_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()) if w != "_"}
_NUMW = r"(?:" + "|".join(sorted(list(_UNITS) + list(_TENS), key=len, reverse=True)) + r")"


def _words_to_int(words: str) -> int | None:
    n = 0
    for w in re.split(r"[\s-]+", words.strip()):
        if w in _UNITS:
            n += _UNITS[w]
        elif w in _TENS:
            n += _TENS[w]
        elif w == "and":
            continue
        else:
            return None
    return n


def _money_words(m: re.Match) -> str:
    """"four thousand" → 4000, "twenty five hundred" → 2500, "six grand" → 6000."""
    head, scale = m.group(1), m.group(2)
    n = _words_to_int(head)
    if n is None:
        return m.group(0)
    return str(n * (100 if scale == "hundred" else 1000))


_FIXES = [
    (r"\s+([?!.,])", r"\1"),                                  # "what time is it ?" → "what time is it?"
    (r"^(?:ok(?:ay)?|so|um+|uh+|hey|yo)[, ]+", ""),            # "ok what's on my list"
    (r"\bt\.\s?v\.?(?=\s|$|[?!.,])", "tv"),                   # "the t.v."
    (r"\bturn of\b(?= (?:the |my |that )?(?:tv|television|roku|lights?|lamp|fan|it)\b)", "turn off"), (r"\b(tv|television|it) of\b(?=[?!.]?$)", r"\1 off"),
    (r"\bto day\b", "today"), (r"\bto morrow\b", "tomorrow"),
    (r"\bwhat'?s do\b", "what's due"), (r"\bwhats\b", "what's"),
    (r"\bto-do-list\b", "to-do list"),
    (r"\bpayed\b", "paid"), (r"\b(?:has|have) paid(?=(?: me| us| up| in full| the (?:invoice|bill))?[?!.]?$)", "paid"),
    (r"\bwho owe me\b", "who owes me"),
    # build 308: texting short forms for WHEN — "tmrw 3pm" was saved as TODAY at 3pm
    (r"\b(?:tmrw|tmr|tmw|2moro|2morrow|2mrw|tomorow|tommorow|tommorrow)\b", "tomorrow"),
    (r"\s@ ?(?=\d)", " at "),
    # "fri at 9" / "sat 10am" → "on friday at 9" — a short day name only right before a time ("sat down" stays)
    (r"\b(?:on )?(mon|tues?|weds?|thu|thur|thurs|fri|sat|sun)\b(?= (?:at )?\d{1,2}(?::\d\d)?(?: ?[ap]\.?m\.?)?\b)",
     lambda m: "on " + {"mon": "monday", "tue": "tuesday", "tues": "tuesday", "wed": "wednesday", "weds": "wednesday",
                        "thu": "thursday", "thur": "thursday", "thurs": "thursday", "fri": "friday", "sat": "saturday",
                        "sun": "sunday"}[m.group(1).lower()]),
    # build 293: everyday ways money arrives → "paid" (only with an amount for sent/gave — "Ace sent the plans")
    # never when YOU paid out ("I gave the supplier 500", "I sent 500") or it's not money ("sent me 3 photos")
    (r"(?<!\bi )(?<!\bwe )\b(?:zelle?d|venmo(?:e)?d|cash ?app(?:p)?ed)(?= (?:me|us)\b)", "paid"),
    (r"(?<!\bi )(?<!\bwe )\b(?:sent|gave|wired|e-?transferred)(?: me| us)?"
     r"(?= \$?\d[\d,]*(?:\.\d\d)?k?(?: (?:today|yesterday|for .+|on .+))?[.!]?$)", "paid me"),
    (r"^i'?m done with\b", "done with"), (r"^(?:i )?finished with\b", "done with"), (r"^i(?:'?m| am) finished with\b", "done with"),
    (r"^(?:i |we )?(?:just )?(?:finished|completed|wrapped up)\s+(?!with\b)", "done with "),
    (r"\b(volume (?:up|down)) (\d+) times\b", r"\1 \2"),
    (r"\b(" + _NUMW + r"(?:[\s-]+" + _NUMW + r")*) (hundred|thousand|grand)\b", None),
]


# build 339: how people type on a phone — "Hey bravo, …", "…👍", "Who owes me??", "Play Netflix.", "… please"
_EDGES = [
    (re.compile(r"^(?:(?:hey|hi|hello|yo|ok|okay) )?bravo[,:!.]?\s+", re.I), ""),
    (re.compile(r"\s*[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]+\s*$"), ""),   # trailing emoji
    (re.compile(r"\s*([?!.])[?!.]+$"), r"\1"),                                    # "??" / "?!" / "!!!" → one
    (re.compile(r"(?<=\w)\s*,?\s+please[.!?]?$", re.I), ""),                       # "… please"
    (re.compile(r"(?<!\.[a-zA-Z])(?<=[a-zA-Z]{2})\.$"), ""),                       # one full stop (not "p.m.")
]


def tidy(text: str) -> str:
    t = " ".join(str(text).split())
    if t and not re.fullmatch(r"[\W_]+", t):  # a message that's only an emoji stays as it is
        for rx, to in _EDGES:
            t = rx.sub(to, t).strip()
    for pat, to in _FIXES:
        if to is None:
            t = re.sub(pat, _money_words, t, flags=re.I)
        else:
            t = re.sub(pat, to, t, flags=re.I)
    return t.strip()
