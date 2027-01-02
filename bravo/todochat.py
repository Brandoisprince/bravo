"""To-dos by chat — "add call the supplier to my to-do list", "remind me to order drywall",
"what's on my to-do list?". A fixed parser (no AI): works with no brain set up, and only ever adds
to or reads the owner's own list (nothing is sent anywhere, nothing is deleted)."""
from __future__ import annotations

import json
import re
import time
from typing import Any

MAX_WORDS = 40
_LIST = r"(?:to-?do|todo|to do)(?: list)?s?|list|tasks?"
_ADD = [
    re.compile(rf"^(?:please )?(?:add|put|stick|write down) (.+?) (?:to|on|onto|in) (?:my|the) (?:{_LIST})$"),
    re.compile(rf"^(?:please )?(?:add|put) (?:to|on) (?:my|the) (?:{_LIST})[:,]? (.+)$"),
    re.compile(r"^(?:to-?do|todo) ?[:\-–—] ?(.+)$"),      # "todo apps you recommend" is a question
    re.compile(r"^(?:new task|add (?:a )?task)[:,]? (.+)$"),
    re.compile(r"^(?:please )?remind me to (.+)$"),
    re.compile(r"^(?:please )?(?:don'?t let me forget|make sure i) (?:to )?(.+)$"),
]
# "don't forget to include tax" / "remind me of what you said" are for the AI — a to-do only when it names a time
_ADD_TIMED = [
    re.compile(r"^(?:please )?(?:don'?t|do not) forget to (.+)$"),
    re.compile(r"^i (?:need|have|gotta|got|must) (?:to )?remember to (.+)$"),
    re.compile(r"^(?:please )?remind me (?:about|of) (.+)$"),  # "remind me of the price you said" → the AI
    # "follow up with Bob Smith next week" — only with a time; "call Bob" alone is not a to-do
    re.compile(r"^(?:i (?:need|have|gotta|got|should) (?:to )?)?((?:follow up|check in|check back|circle back|"
               r"call back|call|text|email|get back to|go see|meet|stop by) .+)$"),
]
_DUE_SHOW = re.compile(r"^(?:what(?:'?s| is)|anything|is anything|whats) due(?: today| now| soon)?\??$"
                       r"|^what(?:'?s| is) (?:due|coming up) (?:today|on my (?:to-?do|todo|to do)(?: list)?)\??$")
_DAYW = r"(tomorrow|this week|(?:(?:this|next|on) )?(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday))"
_DAY_SHOW = re.compile(  # "what do I have tomorrow?", "what's on for Friday", "anything due next Monday?" (build 262)
    r"^(?:so |and )?(?:what(?:'?s| is| do i have| have i got| is there)|whats|anything|is anything|"
    r"what(?:'?s| is) (?:my day|the day) (?:look(?:ing)?|like)(?: like)?)"
    r"(?: (?:on|due|planned|happening|coming up|scheduled|going on|for|left))*(?: for)? " + _DAYW + r"\??$"
    # build 315: "how's my week looking", "what's my week look like", "what's coming up", "anything coming up"
    r"|^(?:so )?(?:how(?:'?s| is| does)|what(?:'?s| is| does)) (?:my |the )?(week)(?: ahead)? look(?:ing|s)?(?: like)?\??$"
    r"|^(?:so )?(?:how(?:'?s| is| does)|what(?:'?s| is| does)) (?:my )?" + _DAYW + r" look(?:ing|s)?(?: like)?(?: for me)?\??$"
    r"|^(?:what(?:'?s| is)|anything|is anything|whats) (?:coming up|on deck|ahead)(?: for me)?(?: this (week))?\??$")
_SHOW = re.compile(rf"^(?:what(?:'?s| is) on |show(?: me)? |read(?: me)? |check )(?:my|the) (?:{_LIST})"
                   r"(?: for today| today)?\??$|^what do i (?:have|need|gotta|got) (?:to )?do(?: today)?\??$|^my (?:to-?dos?|todo list)\??$"
                   rf"|^what(?:'?s| is| are) (?:my (?:{_LIST})|the (?:to-?do|todo|to do)(?: list)?s?)(?: for today| today)?\??$"
                   r"|^(?:my |the )?(?:to-?do|todo|to do)(?: list)?s?\??$"
                   # build 213 — how people actually ask
                   r"|^what(?:'?s| is) (?:left|still open|left on my (?:list|plate))(?: to do)?(?: today)?\??$"
                   r"|^what(?:'?s| is) on my plate(?: today| for today| this week)?\??$"
                   r"|^how (?:many|much) (?:things |stuff |items |to-?dos )?(?:is |are |do i have )?(?:left |on my (?:list|plate|to-?do list))"
                   r"(?: to do)?(?: today)?\??$|^what (?:else )?(?:do i|have i) (?:still )?(?:got|have) (?:left )?to do(?: today)?\??$"
                   r"|^(?:what am i|what should i be) (?:working on|doing)(?: today| next)?\??$"
                   r"|^how many (?:(?:things|items|to-?dos|tasks) )?(?:is |are |do i have )?"
                   r"(?:left|still open|left on my (?:list|plate|to-?do list))(?: to do)?(?: today)?\??$"
                   r"|^how much (?:stuff )?is (?:left|still) on my (?:list|plate|to-?do list)\??$")
# build 345: "what's next" / "what should I do first" → the one most urgent to-do (not "what's next on the tv")
_NEXT = re.compile(r"^(?:ok(?:ay)? |so |alright )?(?:what(?:'?s| is)|whats) (?:my )?next(?: (?:task|job|thing|thing to do|"
                   r"on (?:my|the) (?:list|to-?do(?: list)?)))?(?: (?:today|now))?$|"
                   r"^(?:ok(?:ay)? |so |alright )?what (?:should|do|shall) i (?:do|tackle|work on|start(?: with| on)?) "
                   r"(?:first|next|now)(?: today)?$|"
                   r"^what(?:'?s| is) (?:first|top) on (?:my|the) (?:list|to-?do(?: list)?)$|"
                   r"^what(?:'?s| is) the plan (?:for )?today$", re.I)
_OVERDUE = re.compile(r"^(?:so )?(?:what(?:'?s| is| are)|whats|anything|is anything|any(?:thing)? (?:to-?dos? )?)"
                      r" ?(?:overdue|late|past due|behind)(?: on my (?:list|to-?do list))?\??$"
                      r"|^what am i (?:late|behind) on\??$|^(?:what|which) (?:to-?dos?|tasks|things) (?:are|is) (?:overdue|late)\??$")
_ACT = (r"(?:buy|call|get|grab|order|pick up|drop off|email|text|pay|book|fix|send|check|schedule|return|"
        r"renew|file|clean|finish|ship|mail|print|sign|quote|measure|install|replace|meet|visit|follow up|"
        r"phone|ring|cancel|collect|deposit|invoice|bill)")
_ADD_BARE = re.compile(rf"^(?:please )?add ({_ACT} (?!.*\b(?:to|in|on|into|onto) (?:the|my|this|that|his|her|their|our|"
                       r"your) (?:estimate|invoice|quote|proposal|bid|letter|email|message|draft|doc|document|contract|"
                       r"pitch|list of|section|page|post|listing)\b).+)$")
_PROFIT = re.compile(r"^(?:so )?(?:what(?:'?s| is| was) (?:my |the )?(?:profit|net|bottom line)|how much (?:profit|did i (?:net|clear|keep|profit))(?: (?:did i|have i) (?:make|made))?|"
                     r"(?:am i|are we) (?:making|losing) money|did (?:i|we) (?:make|lose) money|"
                     r"(?:what|how much) did i (?:keep|clear|net)|(?:my )?profit)"
                     r"(?: (?:this|last) month| so far(?: this month)?| for (?:this|last) month)?$")
_WHEN = re.compile(r"\b(?:tomorrow|tonight|today|later|at \d{1,2}(?::\d\d)?(?: ?[ap]m)?|in \d+ "
                   r"(?:min|minutes|hours?|days?)|on (?:mon|tues|wednes|thurs|fri|satur|sun)day|next week)\b")


def _clean(text: str) -> str:
    t = (text or "").strip().replace("’", "'")
    t = re.sub(r"^(?:hey |ok |okay )?bravo[,:]?\s*", "", t, flags=re.I)
    return re.sub(r"\s+", " ", t).rstrip(" .!")


_DONE = [
    re.compile(r"^(?:done|finished|completed)[:,] (.+)$"),
    re.compile(r"^(?:mark|tick|check off|cross off) (.+?)(?: as)? (?:done|complete|completed|finished|off)$"),
    re.compile(rf"^(?:tick|check|cross) off (.+?)(?: (?:on|from) (?:my|the) (?:{_LIST}))?$"),
    re.compile(rf"^(?:remove|take|delete|erase|scratch) (.+?) (?:from|off) (?:my|the) (?:{_LIST})$"),
    # build 212 — everyday ways to say it; all loose (no match on the list → the AI answers instead)
    re.compile(r"^(?:i'?m |we'?re )?(?:all )?(?:done|finished) with (.+)$"),
    re.compile(r"^(?:i |we )?(?:just )?(?:finished|completed|wrapped up) (.+)$"),
    re.compile(r"^(.+?)(?: is|'s| are) (?:all )?(?:done|finished|taken care of|handled|sorted)$"),
    # build 314: "done calling the inspector", "done the drywall order", "drywall done", "got the drywall ordered"
    re.compile(r"^(?:i'?m |we'?re )?(?:all )?(?:done|finished) (?!with |for |here|now|today|already|yet|it$|that$)(.+)$"),
    re.compile(r"^(?!i'?m |we'?re |i |we |all |it |that |this |get )(.+?) (?:all )?(?:done|finished|taken care of|handled|sorted)$"),
    re.compile(r"^(?:i |we )?(?:just )?got (.+? (?:ordered|called|sent|paid|booked|scheduled|picked up|dropped off|"
               r"emailed|texted|signed|filed|fixed|cleaned|delivered|installed))$"),
]
_LOOSE_DONE = (1, 2, 4, 5, 6, 7, 8, 9)
_ITEM_TAIL = r"(?: (?:reminder|to-?do|task|item))?"
_MOVE = [  # "push the supplier call to friday", "snooze the lumber", "move drywall to tomorrow at 9"
    re.compile(r"^(?:push|move|bump|reschedule|change|shift|postpone|delay) (.+?)" + _ITEM_TAIL +
               r" (?:to|till|til|until|back to|out to|for) (.+)$"),
    re.compile(r"^snooze (.+?)" + _ITEM_TAIL + r"(?: (?:for|till|until) (.+))?$"),
    # build 444: "buy screws can wait till friday", "put off the supplier call until monday", "do X on friday instead"
    re.compile(r"^(.+?)" + _ITEM_TAIL + r" can wait (?:till|til|until|to|for) (.+)$"),
    re.compile(r"^put off (.+?)" + _ITEM_TAIL + r" (?:till|til|until|to) (.+)$"),
    re.compile(r"^do (.+?)" + _ITEM_TAIL + r" (?:on )?((?:mon|tues|wednes|thurs|fri|satur|sun)day|tomorrow|next week|the \w+)"
               r"(?: (?:at|around) [\w: ]+)? instead$"),
]
# "push the inspector call back an hour", "delay the drywall 2 days" — later than it was due (build 309)
_SHIFT = re.compile(r"^(?:push|move|bump|delay|postpone|shift) (.+?)" + _ITEM_TAIL + r"(?: back| out| later)? (?:by )?"
                    r"(an?|one|two|three|four|\d{1,3}) ?(min|mins|minutes?|hours?|hrs?|days?)(?: later| back)?$")
# build 311: repeating reminders by chat — stop one, skip the next one, list them
_RTAIL = r"(?: (?:reminders?|repeating|repeats?|every (?:week|day|month|monday|tuesday|wednesday|thursday|friday|saturday|sunday)))?"
_REPEAT_STOP = re.compile(
    r"^(?:please )?(?:(?:stop|quit|end|turn off|cancel)(?: reminding me (?:to |about )?| repeating | repeat | the | my | )|"
    r"don'?t (?:repeat |remind me (?:to |about )?(?:every \w+ )?))"
    r"(?:monday |tuesday |wednesday |thursday |friday |saturday |sunday |weekly |daily |monthly )?(.+?)" + _RTAIL + r"$|"
    r"^no more (.+?)" + _RTAIL + r"$")
_REPEAT_SKIP = re.compile(r"^skip (?:this week'?s|this month'?s|today'?s|the next|next|this) (.+?)" + _RTAIL + r"$|"
                          r"^skip (.+?) (?:this week|this month|today|this time|once)$")
_REPEAT_LIST = re.compile(r"^(?:what|which)(?: reminders| to-?dos)? (?:repeats?|are repeating|come back)|"
                          r"^(?:show|list|what are)(?: me)? (?:my |the )?(?:repeating|recurring|repeat) (?:reminders|to-?dos|tasks)$")


def _repeating_hits(store: Any, q: str) -> list[dict]:
    q = re.sub(r"\b(?:reminder|reminders|to-?do|task)\b", "", q).strip()
    return [h for h in find(store, q) if h.get("repeat")] if q else []


_SHIFT_N = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4}
# every word in a move's "to …" must be a time word before the ⏰-box reader may use it ("to bay 3" is a place)
_TIME_WORDS = set("""at on by in next this the a an of to after before around about tomorrow today tonight morning afternoon
evening night noon midday midnight eod end day week weekend lunch am pm monday tuesday wednesday thursday friday saturday
sunday mon tue tues wed weds thu thur thurs fri sat sun tmrw tmr hour hours hr hrs min mins minute minutes january february
march april may june july august september october november december jan feb mar apr jun jul aug sep sept oct nov dec""".split())


def _move_due(words: str) -> float | None:
    from . import when
    if re.match(r"^the (?:\d|first|second|third|fourth|fifth|tenth|fifteenth|twentieth)", words.lower()):
        return when.due_from_box(words)  # build 414: "to the 15th (at 3pm)" — a day of the month
    toks = re.findall(r"[a-z]+", words.lower().replace("’", "'"))
    if all(w in _TIME_WORDS or re.fullmatch(r"\d+(?:st|nd|rd|th|am|pm|a|p)?", w) for w in toks):
        return when.due_from_box(words)  # "dec 30 at 10", "12/30", "sat 9am" — read the way the ⏰ box reads it
    return when.due_from(words)


_UNDO = re.compile(r"^(?:oops,? |whoops,? )?(?:undo(?: that| it)?|put it back|bring it back|i didn'?t mean (?:to|that)|"
                   # build 361: everyday ways to say it
                   r"scratch that|take that back|cancel that|delete that|that was wrong|"
                   r"(?:oops|whoops),? (?:wrong|bad|that'?s wrong)(?: (?:amount|number|one|name|price))?|"
                   r"wrong (?:amount|number|price))$")
# the to-do removed by chat most recently — "undo" puts it back exactly (build 263); kept for 15 minutes
_LAST_REMOVED: dict = {}


_LAST_TODO: dict = {}  # build 445: the to-do chat last added or moved — "that can wait till monday" means it


def _touch(tid: int) -> None:
    import time as _t
    _LAST_TODO.clear()
    _LAST_TODO.update(id=int(tid), at=_t.time())


def remember_undo(**what) -> None:
    """The last thing chat did that "undo" can take back (build 361: expenses, invoices, new leads too)."""
    import time as _t
    _LAST_REMOVED.clear()
    _LAST_REMOVED.update(what, at=_t.time())
_REMOVE = re.compile(r"^(?:delete|remove|forget(?: about)?|never ?mind|nevermind|scratch|cancel|call off|skip) "
                     r"(.+?)" + _ITEM_TAIL + r"$")


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9']+", s.lower()) if w not in ("the", "a", "an", "to", "my")}


def _stem(w: str) -> str:
    """calling/called/calls → call, ordered → order, picked → pick (crude, for matching only)."""
    for suf in ("ing", "ed", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 3:
            w = w[: -len(suf)]
            break
    return w[:-1] if len(w) > 3 and w[-1] == w[-2] else w  # "stopped" → "stopp" → "stop"


_PAST_BASE = {"called": "call", "ordered": "order", "picked up": "pick up", "got": "get", "emailed": "email",
              "texted": "text", "sent": "send", "fixed": "fix", "booked": "book", "scheduled": "schedule",
              "bought": "buy", "dropped off": "drop off", "returned": "return", "submitted": "submit",
              "filed": "file", "mailed": "mail", "finished": "finish", "paid": "pay", "rang": "ring",
              "met with": "meet with", "signed": "sign", "renewed": "renew", "cancelled": "cancel", "canceled": "cancel",
              "grabbed": "grab", "collected": "collect", "fetched": "fetch", "dropped": "drop"}
_PAST = re.compile(r"^(?:(?:i|we|ok|okay|so)\s+)?(?:(?:just|already|finally)\s+)?(" +
                   "|".join(sorted(map(re.escape, _PAST_BASE), key=len, reverse=True)) + r")\s+(.+)$")


def find(store: Any, query: str) -> list[dict]:
    """Open to-dos matching what the owner typed: exact, then contains, then all its words."""
    todos, q = store.todos(), query.strip().lower()
    stems = lambda s: {_stem(w) for w in _words(s)}  # noqa: E731
    for test in (lambda t: t == q, lambda t: q in t, lambda t: _words(q) <= _words(t), lambda t: stems(q) <= stems(t)):
        hits = [x for x in todos if test(x["text"].strip().lower())]
        if hits:
            return hits
    return []


_MONEY = r"(?:\s+(?:(?:for|of)\s+)?\$\s?([\d,]+(?:\.\d{1,2})?)\s?(k|thousand)?)?"
_MONEY_REQ = r"\s+(?:(?:for|of)\s+)?\$\s?([\d,]+(?:\.\d{1,2})?)\s?(k|thousand)?"
# "… $4,800 for the deck" — the job named after the amount is not part of the customer's name (build 312)
_FOR_JOB = r"(?: (?:for|on) (?:the |a |an |his |her |their |our |my )?[a-z][a-z0-9' -]{1,40})?"
_INVOICE = [
    re.compile(r"^(?:i |we )?(?:just )?(?:sent|emailed|texted|mailed|gave|dropped off) (?:the |an |my |our )?"
               r"(?:invoice|bill) (?:to|for) (.+?)" + _MONEY + _FOR_JOB + r"$"),
    re.compile(r"^(?:i |we )?(?:just )?(?:sent|emailed|texted|mailed|gave) (.+?) (?:the |an |my |our )?"
               r"(?:invoice|bill)" + _MONEY + _FOR_JOB + r"$"),
    re.compile(r"^(?:i |we )?(?:just )?(?:invoiced|billed) (.+?)" + _MONEY + _FOR_JOB + r"$"),
    # build 312: "new invoice Rivera 4800 for the deck", "send Ace a bill for 900", "charge Ace 900" — amount required
    re.compile(r"^(?:(?:make |add |write |start )?(?:a )?new (?:invoice|bill)|(?:make|write|add|create) (?:an |a )?(?:invoice|bill))"
               r"(?: for| to)? (.+?)" + _MONEY_REQ + _FOR_JOB + r"$"),
    re.compile(r"^(?:i |we )?(?:need to )?(?:charge|bill) (.+?)(?: (?:a|an|the) (?:bill|invoice))?(?: for)?" +
               _MONEY_REQ + _FOR_JOB + r"$"),
    # "send" only with the word bill/invoice — "send Bob 500" is YOU paying Bob, not an invoice
    re.compile(r"^(?:i |we )?(?:need to )?send (.+?) (?:a|an|the) (?:bill|invoice)(?: for)?" + _MONEY_REQ + _FOR_JOB + r"$"),
    # "Mike owes me 300 for the fence" — money owed to you is an invoice to track
    re.compile(r"^(.+?) (?:still )?owes (?:me|us)(?: money)?" + _MONEY + r"(?: for (?:the |a |his |her |their )?[a-z][a-z ]{1,30})?$"),
]
_PAID = [
    re.compile(r"^(?:i |we )?(?:just )?got paid (?:by|from) (.+)$"),
    re.compile(r"^(?:i |we )?(?:just )?(?:got|received) (?:the |a |their |his |her )?(?:check|payment|money) "
               r"(?:from|for) (.+)$"),
    re.compile(r"^(.+?)(?:'s| is| are) (?:all paid(?: up)?|paid up|paid in full|squared up|settled up)$"),
    re.compile(r"^(.+?) (?:just |finally )?paid(?: me| us)?(?: the invoice| the bill| in full| up| off| it off| it all|"
               r" the rest| the balance| the remainder| what (?:they|he|she) owed?| everything)?(?: off)?$"),  # 316: the rest
    re.compile(r"^(.+?)'s (?:check|payment) (?:cleared|came in|arrived|landed)$"),
]
_N = r"\$?\s?((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)\s?(k|thousand)?"
_PART = [  # partial payments: "Bob paid 2000 of the 4500", "Bob paid half", "got $500 from Bob"
    re.compile(r"^(.+?) (?:just )?paid(?: me| us)? " + _N + r"(?: (?:of|out of|toward|towards|on) "
               r"(?:the |their |his |her |that )?(?:\$?[\d,.]+k?|invoice|bill|balance))?(?: so far)?"
               r"(?: for (?:the |their |his |her )?[a-z][a-z ]{1,30}?)?(?: today| yesterday| this morning)?$"),  # 293
    re.compile(r"^(.+?) (?:just )?paid(?: me| us)? (half)(?: of (?:it|the (?:invoice|bill|balance)))?$"),
    re.compile(r"^(?:i |we )?(?:just )?(?:got|received) " + _N + r" from (.+)$"),
]
# build 460: "send the customer an invoice for 900" saved an invoice to a payer called "the customer" — ask who instead
_GENERIC_PAYER = re.compile(r"^(?:the |a |my |our |this |that )?(?:customer|client|homeowner|home owner|owner|guy|lady|"
                            r"person|people|job|contractor|sub|builder|tenant|landlord)s?$")
_NOT_A_PAYER = re.compile(r"^(?:i|we|you|they|he|she|it|who|how|what|when|have i|did i|i have|i just|we just|"
                          r"has|have|did|already|never)\b")


_OWED = re.compile(r"^(?:so )?(?:who (?:still )?owes (?:me|us)(?: money)?(?: right now)?|what am i owed|"
                   # build 377: "what's outstanding", "who's late", "any late payments", "total owed"
                   r"what(?:'?s| is) (?:still )?(?:outstanding|owed|unpaid)(?: to me)?|who(?:'?s| is) (?:late|behind)(?: paying| on paying)?"
                   r"(?: me)?|any (?:late|overdue) (?:payments|invoices|bills)|(?:my )?total (?:owed|outstanding)|"
                   r"(?:any|my) overdue invoices|"
                   r"how much (?:am i|are we|is) owed(?: to me)?|who (?:hasn'?t|has not|didn'?t|did not) paid?"
                   r"(?: me| us)?(?: yet)?|(?:any |my |show (?:me )?(?:my )?)?(?:outstanding|unpaid|open) "
                   r"(?:invoices|bills)|who do i (?:need to|have to) collect from|any money owed|"
                   # build 293: "has everyone paid?", "is anyone late paying?", "does anybody owe me money?"
                   r"(?:has|have) every(?:one|body) paid(?: me| us)?(?: yet)?|(?:is|are) any(?:one|body) "
                   r"(?:late|behind)(?: (?:on )?paying)?(?: me| us)?|(?:does )?any(?:one|body) (?:still )?owes? "
                   r"(?:me|us)(?: money| anything)?)\??$")
# "Ace sent the deposit" / "got the deposit from Ace" — money came in, but how much? (build 293)
_DEPOSIT = re.compile(r"^(?:(?P<a>.+?) (?:sent|paid|gave me|dropped off) (?:me |us )?(?:the|a|their|his|her) deposit|"
                      r"(?:i |we )?(?:got|received|picked up) (?:the|a) deposit from (?P<b>.+?))(?: today| yesterday)?$")
_AMT_IN = re.compile(r"\$([\d,]+(?:\.\d{1,2})?)")


def _cash(v: float) -> str:
    """$128,450.75 keeps its cents; $4,500 stays $4,500 (build 282: an invoice rounded to the dollar left a fake
    25¢ owing when the exact amount was paid)."""
    v = round(float(v), 2)
    return f"${v:,.2f}" if v != int(v) else f"${v:,.0f}"


def _cap(item: str) -> str:
    """Capital first letter — but never on a link ("Https://…")."""
    return item if re.match(r"(?:https?://|www\.)", item, re.I) else item[:1].upper() + item[1:]


def open_invoices(store: Any) -> list[dict]:
    """Open 'Get paid: …' to-dos with the amount pulled out of the text (0 if none was given)."""
    out = []
    for x in store.todos():
        if x["text"].lower().startswith("get paid:"):
            m = _AMT_IN.search(x["text"])
            out.append({**x, "amount": float(m.group(1).replace(",", "")) if m else 0.0,
                        "who": re.sub(r"\s*(?:\$[\d,.]+)?\s*\(invoiced [^)]*\)\s*$", "", x["text"][9:]).strip()})
    return out


# "how am I doing this month?", "how's business", "how much did I make last month" → from the records
_MONTH = re.compile(r"^(?:so |hey )?(?:how (?:am i|are we) doing|how(?:'?s| is| has) (?:business|the business|work|"
                    r"the month|this month|my month)(?: been)?(?: going| looking| doing)?|how much (?:did|have) (?:i|we) "
                    r"(?:made|make|collected|collect|brought in|bring in|billed|bill)|what did (?:i|we) (?:make|bring in)"
                    r"|(?:my |the )?(?:month|monthly) (?:so far|summary|numbers|recap))"
                    r"(?: (?:this|so far this|for the|for this) month| so far| (?:in |for )?(last) month)?(?: so far)?$")
_MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december"]
# "how much did I make in December?", "…this year?", "…in 2026?", "what did I bring in last year" (build 291)
_PERIOD = re.compile(r"^(?:so |hey )?(?:how much (?:money )?(?:did|have) (?:i|we) (?:made|make|collected|collect|brought in|"
                     r"bring in|billed|bill)|what did (?:i|we) (?:make|bring in|collect))(?: in| for| during| over)? "
                     r"(?:(?P<mon>" + "|".join(_MONTHS) + r")(?: (?P<y1>20\d\d))?|"
                     r"(?P<yr>this year|so far this year|last year|(?P<y2>20\d\d)))$")
# "did Bob pay?", "has Ace Plumbing paid yet", "is Bob paid up", "did I get paid by Bob" — answered from the invoices
_PAID_Q = re.compile(r"^(?:so |hey )?(?:did|has|have) (?!i |we |you )(.+?) (?:pay|paid)(?: (?:me|us|up|it|the invoice|"
                     r"the bill|yet|already|me yet|us yet|up yet))*$|^(?:is|are) (.+?) paid(?: up)?(?: yet)?$")


def _paid_q(who: str, store: Any) -> str:
    now = time.time()
    w = _words(who) - {"mr", "mrs", "ms"}
    match = lambda text: w and w <= _words(text)  # noqa: E731
    open_ = [x for x in open_invoices(store) if match(x["who"])]
    if open_:
        return "💵 Not yet — " + "; ".join(owed_line(x, now) for x in open_) + \
            ". Say “" + open_[0]["who"] + " paid” when it comes in."
    done = [x for x in store.todos(include_done=True, limit=5000)
            if x["done"] and x["text"].lower().startswith("get paid:") and match(x["text"][9:])]
    if done:
        x = max(done, key=lambda d: d["done_at"] or 0)
        _lt = time.localtime(x["done_at"] or 0)  # build 330: no "%-d" (Windows rejects it)
        day = f"{time.strftime('%b', _lt)} {_lt.tm_mday}" if x["done_at"] else "earlier"
        full = re.sub(r"\s*(?:\$[\d,.]+)?\s*\(invoiced [^)]*\)\s*$", "", x["text"][9:]).strip() or who
        return f"✅ Yes — you marked {full}'s invoice paid on {day}."
    return (f"I don't have an invoice for {who}. When you bill them, say “billed {who} 4500” and I'll "
            "keep track — then I can tell you if they've paid.")


# "how much does Bob Smith owe me?", "what does Ace Plumbing owe", "does Bob still owe me" (build 274)
_OWE_Q = re.compile(r"^(?:so |hey )?(?:how much (?:does|do) (.+?) (?:still )?owe(?: me| us)?(?: still)?|"
                    r"what (?:does|do) (.+?) (?:still )?owe(?: me| us)?|(?:does|do) (.+?) still owe(?: me| us)?(?: anything| money)?)$")
# build 458: "remind Ace Plumbing to pay", "write a payment reminder for Ace", "text Ace about the invoice" → a DRAFT
# to copy (BRAVO never sends it); "how late is Ace (on paying)?" → what they owe
_NUDGE = re.compile(r"^(?:so |hey |can you |please )?(?:(?:send |give )?(?:a )?(?:payment |friendly )?reminder (?:to|for) (.+?)(?: to pay| about (?:the |their |his |her )?(?:invoice|bill|payment))?|"
                    r"remind (?!me |us )(.+?) (?:to pay(?: me| us)?(?: the (?:invoice|bill))?|about (?:the |their |his |her )?(?:invoice|bill|payment))|"
                    r"(?:write|draft|make|do)(?: me| up)? (?:a |an )?(?:payment |friendly |invoice )?(?:reminder|nudge|follow[- ]?up)(?: text| message| email)? (?:for|to) (.+?)(?: about (?:the |their )?(?:invoice|bill|payment))?|"
                    r"(?:text|email|message|ping|nudge) (.+?) about (?:the |their |his |her |my )?(?:invoice|bill|payment|money)(?: they owe(?: me)?)?)"
                    r"(?: please)?$")
_NUDGE_ALL = re.compile(r"^(?:so |hey |can you |please )?(?:(?:send |write |draft |make )?(?:payment |friendly )?reminders? (?:to|for) "
                        r"(?:everyone|everybody|anyone|all(?: of them)?|the people|people)(?: who(?:'s| is| are)? (?:late|behind|owes? (?:me|us)(?: money)?))?|"
                        r"remind (?:them|everyone|everybody|all of them|the late ones|whoever(?:'s| is) late)(?: (?:who(?:'s| is| are)? late|to pay(?: me)?))?|"
                        r"chase (?:them|everyone|everybody|the late ones)(?: up)?)(?: please)?$")
_NUDGE2 = re.compile(r"^(?:so |hey |can you |please )?(?:chase|nudge)(?: up)? (?!them\b|everyone\b|everybody\b)(.+?)(?: up)?(?: (?:for|about) (?:the |their )?(?:money|payment|invoice|bill))?$|"
                     r"^(?:so |hey |can you |please )?ask (.+?) (?:for|about) (?:the |their |my )?(?:money|payment|invoice|bill)$|"
                     r"^(?:so |hey |can you |please )?follow up with (.+?) (?:about|on) (?:the |their )?(?:payment|invoice|bill|money)$")
_HOW_LATE = re.compile(r"^(?:so |hey )?how (?:late|overdue|far behind) (?:is|are) (.+?)(?: (?:on|with) (?:paying|payment|the invoice|the bill))?$")


def _nudge(who: str, store: Any) -> str:
    """A payment-reminder DRAFT for the owner to send himself. Nothing leaves the PC."""
    now = time.time()
    w = _words(who) - {"mr", "mrs", "ms"}
    open_ = [x for x in open_invoices(store) if w and w <= _words(x["who"])]
    if not open_:
        if _who_lead(who, store) or any(w and w <= _words(x["text"][9:]) for x in store.todos(include_done=True, limit=5000)
                                          if x["text"].lower().startswith("get paid:")):
            return f"💵 {who} has no unpaid invoice on your list — nothing to remind them about."
        return ""
    x = max(open_, key=lambda i: late_days(i["due"], now) or -1)
    name = " ".join(p[:1].upper() + p[1:] for p in x["who"].split())
    inv = re.search(r"\(invoiced ([^)]*)\)", x["text"])
    amt = f" for {_cash(x['amount'])}" if x["amount"] else ""
    since = f" from {inv.group(1)}" if inv else ""
    late = late_days(x["due"], now)
    state = ("is now past due" if late is None or late <= 0 else f"is now {late} day{'s' * (late != 1)} past due") \
        if (x["due"] or now + 1) < now else "is coming due"
    from .leadchat import _looks_like_a_person
    hi = f"Hi {name.split()[0]}" if _looks_like_a_person(name) else "Hi there"  # "Hi Bob" / a business: "Hi there"
    msg = (f"{hi}, just a friendly reminder that the invoice{amt}{since} {state}. "
           "Let me know if you have any questions or need me to resend it. Thanks!")
    return (f"✍️ Here's a reminder you can send {name} (I didn't send anything — copy it into a text or email):\n\n"
            f"“{msg}”\n\nWhen they pay, say “{x['who']} paid”.")


# "what did I quote Bob Smith?", "how much did I quote Ace Plumbing", "what was the quote for Bob Smith"
_QUOTE_Q = re.compile(r"^(?:so |hey )?(?:what|how much) did (?:i|we) (?:quote|bid|price|estimate) (.+?)(?: for)?$|"
                      r"^what (?:was|is|'s) (?:my |our |the )?(?:quote|bid|price|estimate) (?:for|to|on) (.+?)$")


# "Bob Smith wants a change order for 1500", "change order for Bob Smith 1,500", "add a 2k change order for Bob" (build 275)
_AMT = r"\$?\d[\d,]*(?:\.\d\d)?k?"
_CO = re.compile(r"^(?:so )?(?P<w1>.+?) (?:wants|asked for|approved|signed|ok'?d|okayed|added) (?:a |an |the )?change order "
                 rf"(?:for |of )?(?P<a1>{_AMT})$|"
                 rf"^(?:add )?(?:a |an )?(?:(?P<a2>{_AMT}) )?change order (?:for|to|on) (?P<w2>.+?)(?: (?:for |of )?(?P<a3>{_AMT}))?$|"
                 # build 296: "change order 1200 for Rivera", "add a change order of $800 to Ace"
                 rf"^(?:add |log )?(?:a |an )?change order (?:of |for )?(?P<a4>{_AMT}) (?:for|to|on) (?P<w3>.+?)$")


def _change_order(who: str, amount: float, store: Any) -> str:
    """Add a change order to the open invoice if there is one, else to the lead's job value. Never guesses a name."""
    w = _words(who) - {"mr", "mrs", "ms"}
    money = (lambda v: f"${v:,.2f}".replace(".00", "") if v != int(v) else f"${v:,.0f}")  # noqa: E731
    open_ = [x for x in open_invoices(store) if w and w <= _words(x["who"])]
    if len(open_) > 1:
        owes = "; ".join(f"{x['who']} owes {_cash(x['amount'])}" for x in open_[:4])
        return (f"🧾 Which {who}? {owes}. Say “change order {_cash(amount).lstrip('$')} for {open_[0]['who']}” "
                "(or the other name).")
    if open_:
        inv = open_[0]
        m = _AMT_IN.search(inv["text"])
        if m:
            new = inv["amount"] + amount
            text = inv["text"][:m.start()] + money(new) + inv["text"][m.end():]
        else:
            new, text = amount, inv["text"].replace(inv["who"], f"{inv['who']} {money(amount)}", 1)
        note = f"+{money(amount)} change order"
        text = text[:-1] + f"; {note})" if text.endswith(")") else f"{text} ({note})"
        store.set_todo_text(int(inv["id"]), text)
        store.audit(None, "owner", "money.change_order", json.dumps({"todo": int(inv["id"]), "amt": amount}))
        return (f"🧾 Added a change order of {money(amount)} to {inv['who']}'s invoice — now {money(new)} owed. "
                f"(Wrong? Fix it in the ✅ To-do tab.)")
    leads = _who_lead(who, store)
    if not leads:
        return ""  # not a customer I know — let the AI answer
    d = next((x for x in leads if x["status"] not in ("lost",)), leads[0])
    new = (d.get("value") or 0) + amount
    store.set_lead_value(int(d["id"]), new)
    store.add_lead_note(int(d["id"]), f"Change order +{money(amount)}")
    store.audit(None, "owner", "lead.change_order", json.dumps({"lead": int(d["id"]), "amt": amount}))
    was = f" (was {money(d['value'])})" if d.get("value") else ""
    return (f"📇 Added a change order of {money(amount)} to {d['name']} — job value now {money(new)}{was}. "
            f"Not billed yet: when you bill it, say “billed {d['name']} {int(new) if new == int(new) else new}”.")


def _who_lead(who: str, store: Any) -> list[dict]:
    from . import leadchat
    return leadchat.match_lead(store.leads(), re.sub(r"^(?:the )", "", who))


def _owe_q(who: str, store: Any) -> str:
    now = time.time()
    w = _words(who) - {"mr", "mrs", "ms"}
    open_ = [x for x in open_invoices(store) if w and w <= _words(x["who"])]
    if open_:
        total = sum(x["amount"] for x in open_)
        return ("💵 " + (f"{_cash(total)} in all — " if total and len(open_) > 1 else "") + "; ".join(owed_line(x, now) for x in open_) +
                f". Say “{open_[0]['who']} paid” when it comes in.")
    leads = _who_lead(who, store)
    if not leads:
        return ""  # not someone I know — maybe a general question; let the AI answer
    d = leads[0]
    tip = f" When you bill them, say “billed {d['name']} {int(d['value']) if d.get('value') else 4500}” and I'll track it."
    return f"💵 Nothing open for {d['name']} — no unpaid invoice on your list." + (tip if d["status"] != "lost" else "")


def _quote_q(who: str, store: Any) -> str:
    leads = _who_lead(who, store)
    if not leads:
        return ""
    d = leads[0]
    stage = {"new": "not contacted yet", "contacted": "waiting to hear back", "replied": "they replied",
             "won": "you won it", "lost": "lost"}.get(d["status"], d["status"])
    if d.get("value"):
        return f"📇 {d['name']}: ${d['value']:,.0f} — {stage}."
    return (f"📇 {d['name']}: no amount saved yet ({stage}). Say “quoted {d['name']} 12000” and I'll keep it.")


def late_days(due: float | None, now: float) -> int | None:
    """Calendar days late (local dates): None = not due yet, 0 = due today (and past the time), 1 = due yesterday…"""
    if not due or due > now:
        return None
    d, n = time.localtime(due), time.localtime(now)
    day = lambda t: time.mktime((t.tm_year, t.tm_mon, t.tm_mday, 12, 0, 0, 0, 0, -1))  # noqa: E731 — noon dodges DST
    return round((day(n) - day(d)) / 86400)


def owed_line(inv: dict, now: float) -> str:
    late = late_days(inv["due"], now)
    when = ("not due yet" if late is None else "due today" if late == 0 else f"{late} day{'s' * (late != 1)} late")
    return inv["who"] + (f" {_cash(inv['amount'])}" if inv["amount"] else "") + f" ({when})"


def _owed(store: Any) -> str:
    now = time.time()
    inv = sorted(open_invoices(store), key=lambda x: x["due"] or 0)
    if not inv:
        return ("💵 Nobody owes you — no open invoices. When you bill someone, say "
                "“sent the invoice to Ace Plumbing for $4,500” and I'll track it.")
    total = sum(x["amount"] for x in inv)
    late = [x for x in inv if (x["due"] or now) < now]
    head = f"💵 {len(inv)} open invoice{'s' * (len(inv) > 1)}" + (f" — {_cash(total)} owed" if total else "")
    head += f", {len(late)} late" if late else ""
    unpriced = sum(1 for x in inv if not x["amount"])
    tail = f"\n({unpriced} without an amount, not in the total.)" if unpriced and total else ""
    return head + ":\n" + "\n".join("• " + owed_line(x, now) for x in inv[:10]) + tail + \
        "\nSay “<name> paid” when one comes in."


def _dollarize(t: str) -> str:
    """'billed Home Depot 1200' → '… $1200'; 'for 4500' → 'for $4500' — a bare number after a name is the amount
    (3+ digits, a comma or a k, so 'Unit 4' stays a name)."""
    t = re.sub(r"\b(for|of) (\d[\d,]*(?:\.\d{1,2})?\s?(?:k|thousand)?)(?=$| for )", r"\1 $\2", t, flags=re.I)
    return re.sub(r"(?<=[a-z.']) ((?:\d{1,3}(?:,\d{3})+|\d{3,})(?:\.\d{1,2})?|\d+(?:\.\d+)?\s?(?:k|thousand))(?=$| for )", r" $\1", t,
                  flags=re.I)


def _payer(t: str, low: str, rx: re.Pattern) -> tuple[str, float | None] | None:
    m = rx.match(low)
    if not m:
        return None
    who = t[m.start(1):m.end(1)].strip(" :,-\"'.")
    if re.match(r"^the [A-Z]", who):  # "bill the Riveras 2k" → “Riveras”
        who = who[4:]
    if m.re.groups >= 3 and m.group(2):
        who = re.sub(r"\s+(?:for|on) (?:the |a |an |his |her |their |our |my )[a-z][a-z0-9' -]{1,40}$", "", who, flags=re.I)
    if re.search(r"\b(?:every(?:one|body)|any(?:one|body)|some(?:one|body)|no(?:one|body)|who|whoever|reminders?|remind)\b",
                 who.lower()):
        return None  # build 459: "send reminders to everyone who owes me" isn't a payer named "send reminders to everyone who"
    if re.search(r"\b(?:hours?|time|this|last|today|yesterday|week|month|me|myself)\b|^(?:my|our) ",
                 who.lower()) and not re.match(r"^(?:my|our) (?:customer|client)\b", who.lower()):
        return None  # "billed hours this week", "my wife paid the bill" → not an invoice to a customer
    if not who or ":" in who or len(who.split()) > 5 or _NOT_A_PAYER.match(who.lower()) or \
            who.lower() in ("the", "a", "an", "my", "our", "it", "them", "him", "her", "this", "that", "out"):
        return None
    amt = None
    if m.re.groups >= 3 and m.group(2):
        amt = float(m.group(2).replace(",", "")) * (1000 if m.group(3) else 1)
    return who, amt


from . import when as _when  # noqa: E402



_AMT = r"\$?\s?((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?\s?(?:k|thousand)?)"
_SAY_AS = [  # everyday ways to say "billed" / "got paid" → the forms the parsers above already understand (build 261)
    # "invoice Johnson 5500", "bill the Johnsons 3k", "send an invoice to Johnson for 5500" — only with an amount,
    # so "invoice the client" or "bill Johnson" (maybe asking me to write one) still go to the AI
    (re.compile(r"^(?:please )?(?:invoice|bill) (.+?) (?:for )?" + _AMT + r"(?: for (?:the )?[a-z][a-z ]{1,30})?$", re.I),
     lambda m: f"billed {m.group(1)} {m.group(2)}"),
    (re.compile(r"^(?:please )?send (?:an |the )?(?:invoice|bill) (?:to|for) (.+?) (?:for )?" + _AMT + r"$", re.I),
     lambda m: f"billed {m.group(1)} {m.group(2)}"),
    # "got a check from Ace for 1200", "got a 1200 check from Ace", "Ace sent a check for 1200"
    (re.compile(r"^(?:i |we )?(?:just )?(?:got|received) (?:a |the |their |his |her )?(?:check|payment|deposit) "
                r"(?:from|for) (.+?) (?:for|of) " + _AMT + r"$", re.I), lambda m: f"got {m.group(2)} from {m.group(1)}"),
    (re.compile(r"^(?:i |we )?(?:just )?(?:got|received) (?:a |an )?" + _AMT + r" (?:check|payment|deposit) "
                r"(?:from|for) (.+)$", re.I), lambda m: f"got {m.group(1)} from {m.group(2)}"),
    (re.compile(r"^(.+?) (?:just )?(?:sent|gave|mailed|dropped off) (?:me |us )?(?:a |the |their |his |her )?"
                r"(?:check|payment|deposit) (?:for|of) " + _AMT + r"$", re.I), lambda m: f"got {m.group(2)} from {m.group(1)}"),
]


def _money_say(t: str) -> str:
    for rx, to in _SAY_AS:
        m = rx.match(t.strip())
        if m:
            return to(m)
    return t

def _rolled(due: float, now: float) -> bool:  # kept for older callers; lives in when.py since build 347
    from . import when
    return when.rolled(due, now)


def parse(text: str, _plain: bool = False) -> dict | None:
    """{'add': text} / {'show': True} / {'done': text} / None (not a to-do message → the AI)."""
    t = _clean(text)
    low = t.lower()
    cin = re.match(r"^(?:(?:so )?(?:what|how much(?: money)?) (?:came|has come|come) in|how much (?:money )?(?:did|have) (?:i|we) "
                   r"(?:collect(?:ed)?|get paid|got paid|bring in|brought in|take in|taken in)|(?:money|cash|payments) "
                   r"(?:in|received|collected))(?: so far)? (?:for |in )?(?:today|yesterday|this week|last week|this month|"
                   r"last month|this year)(?: so far)?$", low.rstrip(".!? "))
    if cin:  # build 379: "what came in this week?" went to the AI
        span = re.search(r"\b(today|yesterday|this week|last week|this month|last month|this year)\b", low)
        span_ = span.group(1) if span else None
        if span_ in ("this month", "last month"):
            return {"month": "last" if span_ == "last month" else "this"}
        if span_:
            return {"came_in": span_}
    if not _plain:  # build 378: "cancel the Bob Smith invoice", "is Bob Smith late?", "when is Ace's invoice due?"
        q = low.rstrip(".!? ")
        vm = re.match(r"^(?:cancel|void|delete|remove|scratch|drop|kill|forget) (?:the |my |that )?(?:invoice (?:for|to) (.+?)|"
                      r"(.+?)(?:'s)? (?:invoice|bill))$", q)
        if vm and (vm.group(1) or vm.group(2)) not in ("last", "that", "this", "the", "an", "my"):
            g = 1 if vm.group(1) else 2
            return {"void_inv": t[vm.start(g):vm.end(g)].strip(), "loose": True}
        # build 392: "write off the Ace invoice", "mark Bob's invoice as bad debt"; "Ace won't pay" → options
        wm = (re.match(r"^(?:write|writing) off (?:the |my |that )?(?:invoice (?:for|to|from) (.+?)|(.+?)(?:'s)?(?: invoice| bill)?)$", q)
              or re.match(r"^(?:mark|put down|count) (?:the )?(.+?)(?:'s)?(?: (?:invoice|bill))? as (?:a )?"  # 446: no "invoice"
                          r"(?:bad debt|uncollectible|written off|a loss|a write-?off)$", q)
              # build 446: "give up on the Ace invoice", "give up on the money from Ace"
              or re.match(r"^give up on (?:the |my )?(?:(?:money|payment|invoice|bill) (?:from|for) (.+?)|(.+?)(?:'s)? "
                          r"(?:invoice|bill|money|payment))$", q))
        if wm:
            g = next(i for i in range(1, (wm.lastindex or 1) + 1) if wm.group(i))
            who_ = wm.group(g).strip()
            if who_ not in ("it", "that", "this", "the", "them", "him", "her"):
                return {"write_off": t[wm.start(g):wm.end(g)].strip(), "loose": True}
        nm = re.match(r"^(.+?) (?:won'?t|will not|isn'?t going to|is not going to|ain'?t gonna|is never going to|"
                      r"refuses to|refused to|still hasn'?t|never) (?:pay|paid)(?: me| us)?(?: (?:up|back|the invoice|the bill))?$", q)
        # build 446: "Ace stiffed me", "Ace isn't paying" → the same options
        nm = (nm or re.match(r"^(.+?) (?:stiffed|burned|screwed|shorted) (?:me|us)(?: on (?:the |my )?(?:invoice|bill|job|money))?$", q)
              or re.match(r"^(.+?) (?:isn'?t|is not|aren'?t|are not) paying(?: me| us)?(?: (?:up|back|the invoice|the bill))?$", q))
        if nm and nm.group(1) not in ("he", "she", "they", "it", "nobody", "no one", "i", "we", "you"):
            return {"nonpay": t[nm.start(1):nm.end(1)].strip(), "loose": True}
        lm = re.match(r"^(?:is|are) (.+?) (?:late|overdue|behind)(?: (?:on )?paying(?: me)?| on (?:the|their|his|her|my) "
                      r"(?:invoice|bill|payment))?$|^when (?:is|was) (.+?)(?:'s)? (?:invoice|bill|payment) due$|"
                      r"^when (?:is|does) (.+?) (?:due to pay|have to pay|need to pay)(?: me| by)?$", q)
        if lm and not _OWED.match(q) and not re.match(r"(?:any|every|some|no)(?:one|body)\b", next(x for x in lm.groups() if x)):
            g = next(i for i in (1, 2, 3) if lm.group(i))
            return {"paid_q": t[lm.start(g):lm.end(g)].strip(), "late_q": True, "loose": True}
    if not _plain:  # build 377: "Bob Smith paid 600 cash" / "…by check" / "…on Venmo" went to the AI — payment lost
        pm_ = re.match(r"^(.*\b(?:paid|pays|sent|gave|zelled|venmoed|wired|e-?transferred)\b.*?)\s+(?:in |by |via |with |"
                       r"on |through |over |using )?(?:cash|a check|check|cheque|zelle|venmo|e-?transfer|interac|paypal|"
                       r"cash ?app|(?:a |his |her |their )?(?:credit |debit )?card|wire|bank transfer|direct deposit)$",
                       t.rstrip(".!? "), re.I)
        if pm_:
            inner = parse(pm_.group(1))
            if inner and inner.get("paid"):
                return inner
        zm = re.match(r"^(.+?) (?:zelled|venmoed|e-?transferred|wired|sent) (?:me|us) (\$?[\d,.]+k?)(?: dollars| bucks)?$",
                      t.rstrip(".!? "), re.I)
        if zm:  # "Bob Smith zelled me 600" = "Bob Smith paid 600"
            inner = parse(f"{zm.group(1)} paid {zm.group(2)}")
            if inner and inner.get("paid"):
                return inner
    ag = re.match(r"^(.*\b(?:billed|invoiced|bill|invoice)\b.*?)\s+again$", t.rstrip(".!? "), re.I)
    if ag and not _plain:  # build 362: "billed Ace 4500 again" — a real second invoice, not a repeat
        cmd = parse(ag.group(1))
        if cmd and cmd.get("invoice") and cmd.get("amount"):
            return dict(cmd, again=True)
    m = re.match(r"^(?:make|set|switch|change|turn) (?:the |my )?(.+?)(?: reminder| to-?do)? (?:to |into )?"
                 r"((?:every|each|daily|weekly|monthly|yearly|biweekly|on weekdays|weekdays)\b.*?)(?: only| instead)?$", low.rstrip(".!? "))
    if m and not _plain and _when.repeat_from(m.group(2))[0] and 2 <= len(m.group(1)) <= 120:
        return {"move": m.group(1).strip(" :,-\"'"), "when": m.group(2), "loose": True}  # build 398
    if _UNDO.match(low.rstrip(".!? ")):  # build 361: first — "cancel that" is an undo, not "stop the repeating 'that'"
        return {"undo": True, "bare": bool(re.match(r"^undo(?: that| it)?$", low.rstrip(".!? ")))}
    # build 349: "Ace paid 2000 on dec 20" → logged on Dec 20; build 350: any money-in words ("received 900 from Ace
    # yesterday", "got a check from Ace for 900 on monday", "got the deposit from Ace on monday")
    if not _plain and re.search(r"\b(?:paid|sent|gave|got|received|zelled|venmoed|wired|e-?transferred|deposit|check|"
                                r"billed|invoiced|bill|invoice)\b", low):  # build 351: "billed Ace 4500 on dec 1" too
        from .expenses import _PAST as _PAID_ON  # (todochat has its own _PAST — don't shadow it)
        pm = _PAID_ON.search(low.rstrip(".!? ")) or re.search(r"\s+(?P<d>yesterday)$", low.rstrip(".!? "))
        if pm:
            cmd = parse(t.rstrip(".!? ")[:pm.start()])
            if cmd and (cmd.get("paid") or cmd.get("deposit_q") or (cmd.get("invoice") and cmd.get("amount"))):
                return dict(cmd, past=pm.group("d"))
    # build 429: income / revenue / sales / earnings / gross + a period → the same answer as "how much did I make …"
    _inc = r"(?:income|revenue|sales|earnings|gross|takings|money in|profits?|net income|net profit|net|take-?home)"  # 430: profit
    _pd = (r"(?:(?:in|for|during|from) )?(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*(?: 20\d\d)?|20\d\d"
           r"|(?:this|last) (?:year|month|week))")
    im = (re.fullmatch(rf"(?:what(?:'?s| is| was) |show(?: me)? |how much (?:is|was) )?(?:my |the |total |gross )*{_inc} ({_pd})\??", low)
          or re.fullmatch(rf"(?:what(?:'?s| is| was) |show(?: me)? )?(?:my |the )?({_pd}) (?:total )?{_inc}\??", low)
          or re.fullmatch(rf"(?:how much )?(?:did i|have i) (?:earn|earned|bring in|brought in|gross|grossed)(?: money)? ({_pd})\??", low)
          or re.fullmatch(rf"(?:what|how much(?: money)?) came in ({_pd})\??", low)
          # build 430: "what did I clear in December", "how much did I keep last year", "was I profitable last year"
          or re.fullmatch(rf"(?:what|how much)(?: money)? (?:did|have) (?:i|we) (?:clear|cleared|keep|kept|net|netted|profit)(?: money)? ({_pd})\??", low)
          or re.fullmatch(rf"(?:was|am|were) (?:i|we) (?:profitable|making money|in the (?:black|red)) ({_pd})\??", low))
    if not im and re.fullmatch(r"(?:am|are) (?:i|we) (?:profitable|in the (?:black|red))\??", low):
        return parse("how much did i make this month")  # build 430
    if im:
        per = re.sub(r"^(?:in|for|during|from) ", "", im.group(1))
        per = per if per.startswith(("this ", "last ")) else "in " + per
        return parse(f"how much did i make {per}")
    yq = re.match(r"^(?:(?:my |the )?(?:(20\d\d)|(this|last) year'?s?) (?:recap|review|summary|in review|totals?|numbers|report)"
                  r"|(?:my |the )?(?:year[- ]end|end of (?:the )?year|annual|yearly) (?:recap|review|summary|report|numbers|totals?)"
                  r"|how did (?:i|we) do (?:(this|last) year|in (20\d\d))(?: overall)?"
                  r"|(?:what|how much(?: money)?) (?:came|come) in (?:(last) year|in (20\d\d))"
                  # build 416: "how am I doing this year", "how was 2026", "how was my year", "how's business this year"
                  r"|how(?:'?s| am| are| is) (?:i|we|business|work|the business|my business|things) (?:doing |going |been )?(this) year"
                  r"|how (?:was|did) (?:(20\d\d)|(last) year)(?: go)?(?: for (?:me|us|the business|business))?"
                  r"|how was (?:my|our|the) (year)(?: for business)?|(?:my |the )?(year) in review)$", low.rstrip(".!? "))
    if yq:  # build 401: "2026 recap", "how did I do last year", "year-end summary", "what came in last year"
        g = [x for x in yq.groups() if x and x != "year"]
        if g and g[0].isdigit():
            return {"year_of": int(g[0])}
        if g:
            return {"year_of": g[0]}
        return {"year_of": "last" if time.localtime().tm_mon <= 3 else "this"}  # year-end: Jan–Mar means last year
    m = _PERIOD.match(low.rstrip(".!? "))
    if m:
        if m.group("mon"):
            return {"month_of": _MONTHS.index(m.group("mon")) + 1, "year": int(m.group("y1")) if m.group("y1") else None}
        if m.group("yr"):
            return {"year_of": "this" if m.group("yr") in ("this year", "so far this year") else
                    "last" if m.group("yr") == "last year" else int(m.group("y2"))}
    if _PROFIT.match(low.rstrip(".!? ")):  # build 332: "what's my profit this month", "am I making money"
        return {"month": "last" if "last month" in low else "this"}
    m = _MONTH.match(low.rstrip(".!? "))
    if m and low.rstrip(".!? ") != "how am i doing":  # bare "how am I doing" may be personal — that's for the AI
        return {"month": "last" if m.group(1) else "this"}
    m = _PAID_Q.match(low.rstrip(".!? "))
    g = (1 if m.group(1) else 2) if m else 0
    if m and not _NOT_A_PAYER.match(m.group(g) + " ") and not re.match(r"^(?:it|that|this|the|everyone|everybody|anyone|they)$", m.group(g)):
        return {"paid_q": t[m.start(g):m.end(g)].strip()}
    if _OWED.match(low.rstrip(".!")):
        return {"owed": True}
    m = _DEPOSIT.match(low.rstrip(".!? "))
    if m:
        g = "a" if m.group("a") else "b"
        who = t[m.start(g):m.end(g)].strip(" ,")
        # "got a deposit from Ace for 1.2k" has its amount → the part-payment rule below handles it
        if 2 <= len(who) <= 60 and not re.search(r"\d", who) and not re.match(r"^(?:i|we|they|he|she|it)$", who.lower()):
            return {"deposit_q": who}
    m = _CO.match(low.rstrip(".!? "))
    amt = m and next((g for g in (m.group("a1"), m.group("a2"), m.group("a3"), m.group("a4")) if g), None)
    if m and amt:
        who = m.group("w1") or m.group("w2") or m.group("w3")
        k = amt.lower().endswith("k")
        try:
            n = float(amt.rstrip("kK").replace(",", "").lstrip("$")) * (1000 if k else 1)
        except ValueError:
            n = 0
        if n > 0:
            i = low.find(who)
            return {"change_order": t[i:i + len(who)].strip(), "amount": n}
    if _NUDGE_ALL.match(low.rstrip(".!? ")):
        return {"nudge_all": True}
    m = _NUDGE.match(low.rstrip(".!? ")) or _NUDGE2.match(low.rstrip(".!? "))
    if m:
        g = next(i for i in range(1, len(m.groups()) + 1) if m.group(i))
        return {"nudge": t[m.start(g):m.end(g)].strip(" ?")}
    m = _HOW_LATE.match(low.rstrip(".!? "))
    if m:
        return {"owe_q": t[m.start(1):m.end(1)].strip(" ?")}
    m = _OWE_Q.match(low.rstrip(".!? "))
    if m:
        g = next(i for i in range(1, len(m.groups()) + 1) if m.group(i))
        return {"owe_q": t[m.start(g):m.end(g)].strip(" ?")}
    m = _QUOTE_Q.match(low.rstrip(".!? "))
    if m:
        g = next(i for i in range(1, len(m.groups()) + 1) if m.group(i))
        return {"quote_q": t[m.start(g):m.end(g)].strip(" ?")}
    if t and len(t.split()) <= MAX_WORDS:
        t2 = _money_say(t.rstrip(".!"))
        if t2 != t.rstrip(".!"):
            t, low = t2, t2.lower()
        if re.fullmatch(r"(?:so |yay |finally )?(?:i |we )?(?:just |finally )?got paid(?: \$?\d[\d,]*(?:\.\d\d)?)?(?: today| yesterday)?",
                        low.rstrip(".!")):
            return {"who_ask": "paid"}  # build 460: "got paid" — by whom?
        td = _dollarize(t.rstrip("."))
        for rx in _INVOICE:
            hit = _payer(td, td.lower(), rx)
            if hit and _GENERIC_PAYER.match(hit[0].lower()):
                return {"who_ask": "invoice", "amount": hit[1]}
            if hit:
                return {"invoice": hit[0], "amount": hit[1]}
        for rx in _PART:
            m = rx.match(low.rstrip(".!"))
            if m:
                g = m.groups()
                if rx is _PART[2]:
                    who_i, part = 3, (g[0], g[1])
                else:
                    who_i, part = 1, ("half",) if g[1] == "half" else (g[1], g[2])
                hit = _payer(t, low.rstrip(".!"), re.compile(re.escape(low.rstrip(".!")[:m.start(who_i)]) + r"(.+?)" +
                                                             re.escape(low.rstrip(".!")[m.end(who_i):]) + "$"))
                if hit:
                    amt = None if part[0] == "half" else float(part[0].replace(",", "")) * (1000 if part[1] else 1)
                    return {"paid": hit[0], "part": "half" if part[0] == "half" else amt}
        for rx in _PAID:
            hit = _payer(t, low.rstrip(".!"), rx)
            if hit and _GENERIC_PAYER.match(hit[0].lower()):
                return {"who_ask": "paid"}
            if hit:
                return {"paid": hit[0]}
    if not t or len(t.split()) > MAX_WORDS:
        return None
    if _SHOW.match(low):
        return {"show": True}
    fm = re.match(r"^(?:so )?what (?:did|have) (?:i|we) (?:finish(?:ed)?|get done|got done|do|done|knock(?:ed)? out|"
                  r"tick(?:ed)? off|check(?:ed)? off|complete(?:d)?|accomplish(?:ed)?)(?: so far)? "
                  r"(today|yesterday|this week)(?: so far)?$", low.rstrip("?!. "))
    if fm:  # build 372: "what did I finish today?" went to the AI, which can't see your list
        return {"finished": fm.group(1)}
    q = low.rstrip("?!. ")
    if re.fullmatch(r"what(?:'?s| is| has been) (?:been )?(?:done|finished|ticked off|checked off)(?: (today|yesterday|this week))?", q):
        return {"finished": re.search(r"(today|yesterday|this week)$", q).group(1) if q.endswith(("today", "yesterday", "week")) else "today"}  # 432
    if re.fullmatch(r"what (?:did|have) i (?:forget|forgotten|miss|missed|let slip|drop|dropped)(?: on my list)?", q):
        return {"show": True, "due": True, "overdue": True}  # build 432: "what did I forget?" = what's overdue
    if re.fullmatch(r"what(?:'?s| is) (?:the )?(?:most (?:important|urgent)|top priority|priority(?: one)?|my (?:top )?priority)"
                    r"(?: (?:today|now|on my list))?", q):
        return {"next": True}  # build 432: "what's most important?" = the most urgent one
    rn = re.match(r"^(?:rename|reword|re-?name|change the (?:name|wording) of) (?:the |my )?(.+?)" + _ITEM_TAIL +
                  r" (?:to|as|into) (.+)$", t.rstrip(".!"), re.I)
    if rn and not _plain:  # build 371: "rename pick up permit to pick up building permit"
        return {"rename": rn.group(1).strip(" \"'“”"), "to": rn.group(2).strip(" \"'“”"), "loose": True}
    pm = re.match(r"^(?:so |and )?(?:what do i have|what have i got|what am i doing|"
                  r"what(?:'?s| is) on (?:my plate|my schedule|the schedule|the list))(?: on| going on| planned| due)?"
                  r" (today|tomorrow)$", low.rstrip("?! "))
    if pm:  # build 370: "what do I have today?", "what's on my plate tomorrow?" went to the AI
        return {"show": True, "due": True} if pm.group(1) == "today" else {"day": "tomorrow"}
    m = _DAY_SHOW.match(low.rstrip("?! "))
    if m:
        g = next((x for x in m.groups() if x), "week")
        return {"day": "this week" if g == "week" else g}
    if _DUE_SHOW.match(low):
        return {"show": True, "due": True}
    if _OVERDUE.match(low):  # build 329: "what's overdue", "anything late?", "what am I behind on"
        return {"show": True, "due": True, "overdue": True}
    if _NEXT.match(low.rstrip(".!? ")):  # build 345: "what's next", "what should I do first"
        return {"next": True}
    if re.match(r"^(?:please )?(?:clear|remove|delete|hide|get rid of|clean up)(?: out)? (?:all )?(?:the |my )?"
                r"(?:done|finished|completed|ticked|checked)(?: ones| items| to-?dos| tasks| stuff)?(?: off)?$", low.rstrip(".!")):
        return {"say": "✅ Ticked-off to-dos drop off your list by themselves a day later — nothing to clear. (They stay "
                       "a day so you can untick a mis-tap; paid invoices are kept so your money totals stay right.)"}
    # "mark all done", "clear my list", "delete everything": never tick or delete a whole list from one sentence
    if re.match(r"^(?:please )?(?:mark|tick|check|cross)(?: off)? (?:all|everything|them all|all of (?:them|it)|"
                r"the (?:whole )?list|my (?:whole )?list)(?: off| as)?(?: done| complete| finished)?$|^(?:please )?"
                r"(?:clear|empty|wipe|reset|delete|remove) (?:my |the )?(?:whole |entire )?(?:to-?do |todo )?"
                r"(?:list|all(?: my)? (?:to-?dos|tasks))$", low.rstrip(".!")):
        return {"say": "I only tick off or delete one to-do at a time, so nothing goes by mistake. Say which one "
                       "(“done with the supplier call”), or open the ✅ To-do tab and tap ✓ on each."}
    for i, rx in enumerate(_DONE):
        m = rx.match(low)
        if m and 2 <= len(m.group(1).strip()) <= 300:
            # "done: X" is clearly about the list; "tick off the boxes in this checklist" may not be —
            # if nothing on the list matches, the loose forms go to the AI instead of "couldn't find"
            if i >= 4 and re.fullmatch(r"(?:the |this |that |my |our |all |the whole )?(?:job|jobs|work|day|week|"
                                       r"it|this|that|everything|all|things?|stuff|project|list|one|me|us|we)"
                                       r"(?: for (?:today|the day|now))?", m.group(1).strip(" ,.")):
                return None  # "the job is done", "done with work" — chatter, not one to-do
            loose = i in _LOOSE_DONE and not re.search(rf"\b(?:my|the) (?:{_LIST})\b", low)
            return {"done": m.group(1).strip(" :,-\"'"), "loose": loose}
    # "remind me in 20 minutes to check the oven" → same as "remind me to check the oven in 20 minutes"
    m = re.match(r"^(?:please )?remind me ((?:in|at|on|by|around|tomorrow|tonight|this|next|later)\b.{0,40}?) to (.+)$", low)
    if m and _when.due_from(m.group(1)):
        return parse(f"remind me to {t[m.start(2):]} {t[m.start(1):m.end(1)]}")
    # a timer is a reminder; an alarm / wake-up BRAVO can't do — your phone won't ring from BRAVO, so say so
    m = re.match(r"^(?:please )?(?:set|start) (?:a |an |me a )?timer (?:for|in) (.+)$", low)
    if m and _when.due_from("in " + m.group(1).replace("for ", "")):
        return {"add": f"⏲ Timer is up ({m.group(1)}) in {m.group(1)}"}
    if re.match(r"^(?:please )?(?:wake me(?: up)?|set (?:a |an |my |me an? )?alarm)\b", low):
        return {"say": "⏰ I can't wake you — BRAVO can't make your phone ring or buzz. Set it in your iPhone's "
                       "Clock app (or ask Siri: “wake me up at 6”). I can put it on your to-do list if you like: "
                       "“remind me to … at 6am”."}
    q = low.rstrip(".!? ")
    if _REPEAT_LIST.match(q) and not _plain:
        return {"repeats": True}
    m = None if _plain else _REPEAT_STOP.match(q)
    if m:
        item = next(g for g in m.groups() if g)
        return {"stop_repeat": item.strip(" :,-\"'"), "loose": True, "said": text}
    m = None if _plain else _REPEAT_SKIP.match(q)
    if m:
        item = next(g for g in m.groups() if g)
        return {"skip_repeat": item.strip(" :,-\"'"), "loose": True, "said": text}
    m = _SHIFT.match(low.rstrip(".!? "))
    if m and 2 <= len(m.group(1).strip()) <= 120:
        n = int(m.group(2)) if m.group(2).isdigit() else _SHIFT_N[m.group(2)]
        unit = m.group(3)
        secs = n * (60 if unit.startswith("m") else 3600 if unit.startswith("h") else 86400)
        return {"move": m.group(1).strip(" :,-\"'"), "when": "", "shift": secs, "loose": True}
    m = re.match(r"^((?:every|each) (?:other|2|two|second) (?:weeks?|\w+day)|every year[^,]{0,25}?|every month|every week),? remind me to (.+)$", low)
    if m:  # build 383: "every 2 weeks remind me to change the blade"
        return parse(f"remind me to {t[m.start(2):].strip()} {t[m.start(1):m.end(1)]}")
    m = re.match(r"^(?:please )?remind me ((?:every|each|daily|weekly|monthly|yearly|annually|biweekly|(?:on )?the \d{1,2}(?:st|nd|rd|th)?"
                 r"|(?:on )?the (?:first|end of)|next month|(?:on )?(?:mon|tues|wednes|thurs|fri|satur|sun)day the \d)\b.{0,40}?) to (.+)$", low)
    if m:
        return parse(f"remind me to {t[m.start(2):].strip()} {t[m.start(1):m.end(1)]}")
    for i, rx in enumerate(_MOVE):
        m = rx.match(low)
        if m and 2 <= len(m.group(1).strip()) <= 120:
            w = (m.group(2) or "").strip() or ("in 1 hour" if i == 1 else "")
            if w and (not re.match(r"^(?:the|a|my|me|won|lost|replied|contacted|pitched)\b", w)
                      or re.match(r"^the (?:\d{1,2}(?:st|nd|rd|th)|first|second|third|fourth|fifth|tenth|fifteenth|"
                                  r"twentieth|end of)\b(?! (?:floor|shop|job|site))", w)):  # build 414: "to the 15th"  # "move the truck to the shop" isn't a time
                return {"move": m.group(1).strip(" :,-\"'"), "when": w, "loose": True}
    if _UNDO.match(low.rstrip(".!? ")):
        return {"undo": True, "bare": bool(re.match(r"^undo(?: that| it)?$", low.rstrip(".!? ")))}
    m = _REMOVE.match(low)
    if m and re.match(r"^(?:the )?lead\b|.*\b(?:lead|from (?:my |the )?leads(?: list)?)$", m.group(1).strip()):
        m = None  # build 365: "delete lead Deck Co", "remove Bob's Roofing from my leads" — a lead, not a to-do
    if m and 2 <= len(m.group(1).strip()) <= 120 and m.group(1).strip() not in (
            "it", "that", "this", "everything", "all", "all of it", "them", "the list", "my list"):
        strict = bool(re.match(r"^(?:cancel|call off|skip) ", low))  # everyday words: need a close match (263)
        return {"remove": m.group(1).strip(" :,-\"'"), "loose": True, **({"strict": True} if strict else {}),
                **({"skip": True} if low.startswith("skip ") else {})}
    for rx in _ADD:
        m = rx.match(low)
        if m:
            start = m.start(1)
            item = t[start:start + len(m.group(1))].strip(" :,-\"'")   # keep the owner's own capitals
            if 2 <= len(item) <= 300 and not re.match(r"remind you\b", item.lower()):
                return {"add": _cap(item)}
    m = _ADD_BARE.match(low)  # build 329: "add buy drywall screws" — only with an action word, so "add tax" or
    if m:                     # "add a line for cleanup" while writing an estimate stays with the AI
        item = t[m.start(1):m.end(1)].strip(" :,-\"'")
        if 4 <= len(item) <= 300:
            return {"add": _cap(item)}
    # "called Bob", "I ordered the drywall", "picked up the permits" — ticks off a matching to-do, else the AI
    m = _PAST.match(low.rstrip(".!"))
    if m and 2 <= len(m.group(2).strip()) <= 120 and not re.fullmatch(
            r"(?:it|that|this|them|one|him|her|you|me|us|back|there|home|lucky|done|paid|it done|that done)",
            m.group(2).strip()):
        return {"done": _PAST_BASE.get(m.group(1), m.group(1)) + " " + m.group(2).strip(), "loose": True}
    for rx in _ADD_TIMED:
        m = rx.match(low)
        if m:
            from . import when
            start = m.start(1)
            item = t[start:start + len(m.group(1))].strip(" :,-\"'")
            if re.match(r"(?:call|text|email|meet) me\b", item.lower()):
                continue  # "email me the estimate tomorrow" asks BRAVO for something → the AI
            if 2 <= len(item) <= 300 and when.due_from(item):
                return {"add": _cap(item)}
    return None


INVOICE_DAYS = 14  # a normal net-14; after that it shows as overdue in the brief


def _invoice(cmd: dict, store: Any) -> str:
    from . import leadchat
    now = time.time()
    who, amt = cmd["invoice"], cmd.get("amount")
    note = ""
    if cmd.get("past"):  # build 351: "billed Ace 4500 on dec 1" — the invoice is dated that day, so it's late on time
        from .expenses import past_day
        at = now - 86400 if cmd["past"] == "yesterday" else past_day(cmd["past"], now)
        if at and at < now:
            lt0 = time.localtime(at)
            now = time.mktime((lt0.tm_year, lt0.tm_mon, lt0.tm_mday, 12, 0, 0, 0, 0, -1))
    if amt and not cmd.get("again") and not cmd.get("past"):  # build 362: the same invoice typed twice
        today = time.localtime(now)[:3]
        for x in open_invoices(store):
            if (x["who"].lower() == str(who).lower() and abs(x["amount"] - amt) < 0.005
                    and time.localtime(x.get("created") or 0)[:3] == today):
                return (f"🧾 “{x['text']}” is already on your list from today, so I didn't add it twice. "
                        f"If it's a second, separate invoice, say “billed {x['who']} {_cash(amt).lstrip('$')} again”.")
    hits = leadchat.match_lead(store.leads(), who)
    lead_undo: dict = {}
    if len(hits) == 1:
        ld = hits[0]
        who = ld["name"]
        lead_undo = {"lead_id": ld["id"], "lead_status": ld["status"],
                     "lead_value_was": (ld.get("value") or 0) if amt and not (ld.get("value") or 0) else None}
        if amt and not (ld.get("value") or 0):
            store.set_lead_value(ld["id"], amt)
        if ld["status"] not in ("won", "lost"):  # you only invoice work you got
            store.set_lead_status(ld["id"], "won")
            note = f" Marked “{who}” WON in Leads."
    text = f"Get paid: {who}" + (f" {_cash(amt)}" if amt else "") + \
        time.strftime(" (invoiced %b ", time.localtime(now)) + str(time.localtime(now).tm_mday) + ")"
    lt = time.localtime(now + INVOICE_DAYS * 86400)
    due = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 9, 0, 0, 0, 0, -1))
    tid = store.add_todo(text, due)
    remember_undo(invoice=tid, **lead_undo)
    if now < time.time() - 3600:  # dated in the past: count it in the month it was billed (recap uses created)
        store.db.execute("UPDATE todos SET created=? WHERE id=?", (now, tid))
    if due < time.time():
        late = int((time.time() - due) // 86400)
        return (f"🧾 Got it — invoiced {time.strftime('%b ', time.localtime(now))}{time.localtime(now).tm_mday}. "
                f"It was due by {time.strftime('%b ', lt)}{lt.tm_mday}, so it's already "
                f"{'late' if late < 1 else f'{late} day' + ('s' if late != 1 else '') + ' late'} — "
                f"it's in “who owes me money?” and your morning brief. Say “{who} paid” when it comes in.{note}")
    return (f"🧾 Got it — I'll watch for {who}'s payment. If it's not in by "
            f"{time.strftime('%A, %B ', lt)}{lt.tm_mday}, it shows up in your morning brief. "
            f"Say “{who} paid” when it comes in.{note}")


def _add_repeating(text: str, with_time: str, rule: str, store: Any) -> str:
    """"remind me to send invoices every monday" → one to-do that comes back each Monday (build 310)."""
    from . import when
    now = time.time()
    lt = time.localtime(now)
    midnight = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 1, 0, 0, -1))
    at = when.due_from(with_time, midnight)  # the time of day, read without "it's already past 7 today"
    h, mi = (time.localtime(at).tm_hour, time.localtime(at).tm_min) if at else (when.DEFAULT_HOUR, 0)
    item = _cap(text)
    same = _same_todo(item, store)
    if same and same.get("repeat") == rule:
        return f"🔁 “{same['text']}” is already on your list, {when.repeat_label(rule)}."
    first = when.next_due(rule, now, h, mi, first=True)
    new_id = store.add_todo(item, first, rule)
    _LAST_REMOVED.clear()
    _LAST_REMOVED.update(added=new_id, at=now)
    _touch(new_id)
    clock = time.strftime("%I:%M %p", time.localtime(first)).lstrip("0")
    return (f"🔁 Added “{item}” — {when.repeat_label(rule)} at {clock}. First one: {when.say(first, now)}. "
            "Tick it off and the next one appears by itself. (Changed your mind? Say “undo”.)"
            + when.early_hour_note(with_time, first))


def _paid_at(cmd: dict) -> tuple[float | None, str]:
    """When the money came in (build 349): (timestamp or None for now, ' on Dec 20' / ' yesterday' / '')."""
    if not cmd.get("past"):
        return None, ""
    import time as _t
    from .expenses import past_day, _day
    now = _t.time()
    if cmd["past"] == "yesterday":
        return now - 86400, " yesterday"
    at = past_day(cmd["past"], now)
    if not at or _t.localtime(at)[:3] == _t.localtime(now)[:3]:
        return None, ""
    return at, f" on {_day(at)}"


def _paid(cmd: dict, store: Any) -> str:
    who = cmd["paid"]
    at, on = _paid_at(cmd)
    words = _words(who)
    open_inv = [x for x in store.todos() if x["text"].lower().startswith("get paid:")
                and words <= _words(x["text"])]
    if len(open_inv) > 1:  # build 362: several invoices to the SAME name ("billed Ace … again") → oldest first
        same = [x for x in open_invoices(store) if x["id"] in {h["id"] for h in open_inv}]
        if len({x["who"].lower() for x in same}) == 1:
            open_inv = [min(open_inv, key=lambda x: (x.get("created") or 0, x["id"]))]
    if len(open_inv) > 1:
        # build 297: name them and say exactly what to type — "tick it in the To-do tab" was wrong advice for
        # "Bob paid 1000" (a tick marks the WHOLE invoice paid)
        ids = {h["id"] for h in open_inv}
        inv = [x for x in open_invoices(store) if x["id"] in ids][:4]
        part = cmd.get("part")
        how = (" paid half" if part == "half" else f" paid {_cash(part).lstrip('$')}" if part else " paid")
        owes = "; ".join(f"{x['who']} owes {_cash(x['amount'])}" if x["amount"] else x["who"] for x in inv)
        return (f"💵 Which {who}? {owes}. Say “{inv[0]['who']}{how}” (or the other name) and I'll log it.")
    if not open_inv:
        from . import leadchat
        if not leadchat.match_lead(store.leads(), who):
            return ""  # "my wife paid the bill" — not a customer of yours: let the AI answer
        part = cmd.get("part")
        if part == "half":  # build 277: half of the job value on the lead — never a guessed number
            d = next((x for x in leadchat.match_lead(store.leads(), who) if x.get("value")), None)
            if not d:
                return (f"💵 Half of what? I don't have an invoice or a job price for {who}. "
                        f"Say “{who} paid 3000” and I'll log it.")
            part = round(float(d["value"]) / 2, 2)
            store.audit(None, "owner", "money.in", json.dumps({"who": who[:60], "amt": part}), at=at)
            return (f"💵 Nice — ${part:,.0f} in from {who} (half of the ${float(d['value']):,.0f} job). Logged — "
                    f"it counts in “how much did I make this month?”. To track the other half, say "
                    f"“billed {who} {int(part) if part == int(part) else part}”.")
        if isinstance(part, (int, float)) and part > 0:  # build 273: money in with no invoice still counts
            store.audit(None, "owner", "money.in", json.dumps({"who": who[:60], "amt": round(float(part), 2)}), at=at)
            return (f"💵 Nice — {_cash(part)} in from {who}{on}. Logged — it counts in “how much did I make this month?”. "
                    f"(No open invoice for them, so nothing to tick off.)")
        return (f"💵 Nice — {who} paid. (There was no open invoice for them and no amount, so it isn't in your totals yet — "
                f"say “{who} paid 4500” to log it, or “billed {who} 4500” first next time.)")
    inv = open_inv[0]
    if cmd.get("part") is not None:
        # build 299: say the invoice's full name — "in from Bob" didn't show WHICH Bob it went to
        full = next((x["who"] for x in open_invoices(store) if x["id"] == inv["id"]), "") or who
        return _part_paid(inv, cmd["part"], full, store, at, on)
    store.complete_todo(int(inv["id"]), at=at)
    remember_undo(ticked=int(inv["id"]), label=inv["text"])  # build 443: a wrong "Ace paid" can be taken back
    return f"💵 Paid{on} — ticked off “{open_inv[0]['text']}”. Nice. (Wrong? Say “undo”.)"


def _part_paid(inv: dict, part, who: str, store: Any, at: float | None = None, on: str = "") -> str:
    """Lower what's still owed; tick it off only when the money covers the whole amount."""
    m = _AMT_IN.search(inv["text"])
    owed = float(m.group(1).replace(",", "")) if m else 0
    if not owed:
        return (f"💵 Noted — but I don't know the total on “{inv['text']}”, so it stays open. When it's all in, "
                f"say “{who} paid in full”.")
    got = owed / 2 if part == "half" else float(part)
    if got >= owed - 0.005:
        store.complete_todo(int(inv["id"]), at=at)
        extra = got - owed
        return (f"💵 Paid in full{on} — ticked off “{inv['text']}”. Nice." +
                (f" (That's ${extra:,.0f} more than the ${owed:,.0f} still owed — worth a look.)" if extra >= 1 else ""))
    left = owed - got
    p = re.search(r"\$([\d,]+(?:\.\d\d)?) paid so far", inv["text"])
    so_far = (float(p.group(1).replace(",", "")) if p else 0) + got
    base = re.sub(r";? ?\$[\d,]+(?:\.\d\d)? paid so far", "", inv["text"])
    money = (lambda v: f"${v:,.2f}".replace(".00", "") if v != int(v) else f"${v:,.0f}")  # noqa: E731
    base = base[:m.start()] + money(left) + base[m.end():]
    note = f"{money(so_far)} paid so far"
    text = base[:-1] + f"; {note})" if base.endswith(")") else f"{base} ({note})"
    store.set_todo_text(int(inv["id"]), text)
    store.audit(None, "owner", "money.part", json.dumps({"todo": int(inv["id"]), "amt": round(got, 2)}), at=at)
    return f"💵 Got it — {money(got)} in from {who}{on}. {money(left)} still owed; it stays on your list."



def _todo_key(text: str) -> str:
    """"The inspection" and "Inspection" are the same to-do; so are "call the supplier." and "Call the supplier"."""
    t = " ".join(str(text).lower().split()).strip(" .!?,;:")
    return re.sub(r"^(?:the|a|an|my)\s+", "", t)


def _same_todo(item: str, store: Any) -> dict | None:
    key = _todo_key(item)
    return next((t for t in store.todos() if _todo_key(t["text"]) == key), None)


def _day_list(day: str, store: Any, now: float | None = None) -> str:
    """To-dos due on one day (or the next 7 days) — "what do I have tomorrow?" without the AI."""
    import time as _t
    from . import when
    now = now or _t.time()
    if day == "this week":
        lt = _t.localtime(now)
        start = _t.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
        end, label = start + 7 * 86400, "in the next 7 days"
    else:
        hit = when.due_from("x " + day, now)
        if not hit:
            return ""
        lt = _t.localtime(hit)
        start = _t.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
        end = _t.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 23, 59, 59, 0, 0, -1))
        label = "tomorrow" if day == "tomorrow" else "on " + _t.strftime("%A, %B ", lt) + str(lt.tm_mday)
    items = sorted((t for t in store.todos() if t.get("due") and start <= float(t["due"]) <= end),
                   key=lambda t: t["due"])
    if not items:
        loose = sum(1 for t in store.todos() if not t.get("due"))
        return (f"📅 Nothing scheduled {label}." + (f" {loose} to-do{'s' if loose != 1 else ''} on your list "
                "have no day yet — say “what's on my to-do list?”." if loose else ""))
    lines = [f"• {t['text']} — {when.say(float(t['due']), now)}" for t in items[:15]]
    return f"📅 {len(items)} {label}:\n" + "\n".join(lines)


_FILLER = {"the", "a", "an", "my", "our", "that", "this", "to", "for", "with", "and", "of", "on", "at", "in"}


def _close_match(query: str, text: str) -> bool:
    """The whole to-do, or at least two of its real words — enough to act on "cancel …" / "skip …"."""
    if _todo_key(query) == _todo_key(text):
        return True
    q = {w for w in _words(query) if w not in _FILLER}
    return len(q) >= 2 and q <= {w for w in _words(text) if w not in _FILLER}


def _one_typo(a: str, b: str) -> bool:
    """True if a and b differ by one letter added, dropped or changed ("cal"/"call", "suplier"/"supplier")."""
    if a == b or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) == 1
    s, l = (a, b) if len(a) < len(b) else (b, a)
    return any(l[:k] + l[k + 1:] == s for k in range(len(l)))


def _near_dupe(item: str, store: Any, skip: int | None = None) -> dict | None:
    """An open to-do that's the same words with one small typo — "Cal the supplier" vs "Call the supplier".
    Names and numbers don't count ("Call Bob" / "Call Rob", "Order 2x4s" / "Order 2x6s" are different jobs)."""
    words = _todo_key(item).split()
    for t in store.todos():
        if t["id"] == skip:
            continue
        other = _todo_key(t["text"]).split()
        if len(other) != len(words) or len(words) < 2:
            continue
        diff = [(x, y) for x, y in zip(words, other) if x != y]
        if len(diff) != 1:
            continue
        x, y = diff[0]
        if any(c.isdigit() for c in x + y) or not (x.isalpha() and y.isalpha()):
            continue
        mid = item.split()[1:] + t["text"].split()[1:]  # first words are capitalized anyway
        if any(w[:1].isupper() and w.lower() in (x, y) for w in mid):  # a Name mid-sentence
            continue
        if min(len(x), len(y)) >= 3 and _one_typo(x, y):
            return t
    return None

def run(cmd: dict, store: Any) -> str:
    if cmd.get("say"):
        return cmd["say"]
    if cmd.get("invoice"):
        return _invoice(cmd, store)
    if cmd.get("paid"):
        return _paid(cmd, store)
    if cmd.get("deposit_q"):
        w = cmd["deposit_q"]
        w = w[:1].upper() + w[1:]
        when_ = f" {cmd['past']}" if cmd.get("past") else ""  # build 350: keep the day for the follow-up
        return (f"💵 Nice — how much was {w}'s deposit? Say “{w} paid 2000{when_}” (with the real amount) and I'll log it "
                "and take it off what they owe.")
    if cmd.get("month_of") or cmd.get("year_of"):
        from . import recap
        return (recap.named_month(store, cmd["month_of"], cmd.get("year")) if cmd.get("month_of")
                else recap.year_summary(store, cmd["year_of"]))
    if cmd.get("month"):
        from . import recap
        return recap.month_summary(store, last=cmd["month"] == "last")
    if cmd.get("came_in"):
        from .recap import collected
        now_ = time.time()
        lt = time.localtime(now_)
        mid = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
        span = cmd["came_in"]
        start, end = {"today": (mid, now_ + 1), "yesterday": (mid - 86400, mid),
                      "this week": (mid - lt.tm_wday * 86400, now_ + 1),
                      "last week": (mid - (lt.tm_wday + 7) * 86400, mid - lt.tm_wday * 86400),
                      "this year": (time.mktime((lt.tm_year, 1, 1, 0, 0, 0, 0, 0, -1)), now_ + 1)}[span]
        got = collected(store, start, end)
        label = span + (" (since Monday)" if span == "this week" else "")
        if not got:
            return f"💵 Nothing came in {label}, by my records. When a customer pays, say “Ace Plumbing paid”."
        return f"💵 {_cash(got)} came in {label}. (Say “who owes me?” for what's still out.)"
    if cmd.get("write_off") or cmd.get("nonpay"):  # build 392
        key = cmd.get("write_off") or cmd["nonpay"]
        w = _words(key) - {"mr", "mrs", "ms"}
        hits = [x for x in open_invoices(store) if w and w <= _words(x["who"])]
        if not hits:
            return ""  # not one of the owner's invoices — the AI (it's just talk)
        if len(hits) > 1:
            return "🧾 Which one? " + "; ".join(f"“{h['text']}”" for h in hits[:4]) + ". Say it with the amount."
        x = hits[0]
        amt = f" {_cash(x['amount'])}" if x["amount"] else ""
        if cmd.get("nonpay"):
            from . import when as _when
            days = int((time.time() - float(x.get("created") or time.time())) // 86400)
            late = late_days(x["due"], time.time()) if x.get("due") else None
            age = f"invoiced {days} day{'s' * (days != 1)} ago" + (f", {late} day{'s' * (late != 1)} late" if late else "")
            return (f"😕 {x['who']}{amt} — {age}. Your options:\n"
                    f"• Chase it: “remind me to call {x['who']} tomorrow”, or ask me to draft a firm, polite payment "
                    f"reminder you can send.\n"
                    f"• Give up on it: say “write off {x['who']}” — it comes off “who owes me” (I keep the record, "
                    f"and “undo” puts it back).")
        old = x["text"]
        store.set_todo_text(x["id"], "Written off: " + old[len("Get paid:"):].strip())
        store.complete_todo(x["id"], True)
        remember_undo(renamed=x["id"], old_text=old, untick=True)
        return (f"🧾 Written off: {x['who']}{amt}. It's off “who owes me” and won't count as money in. I kept the "
                "record in your done list. (Wrong? Say “undo”.)")
    if cmd.get("void_inv"):  # build 378
        w = _words(cmd["void_inv"]) - {"mr", "mrs", "ms"}
        hits = [x for x in open_invoices(store) if w and w <= _words(x["who"])]
        if not hits:
            return ""
        if len(hits) > 1:
            return "🧾 Which one? " + "; ".join(f"“{h['text']}”" for h in hits[:4]) + ". Say it with the amount, e.g. " \
                f"“delete Get paid: {hits[0]['who']} {_cash(hits[0]['amount'])}”."
        x = hits[0]
        row = store.todo(x["id"])
        store.delete_todo(x["id"])
        remember_undo(row=dict(row))
        return f"🧾 Cancelled the invoice: “{x['text']}” — it's off “who owes me”. (Wrong? Say “undo”.)"
    if cmd.get("paid_q") and cmd.get("late_q"):  # "is the truck late?" — not a customer: the AI
        w = _words(cmd["paid_q"]) - {"mr", "mrs", "ms"}
        if not (w and any(w <= _words(x["text"][9:]) for x in store.todos(include_done=True)
                          if x["text"].lower().startswith("get paid:"))):
            return ""
        from . import when as _when
        now_ = time.time()
        open_ = [x for x in open_invoices(store) if w <= _words(x["who"])]
        if open_:  # say the due date, not just "not due yet"
            bits = []
            for x in open_:
                due = _when.say(x["due"], now_) if x.get("due") else "no due date set"
                late = late_days(x["due"], now_) if x.get("due") else None
                bits.append(f"{x['who']} {_cash(x['amount'])}" if x["amount"] else x["who"])
                bits[-1] += (f" was due {due} — {late} day{'s' * (late != 1)} late" if late
                             else f" is due {due}" if x.get("due") else f" — {due}")
            return "💵 " + "; ".join(bits) + f". Say “{open_[0]['who']} paid” when it comes in."
    if cmd.get("paid_q"):
        return _paid_q(cmd["paid_q"], store)
    if cmd.get("owed"):
        return _owed(store)
    if cmd.get("change_order"):
        return _change_order(cmd["change_order"], cmd["amount"], store)
    if cmd.get("who_ask"):
        inv = open_invoices(store)
        if cmd["who_ask"] == "paid":
            if not inv:
                return "💵 Which customer paid? You don't have any open invoices right now."
            names = "; ".join(f"{x['who']}" + (f" {_cash(x['amount'])}" if x["amount"] else "") for x in inv[:6])
            return f"💵 Which customer paid? Open: {names}. Say “{inv[0]['who']} paid”."
        amt = int(cmd["amount"]) if cmd.get("amount") and float(cmd["amount"]).is_integer() else cmd.get("amount")
        return (f"🧾 Which customer? I need a name so I can track it — say “billed Ace Plumbing {amt or 4500}”. "
                "(Nothing saved yet.)")
    if cmd.get("nudge_all"):
        now = time.time()
        late = [x for x in open_invoices(store) if (x["due"] or now + 1) < now]
        if not late:
            return "💵 Nobody's late right now — no reminders needed." + (" (Say “who owes me” to see what's open.)"
                                                                          if open_invoices(store) else "")
        parts = [_nudge(x["who"], store).split("\n\n")[1] for x in late[:8]]
        heads = [" ".join(p[:1].upper() + p[1:] for p in x["who"].split()) for x in late[:8]]
        return ("✍️ Reminders for everyone who's late (I didn't send anything — copy each one into a text or email):\n\n"
                + "\n\n".join(f"{h}:\n{p}" for h, p in zip(heads, parts)))
    if cmd.get("nudge"):
        return _nudge(cmd["nudge"], store)
    if cmd.get("owe_q"):
        return _owe_q(cmd["owe_q"], store)
    if cmd.get("quote_q"):
        return _quote_q(cmd["quote_q"], store)
    if cmd.get("move") or cmd.get("remove"):
        q = cmd.get("move") or cmd.get("remove")
        hits = find(store, q)
        if cmd.get("move") and q.lower().strip() in ("it", "that", "this", "that one", "this one", "that to-do", "that todo"):
            import time as _tt  # build 445: "that can wait till monday" right after adding one
            row = store.todo(int(_LAST_TODO["id"])) if _LAST_TODO and _tt.time() - _LAST_TODO["at"] <= 15 * 60 else None
            hits = [row] if row and not row["done"] else []
        if "paid" not in q.lower():
            hits = [h for h in hits if not h["text"].lower().startswith("get paid:")]
        if cmd.get("strict"):  # "cancel the order" must not delete "Order lumber for the deck"
            hits = [h for h in hits if _close_match(q, h["text"])]
        if not hits:
            return ""  # not something on the list ("move the truck to Friday") → the AI
        if len(hits) > 1:
            opts = "; ".join(f"“{h['text']}”" for h in hits[:4])
            return f"✅ Which one? {opts}. Say it a bit more exactly."
        t = hits[0]
        if cmd.get("remove") and cmd.get("skip") and t.get("repeat"):
            # build 397: "skip the call the bank reminder" deleted a REPEATING reminder for good — skip one instead
            return run({"skip_repeat": t["text"]}, store)
        if cmd.get("remove"):
            import time as _t
            _LAST_REMOVED.clear()
            _LAST_REMOVED.update(row=dict(t), at=_t.time())
            store.delete_todo(int(t["id"]))
            return f"🗑 Removed “{t['text']}” from your list. (Wrong one? Say “undo”.)"
        import time as _t
        from . import when
        if cmd.get("shift"):
            due = max(t.get("due") or _t.time(), _t.time()) + cmd["shift"]
        else:
            if when.past_when(cmd["when"], whole=True):  # build 359: "move it to last friday" — that's gone
                left = f", still due {when.say(t['due'], _t.time())}" if t.get("due") else ""
                return (f"⏰ {cmd['when'].strip().capitalize()} has already passed, so I left “{t['text']}” as it was"
                        f"{left}. Say “move {t['text'][:40].lower()} to tomorrow” (or another day).")
            rule, rest_ = when.repeat_from(cmd["when"])
            if rule and len(when.strip(rest_).strip()) < 2:
                # build 398: "change the invoices reminder to thursdays" — a new repeat rule, not a one-off date
                lt = time.localtime(t["due"]) if t.get("due") else None
                at = when.due_from(rest_, time.mktime(time.localtime()[:3] + (0, 0, 1, 0, 0, -1))) if rest_.strip() else None
                h, mi = (time.localtime(at).tm_hour, time.localtime(at).tm_min) if at else \
                    ((lt.tm_hour, lt.tm_min) if lt else (when.DEFAULT_HOUR, 0))
                nxt = when.next_due(rule, _t.time(), h, mi, first=True)
                was = when.repeat_label(t["repeat"]) if t.get("repeat") else ""
                store.set_todo_repeat(int(t["id"]), rule)
                store.set_todo_due(int(t["id"]), nxt)
                remember_undo(rerule=int(t["id"]), old_repeat=t.get("repeat"), old_due=t.get("due"))
                return (f"🔁 “{t['text']}” now repeats {when.repeat_label(rule)}" + (f" (was {was})" if was else "")
                        + f". Next one: {when.say(nxt, _t.time())}. (Wrong? Say “undo”.)")
            due = _move_due(cmd["when"])
        if not due:
            return ""  # "push the deck to the back yard" — not a time; let the AI answer
        store.set_todo_due(int(t["id"]), due)
        remember_undo(moved=int(t["id"]), old_due=t.get("due"))
        _touch(int(t["id"]))  # build 444: "undo" puts the old time back
        return f"⏰ Moved “{t['text']}” — due {when.say(due, _t.time())}. (Wrong? Say “undo”.)" + ("" if when.HOLIDAY.search(" " + str(cmd.get("when") or "").lower() + " ") else when.rolled_note(due, t["text"], _t.time()))
    if cmd.get("done"):
        hits = find(store, cmd["done"])
        fm = re.match(r"^(?:get|buy|grab|pick up|collect|fetch) (.+)$", cmd["done"].lower())
        if not hits and fm:  # build 317: "got the screws" / "bought the screws" ticks off "Pick up screws"
            hits = [h for h in find(store, fm.group(1)) if re.match(
                r"^(?:get|buy|grab|pick up|pickup|collect|fetch|order|go get|run to|stop by)\b", h["text"].lower())]
            if hits and fm.group(0).startswith("get ") and len(hits) == 1:
                # "got the permits" can mean the city issued them — ask instead of ticking (build 235's rule)
                return (f"✅ Did you mean “{hits[0]['text']}”? Say “done with {hits[0]['text'].lower()}” and I'll "
                        "tick it off.")
        if "paid" not in cmd["done"].lower():  # "done: bob smith" means the job, not "Bob Smith paid you"
            hits = [h for h in hits if not h["text"].lower().startswith("get paid:")]
        if not hits and cmd.get("loose"):
            return ""  # not about the to-do list after all → the AI answers
        if not hits:
            return f"✅ I couldn't find “{cmd['done']}” on your list. Say “what's on my to-do list?” to see it."
        if len(hits) > 1:
            opts = "; ".join(f"“{h['text']}”" for h in hits[:4])
            return f"✅ Which one? {opts}. Say it a bit more exactly."
        store.complete_todo(int(hits[0]["id"]))
        remember_undo(ticked=int(hits[0]["id"]), label=hits[0]["text"])  # build 443: "undo"
        nxt = ""
        if hits[0].get("repeat"):  # build 311: say when it comes back
            from . import when
            again = [t for t in store.todos() if t["text"] == hits[0]["text"] and t.get("repeat") and t.get("due")]
            if again:
                nxt = f" 🔁 Next one: {when.say(min(t['due'] for t in again))}."
        return f"✅ Ticked off: “{hits[0]['text']}”.{nxt} (Mis-tap? Say “undo”.)"
    if cmd.get("repeats"):
        from . import when
        rows = [t for t in store.todos() if t.get("repeat")]
        if not rows:
            return "🔁 Nothing repeats yet. Say e.g. “remind me to send invoices every Monday”."
        lines = [f"• {t['text']} — {when.repeat_label(t['repeat'])}" + (f" (next: {when.say(t['due'])})" if t.get("due") else "")
                 for t in rows[:15]]
        return f"🔁 {len(rows)} repeating:\n" + "\n".join(lines) + "\nTo stop one, say e.g. “stop the " + \
            rows[0]["text"].lower() + " reminder”."
    if cmd.get("stop_repeat") or cmd.get("skip_repeat"):
        from . import when
        hits = _repeating_hits(store, cmd.get("stop_repeat") or cmd.get("skip_repeat"))
        if not hits:  # not one of the repeating reminders → read it the way it was read before build 311
            again = parse(cmd.get("said", ""), _plain=True)
            if again:
                return run(again, store)
            if re.search(r"\bremind|\brepeat", cmd.get("said", "").lower()):  # clearly about a reminder: answer here
                what = cmd.get("stop_repeat") or cmd.get("skip_repeat")
                return (f"🔁 I don't have a repeating reminder for “{what}”. Say “what repeats” to see them — or "
                        "remove a one-off to-do by saying e.g. “delete " + what + "”.")
            return ""
        if len(hits) > 1:
            opts = "; ".join(f"“{h['text']}” ({when.repeat_label(h['repeat'])})" for h in hits[:4])
            return f"🔁 Which one? {opts}. Say it a bit more exactly."
        t = hits[0]
        if cmd.get("skip_repeat"):
            lt = time.localtime(t["due"]) if t.get("due") else None
            nxt = when.next_after(t["repeat"], t.get("due"), time.time(),
                                  lt.tm_hour if lt else when.DEFAULT_HOUR, lt.tm_min if lt else 0)
            store.set_todo_due(int(t["id"]), nxt)
            return f"⏭ Skipped one — “{t['text']}” is next due {when.say(nxt)}. It still repeats {when.repeat_label(t['repeat'])}."
        _LAST_REMOVED.clear()
        _LAST_REMOVED.update(row=dict(t), at=time.time())
        store.delete_todo(int(t["id"]))
        return (f"🛑 Stopped “{t['text']}” — it won't come back {when.repeat_label(t['repeat'])} any more, and it's off "
                "your list. (Wrong one? Say “undo”.)")
    if cmd.get("undo"):
        import time as _t
        row, added = _LAST_REMOVED.get("row"), _LAST_REMOVED.get("added")
        fresh = _t.time() - _LAST_REMOVED.get("at", 0) <= 15 * 60
        last = dict(_LAST_REMOVED) if fresh else {}
        if last.get("ticked"):  # build 443: "done buy screws" / "Ace paid" → "undo" unticks it (and its repeat copy)
            _LAST_REMOVED.clear()
            row = store.todo(int(last["ticked"]))
            if not row:
                return "↩️ That to-do is already gone."
            if not row["done"]:
                return f"↩️ “{row['text']}” is already back on your list."
            store.complete_todo(int(row["id"]), False)
            paid = row["text"].lower().startswith("get paid:")
            return (f"↩️ Unticked “{row['text']}” — " +
                    ("it's open again and out of your collected total." if paid else "it's back on your list."))
        if last.get("lead_change"):  # build 442: "Maria Garcia said yes" / "… is worth 5000" → "undo"
            _LAST_REMOVED.clear()
            lid = int(last["lead_change"])
            if not store.lead(lid):
                return "↩️ That lead is already gone."
            if last.get("was_status"):
                store.set_lead_status(lid, last["was_status"])
            if last.get("was_value") is not None:
                store.set_lead_value(lid, last["was_value"])
            price = (f"its old price (${float(last['was_value']):,.0f})" if last.get("was_value") else "no price")
            parts = ([last["was_status"]] if last.get("was_status") else []) + \
                ([price] if last.get("was_value") is not None else [])
            return f"↩️ Put “{last['label']}” back to {' and '.join(parts)}."
        if last.get("lead_note"):  # build 441: "Maria Garcia lives at 12 Main St" → "undo"
            _LAST_REMOVED.clear()
            if not store.lead(int(last["lead_note"])):
                return "↩️ That lead is already gone."
            store.set_lead_note(int(last["lead_note"]), last["old_note"])
            return f"↩️ Took back that note on {last['label']}."
        if last.get("service"):  # build 450: "changed the oil today" → "undo"
            _LAST_REMOVED.clear()
            store.delete_service(int(last["service"]))
            if last.get("service_expense"):
                store.delete_expense(int(last["service_expense"]))
            if last.get("service_todo") and store.todo(int(last["service_todo"])):
                store.complete_todo(int(last["service_todo"]), False)
            return "↩️ Took that service back off your truck's log" + (" (and its expense)." if last.get("service_expense") else ".")
        if last.get("trip"):  # build 407: "drove 45 miles" → "undo"
            _LAST_REMOVED.clear()
            store.delete_trip(int(last["trip"]))
            return "↩️ Took back those miles — they're off your mileage log."
        if last.get("expense"):  # build 361: "spent 300 on lumber" → "undo"
            _LAST_REMOVED.clear()
            if not any(e["id"] == last["expense"] for e in store.expenses()):
                return "↩️ That expense is already gone."
            store.delete_expense(int(last["expense"]))
            return f"↩️ Took back the expense: {last.get('label', '')}. It's off your totals."
        if last.get("invoice"):  # "billed Ace 4500" → "undo": the invoice, and what billing changed on the lead
            _LAST_REMOVED.clear()
            inv = store.todo(int(last["invoice"]))
            if not inv or inv.get("done"):
                return "↩️ That invoice was already paid or removed — fix it in ✅ To-do or 💰 Money."
            store.delete_todo(int(last["invoice"]))
            if last.get("lead_id"):
                if last.get("lead_status"):
                    store.set_lead_status(int(last["lead_id"]), last["lead_status"])
                if last.get("lead_value_was") is not None:
                    store.set_lead_value(int(last["lead_id"]), last["lead_value_was"])
            return f"↩️ Took back the invoice: “{inv['text']}”."
        if last.get("moved"):  # build 444: "move buy screws to friday" → "undo"
            _LAST_REMOVED.clear()
            row = store.todo(int(last["moved"]))
            if not row:
                return "↩️ That to-do is gone now — nothing to put back."
            store.set_todo_due(int(row["id"]), last.get("old_due"))
            from . import when as _w
            back = f"due {_w.say(last['old_due'], _t.time())}" if last.get("old_due") else "no due time"
            return f"↩️ Put “{row['text']}” back to {back}."
        if last.get("rerule"):  # build 398
            _LAST_REMOVED.clear()
            tid = int(last["rerule"])
            if not store.todo(tid):
                return "↩️ That to-do is gone now — nothing to put back."
            store.set_todo_repeat(tid, last.get("old_repeat"))
            store.set_todo_due(tid, last.get("old_due"))
            return f"↩️ Put it back the way it was: “{store.todo(tid)['text']}”."
        if last.get("renamed"):  # build 371
            _LAST_REMOVED.clear()
            if not store.todo(int(last["renamed"])):
                return "↩️ That to-do is gone now — nothing to put back."
            store.set_todo_text(int(last["renamed"]), last["old_text"])
            if last.get("untick"):  # build 392: an invoice written off → open again
                store.complete_todo(int(last["renamed"]), False)
                return f"↩️ Put it back: “{last['old_text']}” is open again."
            return f"↩️ Changed it back to “{last['old_text']}”."
        if last.get("expense_row"):  # build 369: "delete the gas expense" → "undo"
            _LAST_REMOVED.clear()
            e = last["expense_row"]
            store.add_expense(e["amount"], e["what"], e["created"], e.get("lead_id"))
            return f"↩️ Put the expense back: {_cash(e['amount'])} — {e['what']}."
        if last.get("lead_row"):  # build 365: "delete lead Deck Co" → "undo"
            _LAST_REMOVED.clear()
            store.restore_lead(last["lead_row"])
            return f"↩️ Put “{last['lead_row']['name']}” back in your leads."
        if last.get("lead"):  # "new lead: Deck Co" → "undo"
            _LAST_REMOVED.clear()
            ld = store.lead(int(last["lead"]))
            if not ld:
                return "↩️ That lead is already gone."
            store.delete_lead(int(last["lead"]))
            return f"↩️ Took back the lead “{ld['name']}”."
        if not (row or added) or not fresh:
            if cmd.get("bare"):  # build 292: a plain "undo" — the AI can't take anything back, so say so here
                return ("↩️ Nothing for me to undo right now. Straight after it, I can take back a to-do, an expense, "
                        "an invoice or a new lead you added by chat (for 15 minutes). For a payment, say e.g. "
                        "“Ace Plumbing didn't pay”, or fix it in the 💰 Money tab.")
            return ""  # "I didn't mean that" with nothing of mine to undo → the AI (it may be about something else)
        _LAST_REMOVED.clear()
        if added:  # build 269: undo an add made by chat (e.g. a typo'd copy)
            gone = store.todo(added)
            if not gone or gone.get("done"):
                return ""
            store.delete_todo(added)
            return f"↩️ Took “{gone['text']}” back off your list."
        store.restore_todo(row)
        return f"↩️ Put “{row['text']}” back on your list" + (" with its due time." if row.get("due") else ".")
    if cmd.get("next"):
        import time as _t
        from . import when
        now = _t.time()
        todos = store.todos()
        if not todos:
            return "✅ Your to-do list is empty — nothing next. Say “add …” to put something on it."
        timed = sorted((d for d in todos if d.get("due")), key=lambda d: d["due"])
        pick = timed[0] if timed and timed[0]["due"] < now + 36 * 3600 else min(todos, key=lambda d: d.get("created") or 0)
        why = ""
        if pick.get("due"):
            why = (f" — it was due {when.say(pick['due'], now)}" if pick["due"] < now - 60
                   else f" — due {when.say(pick['due'], now)}")
        elif len(todos) > 1:
            why = " — it's been on your list longest"
        rest = len(todos) - 1
        return (f"👉 Next: {pick['text']}{why}." + (f" ({rest} more after that.)" if rest else "")
                + f" When it's finished, say “done {pick['text'][:40].lower()}”.")
    if cmd.get("finished"):
        import time as _t
        now = _t.time()
        lt = _t.localtime(now)
        midnight = _t.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 0, 0, 0, 0, 0, -1))
        span = cmd["finished"]
        start, end = {"today": (midnight, now + 1), "yesterday": (midnight - 86400, midnight),
                      "this week": (midnight - lt.tm_wday * 86400, now + 1)}[span]
        rows = [d for d in store.todos(include_done=True) if d.get("done") and d.get("done_at")
                and start <= d["done_at"] < end]
        if not rows:
            return f"✅ Nothing ticked off {span} yet." + ("" if span == "yesterday" else
                                                           " Say “done <thing>” when you finish one.")
        rows.sort(key=lambda d: d["done_at"])
        lines = [f"• {d['text']}" for d in rows[:20]] + ([f"…and {len(rows) - 20} more"] if len(rows) > 20 else [])
        return f"✅ {len(rows)} done {span}" + (" (since Monday)" if span == "this week" else "") + ":\n" + "\n".join(lines)
    if cmd.get("rename"):
        hits = find(store, cmd["rename"].lower())
        new = cmd["to"][:200]
        if not hits or not new:
            return ""  # "rename my file to x" — not a to-do; the AI can help
        if len(hits) > 1:
            return ("✏️ Which one? " + "; ".join(f"“{h['text']}”" for h in hits[:4])
                    + ". Say the full name: “rename <to-do> to <new words>”.")
        old = hits[0]
        new = new[0].upper() + new[1:]
        store.set_todo_text(old["id"], new)
        remember_undo(renamed=old["id"], old_text=old["text"])
        return f"✏️ Renamed “{old['text']}” → “{new}”" + (" (its due time stays)." if old.get("due") else ".") + \
            " (Wrong? Say “undo”.)"
    if cmd.get("day"):
        return _day_list(cmd["day"], store)
    if cmd.get("due"):
        import time as _t
        from . import when
        now = _t.time()
        lt = _t.localtime(now)
        end = _t.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, 23, 59, 59, 0, 0, -1))
        due = store.due_todos(now=now, within=end - now)
        if cmd.get("overdue"):
            late = [d for d in due if d["due"] < now - 60]
            if not late:
                n = len(store.todos())
                return "⏰ Nothing overdue." + (f" {n} open on your list — say “what's on my to-do list?”." if n else "")
            lines = [f"• {d['text']} — was due {when.say(d['due'], now)}" for d in late[:15]]
            return f"⏰ {len(late)} overdue:\n" + "\n".join(lines)
        if not due:
            n = len(store.todos())
            return "⏰ Nothing due today." + (f" {n} open on your list — say “what's on my to-do list?”." if n else "")
        lines = [f"• {d['text']} — {'overdue' if d['due'] < now - 3600 else when.say(d['due'], now)}" for d in due[:15]]
        return f"⏰ {len(due)} due today:\n" + "\n".join(lines)
    if cmd.get("show"):
        todos = store.todos()
        if not todos:
            return "✅ Your to-do list is empty."
        lines = [f"• {t['text']}" for t in todos[:15]]
        more = f"\n…and {len(todos) - 15} more in the ✅ To-do tab." if len(todos) > 15 else ""
        return f"✅ {len(todos)} on your list:\n" + "\n".join(lines) + more
    item = cmd["add"]
    from . import when
    pm = when.past_when(item)
    if pm:  # build 357: "remind me to call bob last friday" — that's gone (rule lives in when.py since 358)
        what = _cap(item[:pm.start()].strip())
        return (f"⏰ {pm.group(1).strip().capitalize()} has already passed, so I can't remind you then. When should I? "
                f"Say “remind me to {what[:1].lower() + what[1:]} today at 3” or “…tomorrow” — or “done {what.lower()}” "
                f"if it's already done.")
    rule, rest = when.repeat_from(item)
    if rule and len(when.strip(rest)) >= 2:
        return _add_repeating(when.strip(rest), rest, rule, store)
    same = _same_todo(item, store)
    if same:
        return f"✅ “{same['text']}” is already on your to-do list."
    due = when.due_from(item)
    if due:
        item = when.strip(item)
        item = _cap(item)
        same = _same_todo(item, store)
        if same:  # "remind me in 2 hours to call the supplier" when it's already listed: keep the time (build 260)
            if same.get("due") and abs(float(same["due"]) - due) < 60:
                return f"✅ “{same['text']}” is already on your list, due {when.say(due)}."
            store.set_todo_due(same["id"], due)
            return (f"⏰ “{same['text']}” was already on your list — now due {when.say(due)}. It shows at the top "
                    "of BRAVO on your phone and in the morning brief when it's due.")
    new_id = store.add_todo(item, due)
    import time as _t
    _LAST_REMOVED.clear()
    _LAST_REMOVED.update(added=new_id, at=_t.time())
    _touch(new_id)
    near = _near_dupe(item, store, new_id)
    if due:
        note = (f" ⏰ Due {when.say(due)} — when it's due it shows at the top of BRAVO on your phone "
                f"and in the morning brief. (Your phone won't buzz if BRAVO isn't open.)")
        note += when.rolled_note(due, item, _t.time())  # build 346: a date that just passed → next year
        note += when.early_hour_note(cmd["add"], due)
    elif _WHEN.search(item.lower()):
        note = " I couldn't tell the exact time, so it has no due time — it's on your list in the ✅ To-do tab."
    else:
        note = ""
    if near:
        note += (f" Looks a lot like “{near['text']}” — already on your list. Same thing? Say “undo”.")
    return f"✅ Added to your to-do list: “{item}”.{note}"
