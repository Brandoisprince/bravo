"""Leads by chat — "new lead: Ace Plumbing — no website", "add Bay Builders to my leads",
"who do I need to follow up with?". Fixed parser, no AI: works with no brain set up. Only adds a
lead or reads the pipeline — never contacts anyone, never changes or deletes a lead."""
from __future__ import annotations

import re
import time
from typing import Any

FOLLOW_UP_DAYS = 3
_PIPE = r"(?:leads?|pipeline|prospects?|lead list)"
_ADD = [
    re.compile(r"^(?:add (?:a )?(?:new )?lead|new lead)[:,]? (.+)$"),
    re.compile(r"^lead ?[:\-–—] ?(.+)$"),          # bare "lead" needs a colon: "lead paint rules" is a question
    re.compile(rf"^(?:add|put) (.+?) (?:to|on|in) (?:my|the) {_PIPE}$"),
    # build 336: "add Joe's Roofing as a lead", "Joe's Roofing is a new lead", "save Joe's Roofing as a lead"
    re.compile(r"^(?:add|save|put|make) (.+?) (?:as|in as) (?:a )?(?:new |potential )?(?:lead|prospect)$"),
    re.compile(r"^(.+?) is a (?:new |potential |possible )?(?:lead|prospect)$"),
]
# build 336: "tell me about Sun Valley Pools", "what's Sun Valley Pools' number" — read the lead back (no AI)
_INFO = re.compile(r"^(?:tell me about|what do (?:i|we) (?:know|have) (?:about|on)|info on|details (?:on|for)|"
                   r"(?:show me |read me |any |my |what are (?:my|the) )?notes (?:on|for|about)|"  # build 395
                   r"pull up|look up|show me|what(?:'?s| is) (?:the )?(?:status|deal) (?:of|on|with)|where are we with|"
                   r"when did (?:i|we) last (?:talk to|hear from|contact)|how(?:'?s| is) it going with) (?:the )?(.+?)(?: lead)?\??$"
                   r"|^what(?:'?s| is) (?:the )?(.+?)(?:'s?|’s?) (?:phone(?: number)?|number|website|site|address|info)\??$"
                   r"|^(?:what(?:'?s| is) the )?(?:phone(?: number)?|number|website) (?:for|of) (?:the )?(.+?)\??$"
                   # build 440: "where does Maria Garcia live", "where's the Garcia job", "Maria Garcia's email",
                   # "give me Maria Garcia's info"
                   r"|^where (?:does|do) (?:the )?(.+?) live\??$|^where(?:'?s| is) (?:the )?(.+?) (?:job|house|place|project)\??$"
                   r"|^(?:(?:give me|send me|show me|what(?:'?s| is)) )?(?:the )?(.+?)(?:'s?|’s?) (?:e-?mail(?: address)?|cell(?: number)?|"
                   r"contact(?: info)?|info|details|phone(?: number)?|number|address)\??$"
                   # build 419: "how much is Ace Plumbing worth?", "what's the Ace job worth?"
                   r"|^(?:how much is|what(?:'?s| is)) (?:the )?(.+?)(?: job| deal| quote| lead)? (?:worth|quoted at)\??$")
_PITCH = re.compile(r"^(?:(?:can you |could you |please )?(?:write|draft|make|do|whip up|put together)(?: me)? (?:up )?"
                    r"(?:a |an |the )?(?:pitch|outreach(?: message| email)?|intro(?: message| email)?|cold (?:email|message))"
                    r" (?:for|to) |pitch )(?:the )?(.+?)(?: lead)?(?: please)?\??$")
_NOTE = re.compile(r"^(?:add (?:a )?)?note (?:for|on|to|about) (.+?)[:,\-–—] ?(.+)$|^(?:add a note to|note on) (.+?)[:,\-–—] ?(.+)$")
_SHOW = re.compile(r"^(?:who (?:do i|should i) (?:need to )?(?:follow up with|call back|chase)|"
                   r"who(?:'?s| is| has)? (?:replied|waiting)|(?:show|check|what(?:'?s| is) in) (?:my|the) "
                   rf"{_PIPE}|my {_PIPE}|who should i (?:call|chase|ring|text)|who (?:haven'?t|have i not) i? ?heard (?:back )?from"
                   r"|who(?:'?s| is) (?:ghosting|ignoring) me"
                   # build 315: "how many leads do I have", "list my leads", "what leads do I have", "any new leads"
                   r"|how many (?:open |new )?leads(?: do i have| have i got| are there)?(?: right now| now)?"
                   r"|(?:list|read)(?: me)? (?:my|the|all my) leads|what leads (?:do i have|have i got|are open)"
                   r"|(?:any|got any) new leads"
                   # build 365
                   r"|how(?:'?s| are| is) (?:my|the) leads(?: (?:doing|looking|going))?|(?:do i have |got )?any leads"
                   # build 395: "which leads are hot", "hot leads", "leads I haven't contacted", "who haven't I pitched"
                   r"|(?:which|what|any) leads (?:are|is) (?:hot|warm|interested|ready)|(?:my |any )?(?:hot|warm) leads"
                   r"|who(?:'?s| is) (?:hot|interested)"
                   r"|(?:the )?leads (?:i|we) (?:haven'?t|have not|never) (?:contacted|pitched|reached out to|called|emailed)(?: yet)?"
                   r"|who (?:haven'?t|have) (?:i|we) (?:not )?(?:contacted|pitched|reached out to)(?: yet)?"
                   r"|(?:uncontacted|unpitched|new) leads)(?: today| yet)?\??$")
_SPLIT = re.compile(r"\s+(?:[-–—]|because|since)\s+|[:;(]\s*|,\s+(?=(?:wants?|needs?|asked|asking|looking|"
                    r"interested|has|had|no|called|from|via|referred|said|met|saw|re|about)\b)")


def _clean(text: str) -> str:
    t = (text or "").strip().replace("’", "'")
    t = re.sub(r"^(?:hey |ok |okay )?bravo[,:]?\s*", "", t, flags=re.I)
    return re.sub(r"\s+", " ", t).rstrip(" .!)")


_STAGE = {"contacted": "contacted", "pitched": "contacted", "replied": "replied", "won": "won", "lost": "lost"}
_MOVE = [
    (re.compile(r"^mark (.+?) (?:as )?(contacted|pitched|replied|won|lost)$"), None),
    (re.compile(r"^(?:move|put|set|change|switch) (.+?) (?:to|as|in|into) (contacted|pitched|replied|won|lost)$"), None),
    (re.compile(r"^(.+?) (?:replied|got back to me|wrote back|called (?:me )?back|answered)$"), "replied"),
    (re.compile(r"^(.+?) (?:said no|passed|went with someone else|isn'?t interested|not interested)$"), "lost"),
    # build 366: interest = a reply worth chasing (never "won" — nothing's signed yet)
    (re.compile(r"^(.+?) (?:is|seems|sounds|was|sounded|looks) (?:really |very |pretty |super )?(?:interested|keen|into it)$"),
     "replied"),
    (re.compile(r"^(.+?) (?:wants to|would like to|is ready to) (?:talk|meet|chat|hear more)$"),
     "replied"),
    (re.compile(r"^(.+?) (?:liked|loved) (?:the |my |our )?(?:pitch|quote|idea|proposal|offer)$"), "replied"),
    (re.compile(r"^(?:i |we )?(?:won|landed|closed|got) (?:the )?(.+?)(?: job| deal| contract)$"), "won"),
    (re.compile(r"^(?:i |we )(?:won|landed|closed) (.+)$"), "won"),
    (re.compile(r"^(?:won|landed) (?:the )?(.+?)(?: job| deal| contract)?$"), "won"),  # build 336: an existing lead only
    (re.compile(r"^(?:i |we )lost (.+)$"), "lost"),
    (re.compile(r"^(.+?) (?:said yes|signed|hired us|hired me|accepted|booked us|booked me|is a go|is a yes)$"), "won"),
    (re.compile(r"^(.+?) (?:is a no|backed out|cancell?ed|ghosted (?:me|us))$"), "lost"),
    # build 318: "texted Garcia" / "called Garcia" without "I" — only moves a lead that exists, so it's safe
    (re.compile(r"^(?:i |we )?(?:just |already )?(?:called|texted|phoned|rang|dmed|dm'?d|left a message for|"
                r"left a voicemail for|left a vm for) (.+?)(?: today| yesterday| this morning| earlier| back)?$"), "contacted"),
    (re.compile(r"^(?:i |we )?(?:just )?(?:heard back from|got a reply from|got a call back from|got a text back from) "
                r"(.+?)(?: today| yesterday| this morning| earlier)?$"), "replied"),
    (re.compile(r"^(.+?) (?:wants|asked for|is asking for|needs|requested) (?:a |an |the )?(?:quote|estimate|bid|price|"
                r"proposal|site visit|walkthrough)$"), "replied"),
    # "met with Johnson today", "talked to Johnson" — a real conversation: noted on the lead (build 264)
    (re.compile(r"^(?:i |we )?(?:just )?(?:met with|met up with|talked to|talked with|spoke to|spoke with|visited|"
                r"went to see|stopped by|had a meeting with|had a call with) (.+?)"
                r"(?: today| yesterday| this morning| this afternoon| earlier| tonight)?$"), "met"),
    (re.compile(r"^(?:i |we )?(?:pitched|contacted|emailed|messaged|reached out to) (.+)$"), "contacted"),
    # sending a price is pitching it: "sent the quote to Bob", "emailed Bob the estimate"
    (re.compile(r"^(?:i |we )?(?:sent|emailed|texted|gave|mailed|dropped off) (?:the |a |my |our )?"
                r"(?:quote|estimate|bid|proposal|price|pricing) (?:to|for) (.+)$"), "contacted"),
    (re.compile(r"^(?:i |we )?(?:sent|emailed|texted|gave) (.+?) (?:the |a |my |our )?"
                r"(?:quote|estimate|bid|proposal|price|pricing)$"), "contacted"),
    (re.compile(r"^(.+?) signed (?:the |our |my )?(?:contract|deal|paperwork|estimate|quote|proposal)$"), "won"),
    (re.compile(r"^lost (?:the )?(.+?)(?: job| deal| contract| bid)?$"), "lost"),
    # build 264: more everyday ways to say won / lost
    (re.compile(r"^(.+?) (?:accepted|approved|okayed|ok'?d|took|agreed to|went for) (?:the |our |my )?"
                r"(?:quote|estimate|bid|proposal|price|offer|number)$"), "won"),
    (re.compile(r"^(.+?) (?:wants to|is ready to|decided to) (?:go ahead|move forward|do it|start|book)$"), "won"),
    (re.compile(r"^(.+?) gave (?:us|me) the (?:job|go-?ahead|green light|contract)$"), "won"),
    (re.compile(r"^(.+?) (?:turned (?:us|me) down|declined(?: the (?:quote|estimate|bid|proposal))?|"
                r"is not interested|said no thanks|(?:went|is going) with (?:another|a different|some other|a cheaper) "
                r"(?:contractor|company|guy|crew|outfit|bid)|(?:found|hired|picked) someone else)$"), "lost"),
    # "I closed the deal with Ace Plumbing", "we signed the contract with Bob", "landed the job for Ace"
    (re.compile(r"^(?:i |we |just )?(?:closed|signed|sealed|won|landed|got|booked) (?:the |a )?"
                r"(?:deal|contract|job|work|sale) (?:with|for|from) (.+)$"), "won"),
    (re.compile(r"^(?:i |we )?lost (?:the )?(?:deal|contract|job|bid) (?:with|for|to|from) (.+)$"), "lost"),
    # build 419: "lost Ace Plumbing to a cheaper guy"; "Ace Plumbing called" / "Ace texted me" — they reached out
    (re.compile(r"^(?:i |we )?lost (?:the )?(.+?) (?:to (?:a |an |another |some |the )?(?:cheaper |lower |other |different )?"
                r"(?:guy|bid|contractor|company|crew|outfit|competitor|quote|price|someone|somebody|one)(?: else)?"
                r"|on price)$"), "lost"),
    (re.compile(r"^(.+?) (?:called|texted|emailed|messaged|rang|phoned)(?: me| us)?"
                r"(?: today| yesterday| this morning| earlier| just now)?$"), "replied"),
]


_VALUE_TAIL = re.compile(r"\s+(?:for|at|worth)\s+\$\s?([\d,]+(?:\.\d{1,2})?)\s?(k|thousand)?$")
_VALUE_SET = re.compile(r"^(?:the )?(.+?)(?: job| quote| deal)? (?:is worth|was worth|is quoted at|quote is|is) "
                        r"\$\s?([\d,]+(?:\.\d{1,2})?)\s?(k|thousand)?$"
                        # "is worth 4500" (no $) — only after a money verb, never a bare "is 4500"
                        r"|^(?:the )?(.+?)(?: job| quote| deal)? (?:is worth|was worth|is quoted at|quote is) "
                        r"([\d,]+(?:\.\d{1,2})?)\s?(k|thousand|dollars|bucks)?$")


def _dollars(num: str, scale: str | None) -> float | None:
    try:
        v = float(num.replace(",", "")) * (1000 if scale else 1)
    except ValueError:
        return None
    return v if 0 < v < 1e9 else None


def match_lead(leads: list[dict], name: str) -> list[dict]:
    """Open-or-closed leads whose name is (or contains) what was typed — exact first."""
    q = " ".join(name.lower().split()).strip(" '\"")
    if len(q) < 2:
        return []
    def norm(d: dict) -> str:
        return " ".join(str(d["name"]).lower().split())
    exact = [d for d in leads if norm(d) == q]
    if exact:
        return exact
    # a SHORT form only counts when it's most of the name and starts it on a word boundary:
    # "ace plumbing" → "Ace Plumbing Co" yes; "mom" → "Mom's Bakery" / "home" → "Home Depot" NO
    hits = [d for d in leads if re.match(rf"{re.escape(q)}\b", norm(d)) and len(q) >= 0.6 * len(norm(d))]
    if len(q.split()) >= 2:
        # build 313: two or more WHOLE words from the start — "sun valley" → "Sun Valley Roofing" (and if there's
        # also "Sun Valley Pools", both — so chat asks which instead of picking one)
        hits += [d for d in leads if norm(d).startswith(q + " ") and d not in hits]
    return hits


_EARN = re.compile(r"^(?:so )?(?:how much (?:money )?(?:did i|have i|i've|i have|i) (?:make|made|earn|earned|win|won|"
                   r"bring in|brought in|close|closed|book|booked)|what (?:did i|have i) (?:win|won|close|closed|book|"
                   r"booked|make|made)|how much (?:work )?(?:did i|have i) (?:sell|sold)|what(?:'?s| is| are) my "
                   r"(?:sales|earnings|wins))(?: so far)?(?: in)?(?: (this|last|the past|all) "
                   r"(year|month|week|time))?(?: so far)?\??$")


def _period(which: str | None, unit: str | None, now: float) -> tuple[float, float, str]:
    """(start, end, 'this month') for the earnings question; default: this year."""
    lt = time.localtime(now)
    which, unit = which or "this", unit or "year"
    if which == "all" or unit == "time":
        return 0.0, now + 1, "all-time"
    if unit == "week":
        start = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday - lt.tm_wday, 0, 0, 0, 0, 0, -1))
        if which == "this":
            return start, now + 1, "this week (since Monday)"
        if which == "last":
            return start - 7 * 86400, start, "last week"
        return now - 7 * 86400, now + 1, "the past 7 days"
    if unit == "month":
        start = time.mktime((lt.tm_year, lt.tm_mon, 1, 0, 0, 0, 0, 0, -1))
        if which == "last":
            prev = time.mktime((lt.tm_year, lt.tm_mon - 1, 1, 0, 0, 0, 0, 0, -1))
            return prev, start, time.strftime("in %B", time.localtime(prev))
        if which == "the past":
            return now - 30 * 86400, now + 1, "the past 30 days"
        return start, now + 1, time.strftime("in %B so far", lt)
    start = time.mktime((lt.tm_year, 1, 1, 0, 0, 0, 0, 0, -1))
    if which == "last":
        prev = time.mktime((lt.tm_year - 1, 1, 1, 0, 0, 0, 0, 0, -1))
        return prev, start, f"in {lt.tm_year - 1}"
    if which == "the past":
        return now - 365 * 86400, now + 1, "the past 12 months"
    return start, now + 1, f"in {lt.tm_year} so far"


def earnings(store: Any, which: str | None, unit: str | None, now: float | None = None) -> str:
    """Money in (and, since build 332, money out) for a period."""
    now = now or time.time()
    out = _earnings(store, which, unit, now)
    start, end, label = _period(which, unit, now)
    try:
        spent = sum(e["amount"] for e in store.expenses(start, end))
    except Exception:  # noqa: BLE001
        spent = 0.0
    if not spent:
        return out
    from . import recap
    got = recap.collected(store, start, end)
    kept = got - spent
    if not got:  # build 424: no payments logged — just what went out, not "-$900 kept"
        return out + f"\n🛒 {recap._cash(spent)} spent."
    return out + (f"\n🛒 {recap._cash(spent)} spent, so {'-' if kept < 0 else ''}{recap._cash(abs(kept))} kept "
                  f"(money in minus what you told me you spent).")


def _earnings(store: Any, which: str | None, unit: str | None, now: float) -> str:
    start, end, label = _period(which, unit, now)
    won = [d for d in store.leads() if d["status"] == "won" and start <= (d["updated"] or 0) < end]
    from . import recap
    try:
        got = recap.collected(store, start, end)
    except Exception:  # noqa: BLE001
        got = 0.0
    # build 316: "how much did I make this week" said "No jobs marked won" when $1,000 had come in — money
    # collected is what "make" means first; jobs won (from Leads) follow
    when_ = label[3:] if label.startswith("in ") else ("in total" if label == "all-time" else label)
    cash = f"💵 {recap._cash(got)} came in {when_}." if got else ""
    if not won:
        if cash:
            return cash + " No jobs marked won in Leads in that time."
        return (f"💵 Nothing marked paid and no jobs marked won {label}. (Say “Ace Plumbing paid 4500” when money "
                "comes in, or “Ace Plumbing signed the contract” when you win a job.)")
    priced = [d for d in won if (d.get("value") or 0) > 0]
    total = sum(d["value"] for d in priced)
    biggest = max(priced, key=lambda d: d["value"]) if priced else None
    n = len(won)
    out = (cash + " " if cash else "") + f"{'🏆' if cash else '💵'} {n} job{'s' * (n > 1)} won {label}"
    out += f" — ${total:,.0f}." if total else "."
    if biggest and n > 1:
        out += f" Biggest: {biggest['name']} (${biggest['value']:,.0f})."
    unpriced = n - len(priced)
    if unpriced:
        out += (f" {unpriced} {'has' if unpriced == 1 else 'have'} no price yet — say “<name> is worth $…” "
                "so the total is right.")
    return out + " (From your Leads list — not your bank account.)"


_N = r"\$?\s?((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)\s?(k|thousand)?"
_QUOTED = [  # "I quoted Bob Smith 6500", "gave Ace a quote of $12k" → pitched, with the job's value (build 214)
    re.compile(r"^(?:i |we )?(?:just )?(?:quoted|bid|priced|estimated) (.+?)(?: at| for)? " + _N + r"$"),
    re.compile(r"^(?:i |we )?(?:just )?(?:sent|gave|emailed|texted) (.+?) (?:a |an |the |my |our )?"
               r"(?:quote|estimate|bid|price|proposal) (?:of|for|at) " + _N + r"$"),
]
_PIPELINE = re.compile(r"^(?:so )?(?:what(?:'?s| is) (?:my |the )?(?:pipeline|open leads?) worth|"
                       r"how much (?:is|money is|'?s) (?:in )?(?:my |the )?pipeline(?: worth)?|"
                       r"(?:my |total )?pipeline (?:value|total|worth)|"
                       r"(?:what|how much) are my (?:open )?leads worth|how big is my pipeline|"
                       # build 420: "how much work do I have lined up", "what are my open quotes", "total value of my leads"
                       r"how much (?:work|money) (?:do i have|have i got|is) (?:lined up|coming|in the works|on the table)|"
                       r"(?:what|show me|list) (?:are )?(?:my |the )?(?:open|outstanding|pending) (?:quotes|bids|estimates)|"
                       r"(?:the )?total (?:value|worth) of (?:my |the |all )?(?:open )?leads|"
                       # build 276: everyday ways to ask
                       r"(?:what(?:'?s| is)|show(?: me)?|how(?:'?s| is)|check) (?:my |the )?pipeline(?: look(?:ing)?(?: like)?)?|"
                       r"(?:my |the )?pipeline|how much (?:money |work )?is (?:out there|pending|out)(?: in (?:quotes|bids))?|"
                       r"what (?:quotes|bids|estimates) (?:are|do i have|have i got) (?:out|open|pending)(?: right now)?|"
                       r"(?:my |any )?(?:open|pending|outstanding) (?:quotes|bids|estimates)|"
                       r"what jobs am i waiting (?:on|to hear (?:back )?(?:on|about))|who am i waiting (?:on|to hear back from))\??$")


# "Ace Plumbing is ghosting me", "haven't heard from Bob Smith", "Bob Smith never got back to me" (build 232)
_GHOST = [re.compile(r"^(.+?) (?:is|has been|keeps|'s) (?:ghosting|ignoring|dodging|avoiding) (?:me|us)$"),
          re.compile(r"^(.+?) (?:went|has gone|'s gone|is gone|has been|is) (?:quiet|silent|dark|mia|awol)$"),
          re.compile(r"^(?:i )?(?:still )?(?:haven'?t|have not|never) heard (?:back )?from (.+?)(?: yet| in a while| for a while)?$"),
          re.compile(r"^(.+?) (?:never|hasn'?t|has not|didn'?t|did not) (?:got|get|gotten|written|called|texted|emailed) back"
                     r"(?: to (?:me|us))?(?: yet)?$"),
          re.compile(r"^(.+?) (?:isn'?t|is not|won'?t|will not) (?:answering|responding|replying|calling back|picking up)"
                     r"(?: (?:me|my calls|my texts|my emails))?$")]
GHOST_NUDGE_DAYS = 3
# "Bob Smith wants the deck done by Friday" → dated note on the lead (+ a to-do when it names a day) (build 233)
_WANTS = re.compile(r"^(.+?) (wants|needs|asked for|is asking for|asked me (?:for|to)|wants me to|would like|"
                    r"said (?:they|he|she) (?:want|need)s?) (.{3,200})$")


_BUSINESS = re.compile(r"\b(?:plumbing|roofing|depot|bakery|llc|inc|co|corp|company|construction|contracting|"
                       r"contractors?|kitchens?|bath|builders?|homes?|services?|electric(?:al)?|hvac|landscaping|"
                       r"painting|group|supply|supplies|properties|realty|store|shop|cafe|restaurant|church|school|"
                       r"studio|auto|motors|garage|cleaning|solutions|enterprises|holdings|partners|design|remodel\w*|"
                       r"lumber|hardware|market|deli|salon|dental|clinic|hotel|bar|grill|pizza|farm|ranch)\b", re.I)


def _looks_like_a_person(name: str) -> bool:
    """"Bob Smith" yes; "Home Depot", "Ace Plumbing", "Mom's Bakery" no — a first word of a business is too often
    an ordinary word ("I emailed home")."""
    return not _BUSINESS.search(name) and "'" not in name and not re.search(r"\d", name)


def _first_name_ask(t: str, m: re.Match, g: int, leads: list[dict]) -> dict | None:
    """"Bob replied" with leads "Bob Smith" (and "Bob Jones"): the short form isn't enough to change a lead, so ask —
    with the exact words to say. Only a whole first word of a 2+-word lead counts; nothing is changed (build 298)."""
    q = " ".join(m.group(g).lower().split())
    if not re.fullmatch(r"[a-z][a-z'.-]{1,20}", q) or q in ("i", "we", "they", "he", "she", "it", "that", "this", "the"):
        return None
    # build 436: a person's LAST name counts too ("Garcia called" → "Did you mean Maria Garcia?")
    hits = [d for d in leads if 2 <= len(str(d["name"]).split()) <= 3
            and (str(d["name"]).split()[0].lower() == q
                 or (str(d["name"]).split()[-1].lower() == q and _looks_like_a_person(str(d["name"]))))
            and d.get("status") not in ("lost",)
            # a business ("Rivera Kitchens") only when typed with a capital, like a name: "Rivera signed" asks,
            # "I emailed home" (Home Depot) doesn't (build 300)
            and (_looks_like_a_person(str(d["name"])) or t[m.start(g):m.start(g) + 1].isupper())][:4]
    if not hits:
        return None
    say = lambda d: t[:m.start(g)] + d["name"] + t[m.end(g):]  # noqa: E731
    if len(hits) == 1:
        return {"ask": f"📇 Did you mean {hits[0]['name']}? Say “{say(hits[0])}” and I'll update it."}
    names = ", ".join(d["name"] for d in hits[:-1]) + " or " + hits[-1]["name"]
    return {"ask": f"📇 Which lead — {names}? Say “{say(hits[0])}” (or the other name)."}


def parse(text: str, leads: list[dict] | None = None) -> dict | None:
    t = _clean(text)
    low = t.lower()
    if not t or len(t.split()) > 40:
        return None
    dm = re.match(r"^(?:please )?(?:delete|remove|drop|get rid of|take off|scratch|forget(?: about)?) "
                  r"(?:the )?(?:lead (?:for )?)?(.+?)(?:'s)?(?: lead)?(?: (?:from|off) (?:my |the )?leads(?: list)?)?$",
                  low.rstrip(".!"))
    if dm and leads is not None and re.search(r"\blead\b|\bleads\b", low):  # build 365: remove a lead by chat
        hits = match_lead(leads, dm.group(1))
        if len(hits) == 1:
            return {"drop": hits[0]["id"]}
        if not hits:  # build 436: "delete the ace lead" — a whole word of one lead's name: ask, never guess-delete
            q = " ".join(dm.group(1).split())
            near = [d for d in leads if re.fullmatch(r"[a-z][a-z'.-]{1,20}", q)
                    and q in str(d["name"]).lower().split()][:4]
            if near:
                return {"drop_ask": (f"Did you mean “{near[0]['name']}”? Say “delete the {near[0]['name']} lead”." if len(near) == 1
                                     else "Which one — " + " or ".join(f"“{h['name']}”" for h in near) + "? Say its full name.")}
        names = " or ".join(f"“{h['name']}”" for h in hits[:4])
        return {"drop_ask": (f"Which one — {names}? Say its full name." if hits else
                             f"I don't see a lead called “{dm.group(1)}” — nothing removed. Say “show my leads” to see them.")}
    if _SHOW.match(low):
        return {"show": True, "count": True} if re.match(r"^how many|^what leads|^(?:list|read)", low) else {"show": True}
    if _PIPELINE.match(low.replace("’", "'")):
        return {"pipeline": True}
    m = _WANTS.match(low.replace("’", "'").rstrip(".!"))
    if m and leads:
        hits = match_lead(leads, m.group(1))
        from . import when as _when
        # only when it names a day: "Ace Plumbing wants a quote for gutters" may be asking the AI to write it
        if len(hits) == 1 and len(m.group(1).split()) <= 5 and _when.due_from(m.group(3)):
            return {"wants": hits[0]["id"], "what": t[m.start(2):].rstrip(".!")}
    # build 438: "Garcia is thinking about it", "Ace wants to wait", "Bob is getting other quotes" → a dated note on the
    # lead (the stage stays — they haven't said no)
    um = re.match(r"^(.+?) (?:is|'s|are) (?:still )?(?:thinking (?:about it|it over)|on the fence|undecided|mulling it over|"
                  r"getting (?:other|more) (?:quotes|bids|prices)|shopping (?:it )?around|talking (?:it over )?(?:to|with) "
                  r"(?:his|her|their) (?:wife|husband|partner|family|bank)|waiting on (?:the |their |his |her )?(?:bank|loan|financing|insurance))$|"
                  r"^(.+?) (?:wants|needs) to (?:wait|hold off|think (?:about it|it over)|sleep on it|talk to (?:his|her|their) "
                  r"(?:wife|husband|partner|family))(?: (?:a (?:bit|while|few (?:days|weeks))|until (?:next )?\w+|till (?:next )?\w+))?$",
                  low.replace("’", "'").rstrip(".!"))
    if um and leads:
        g = 1 if um.group(1) else 2
        hits = match_lead(leads, um.group(g))
        if len(hits) == 1:
            return {"note_for": hits[0]["id"], "note": t[um.end(g):].strip(" .!").removeprefix("'s ").strip()}
        if not hits:
            ask = _first_name_ask(t, um, g, leads)
            if ask:
                return ask
    for rx in _GHOST:
        m = rx.match(low.replace("’", "'").rstrip(".!"))
        if m and leads:
            hits = match_lead(leads, m.group(1))
            if len(hits) == 1:
                return {"ghost": hits[0]["id"]}
            if not hits:  # build 437: "Garcia is ghosting me"
                ask = _first_name_ask(t, m, 1, leads)
                if ask:
                    return ask
    for rx in _QUOTED:
        m = rx.match(low)
        if m and leads:
            hits = match_lead(leads, m.group(1))
            v = _dollars(m.group(2), m.group(3))
            if not hits and v:
                ask = _first_name_ask(t, m, 1, leads)
                if ask:
                    return ask
            if hits and v:
                return {"move": [h["id"] for h in hits], "status": "contacted", "value": v}
    wk = re.fullmatch(r"(?:what(?:'?s| is| was) |show(?: me)? )?(?:my |the |total )*(?:income|revenue|sales|earnings|gross|"
                      r"takings|money in|profits?|net income|net|take-?home) (?:for )?(this|last) week\??|"
                      r"(?:what|how much)(?: money)? (?:did|have) (?:i|we) (?:clear|cleared|keep|kept|net|netted|profit|earn|"
                      r"bring in|gross)(?: money)? (this|last) week\??", low)
    if wk:  # build 431: "sales this week", "net last week" — the 429/430 words, for a week (this parser owns weeks)
        return {"earnings": True, "which": wk.group(1) or wk.group(2), "unit": "week"}
    em = _EARN.match(low.replace("’", "'"))
    if em:
        return {"earnings": True, "which": em.group(1), "unit": em.group(2)}
    vs = _VALUE_SET.match(low)     # "Ace Plumbing is worth $4,500" / "the Ace Plumbing job is $4.5k"
    if vs and leads:
        who, num, scale = (vs.group(1), vs.group(2), vs.group(3)) if vs.group(1) else \
            (vs.group(4), vs.group(5), vs.group(6) if vs.group(6) in ("k", "thousand") else None)
        hits = match_lead(leads, who)
        v = _dollars(num, scale)
        if hits and v is not None:
            return {"value": v, "for": [h["id"] for h in hits]}
    value = None
    vt = _VALUE_TAIL.search(low)  # "we won Ace Plumbing for $4,500"
    if vt and leads:
        value = _dollars(vt.group(1), vt.group(2))
        if value is not None:
            low = low[:vt.start()]
    for rx, stage in _MOVE:  # only for a lead the owner already has — else it's just a sentence
        m = rx.match(low)
        if m and leads:
            hits = match_lead(leads, m.group(1))
            if not hits and value is None:
                ask = _first_name_ask(t, m, 1, leads)
                if ask:
                    return ask
            if hits:
                st = stage or _STAGE[m.group(2)]
                met = st == "met"
                cmd = {"move": [h["id"] for h in hits], "status": "contacted" if met else st}
                if met:
                    cmd["met"] = True
                if stage is None:
                    cmd["explicit"] = True  # "mark X won" — the owner chose the stage on purpose
                if value is not None:
                    cmd["value"] = value
                return cmd
    if value is not None:
        return None  # "$" tail on something that isn't a lead move → the AI
    pm = _PITCH.match(low)
    if pm and leads:  # build 337: only for a lead you have — else it's a request for the AI ("pitch me an idea")
        hits = match_lead(leads, pm.group(1))
        if len(hits) == 1:
            return {"pitch": hits[0]["id"]}
    nm = _NOTE.match(low)
    if nm and leads:
        who = nm.group(1) or nm.group(3)
        hits = match_lead(leads, who)
        if len(hits) == 1:
            g = 2 if nm.group(1) else 4
            return {"note_for": hits[0]["id"], "note": t[nm.start(g):].strip(" .")}
    fm = re.match(r"^(?:i (?:need|have|gotta|got|want) to |i should |i'?ll |need to |gotta |have to )?(?:follow up|check in|circle back)"
                  r" (?:with|on) (?:the )?(.+?)(?: lead)?$", low.rstrip(".!"))
    if fm and leads:  # build 368: "follow up with Ace Plumbing" went to the AI — a to-do for that lead
        hits = match_lead(leads, fm.group(1))
        if len(hits) == 1:
            return {"follow": hits[0]["id"]}
        if not hits:  # build 437: "follow up with Garcia" → "Did you mean Maria Garcia?"
            ask = _first_name_ask(t, fm, 1, leads)
            if ask:
                return ask
    cm = re.match(r"^(?:the )?(.+?)(?:'s|’s| lead's) (phone(?: number)?|cell(?: number)?|number|email(?: address)?|"
                  r"address|website|site|contact) is (.+)$", low)
    if cm and leads:  # build 367: "Ace Plumbing's number is 555-1234" → saved on the lead (it went to the AI)
        hits = match_lead(leads, cm.group(1))
        if len(hits) == 1:
            kind = {"phone": "phone", "phone number": "phone", "cell": "cell", "cell number": "cell", "number": "phone",
                    "email address": "email", "site": "website"}.get(cm.group(2), cm.group(2))
            return {"note_for": hits[0]["id"], "note": f"{kind}: {t[cm.start(3):].strip(' .')}"}
    if cm and leads and not match_lead(leads, cm.group(1)):  # build 439: "Garcia's number is …" → did you mean
        ask = _first_name_ask(t, cm, 1, leads)
        if ask:
            return ask
    # build 439: "Maria Garcia lives at 12 Main St", "the Garcia job is at 40 Oak Ave" — only a street address
    # (starts with a house number), so "Bob is at lunch" / "Ace is at the job" never match
    am = re.match(r"^(?:the )?(.+?)(?: job| house| place| project|'s (?:house|place|job|project))? (?:lives|is|are|'s) "
                  r"(?:at|on) (\d{1,6}[a-z]? [a-z0-9 .,'#-]{3,80})$", low.replace("’", "'").rstrip(".!"))
    if am and leads:
        hits = match_lead(leads, am.group(1))
        if len(hits) == 1:
            return {"note_for": hits[0]["id"], "note": f"address: {t[am.start(2):].strip(' .!')}"}
        if not hits:
            ask = _first_name_ask(t, am, 1, leads)
            if ask:
                return ask
    im = _INFO.match(low.replace("’", "'"))
    if im and leads:
        who = next(g for g in im.groups() if g)
        hits = match_lead(leads, re.sub(r"(?:'s?)$", "", who.strip()))
        if not hits:  # build 440: "what's Garcia's number?" → did you mean
            g = next(i for i in range(1, (im.lastindex or 0) + 1) if im.group(i))
            ask = _first_name_ask(t, im, g, leads)
            if ask:
                return {"ask": ask["ask"].replace("and I'll update it.", "and I'll look it up.")}
        if len(hits) == 1:
            return {"info": hits[0]["id"], **({"worth": True} if im.lastindex == _INFO.groups or re.search(r"\bworth\b|quoted at", low) else {})}
    for rx in _ADD:
        m = rx.match(low)
        if m:
            raw = t[m.start(1):m.start(1) + len(m.group(1))].strip(" :,-\"'")
            parts = _SPLIT.split(raw, maxsplit=1)
            name = parts[0].strip(" ,-\"'")
            note = parts[1].strip(" ,-\"'") if len(parts) > 1 else ""
            if (2 <= len(name) <= 120 and len(name.split()) <= 8
                    and not re.match(r"(?:to|for|from|in|on|my) ", name.lower() + " ")
                    and not re.match(r"(?:ideas?|tips?|generation|sources?|strateg\w*|lists?|ways?|help)\b",
                                     name.lower())
                    and not re.fullmatch(r"(?:this|that|it|he|she|they|this one|that one|who|which|what|there|here|"
                                         r"this guy|that guy|this place|that place|everyone|everybody|anyone)", name.lower())
                    and name.lower() not in ("a lead", "lead", "leads", "a new lead", "someone",
                                             "a client", "a customer", "a business")):
                return {"add": name, "note": note}
    return None


_SAY = {"contacted": "contacted (waiting on them)", "replied": "replied 🔥 — follow up now",
        "won": "WON 🏆", "lost": "lost — on to the next"}


def _same_name_pick(ids: list, store: Any) -> list:
    """Two leads with exactly the same name — a repeat customer: last year's job (won) and this one (new).
    Updates go to the open one instead of asking "Which lead? “Ace Plumbing”; “Ace Plumbing”" (build 250)."""
    if len(ids) < 2:
        return ids
    rows = [store.lead(i) for i in ids]
    if any(r is None for r in rows) or len({" ".join(str(r["name"]).split()).lower() for r in rows}) != 1:
        return ids
    open_ = [r["id"] for r in rows if r["status"] not in ("won", "lost")]
    if len(open_) == 1:
        return open_
    return [max(rows, key=lambda r: (r.get("updated") or 0, r["id"]))["id"]] if not open_ else ids


def run(cmd: dict, store: Any, now: float | None = None) -> str:
    if cmd.get("ask"):
        return cmd["ask"]
    for k in ("for", "move"):
        if isinstance(cmd.get(k), list):
            cmd = dict(cmd, **{k: _same_name_pick(cmd[k], store)})
    if cmd.get("pitch"):  # normally the web turns this into the pitch job; without it, say how
        d = store.lead(cmd["pitch"])
        return f"✍️ Tap ✍️ Write pitch on {d['name'] if d else 'it'} in 💰 Money → Leads."
    if cmd.get("follow"):
        ld = store.lead(int(cmd["follow"]))
        if not ld:
            return ""
        from . import todochat
        said = todochat.run({"add": f"Follow up with {ld['name']}"}, store)
        stage = {"new": "not contacted yet", "contacted": "contacted — waiting on them", "replied": "replied 🔥",
                 "won": "won 🏆", "lost": "lost"}.get(ld["status"], ld["status"])
        return said + f"\n📇 {ld['name']} is {stage}. To have me draft the message, say “pitch {ld['name']}”."
    if cmd.get("drop_ask"):
        return "📇 " + cmd["drop_ask"]
    if cmd.get("drop"):
        ld = store.lead(int(cmd["drop"]))
        if not ld:
            return "📇 That lead is already gone."
        store.delete_lead(ld["id"])
        from .todochat import remember_undo
        remember_undo(lead_row=dict(ld))
        return f"📇 Removed “{ld['name']}” from your leads. (Wrong? Say “undo”.)"
    if cmd.get("info"):
        return lead_info(store, cmd["info"], now or time.time(), worth=bool(cmd.get("worth")))
    if cmd.get("note_for"):
        d = store.lead(cmd["note_for"])
        if not d:
            return "📇 I couldn't find that lead any more."
        store.add_lead_note(d["id"], cmd["note"])
        from .todochat import remember_undo
        remember_undo(lead_note=d["id"], old_note=d.get("note") or "", label=d["name"])  # build 441: "undo"
        return f"📝 Noted on {d['name']}: “{cmd['note']}”. (Wrong? Say “undo”.)"
    if cmd.get("wants"):
        return _wants(cmd["wants"], cmd["what"], store, now or time.time())
    if cmd.get("ghost"):
        return _ghost(cmd["ghost"], store, now or time.time())
    if cmd.get("pipeline"):
        open_ = [d for d in store.leads() if d["status"] in ("new", "contacted", "replied")]
        if not open_:
            return "📇 No open leads right now. Add one: “new lead: Ace Plumbing — wants a deck”."
        priced = [d for d in open_ if d.get("value")]
        total = sum(float(d["value"]) for d in priced)
        hot = sum(float(d["value"]) for d in priced if d["status"] == "replied")
        out = f"📇 {len(open_)} open lead{'s' * (len(open_) != 1)}"
        out += f" worth ${total:,.0f}" if priced else ""
        if hot:
            out += f" — ${hot:,.0f} of it has replied 🔥, follow up there first"
        out += "."
        stage = {"new": "not contacted yet", "contacted": "waiting on them", "replied": "replied 🔥"}
        order = sorted(open_, key=lambda d: (d["status"] != "replied", -(d.get("value") or 0)))
        out += "\n" + "\n".join(f"• {d['name']}" + (f" ${float(d['value']):,.0f}" if d.get("value") else "")
                                 + f" — {stage.get(d['status'], d['status'])}" for d in order[:8])
        if len(order) > 8:
            out += f"\n…and {len(order) - 8} more in 💰 Money → Leads."
        if len(priced) < len(open_):
            n = len(open_) - len(priced)
            out += (f"\n{n} {'have' if n != 1 else 'has'} no price yet — say “I quoted "
                    f"{next(d['name'] for d in open_ if not d.get('value'))} 4500” to add one.")
        return out
    if cmd.get("earnings"):
        return earnings(store, cmd.get("which"), cmd.get("unit"), now)
    if cmd.get("for"):  # set what a job is worth
        ids = cmd["for"]
        if len(ids) > 1:
            names = "; ".join(f"“{store.lead(i)['name']}”" for i in ids[:4] if store.lead(i))
            return f"📇 Which lead? {names}. Say the full name."
        ld = store.lead(ids[0])
        if not ld:
            return "📇 That lead is gone."
        store.set_lead_value(ids[0], cmd["value"])
        from .todochat import remember_undo
        remember_undo(lead_change=ld["id"], was_value=ld.get("value") or 0, label=ld["name"])  # build 442
        return f"📇 “{ld['name']}” is worth ${cmd['value']:,.0f}. (It counts in your weekly recap. Wrong? Say “undo”.)"
    if cmd.get("move") and cmd.get("value") is not None and len(cmd["move"]) == 1 and store.lead(cmd["move"][0]):
        was = store.lead(cmd["move"][0]).get("value") or 0
        store.set_lead_value(cmd["move"][0], cmd["value"])
        out = run({k: v for k, v in cmd.items() if k != "value"}, store, now)
        from .todochat import _LAST_REMOVED
        if _LAST_REMOVED.get("lead_change") == cmd["move"][0]:
            _LAST_REMOVED["was_value"] = was  # build 442: "undo" puts the old price back too
        return out + f" Job value: ${cmd['value']:,.0f}."
    if cmd.get("move"):
        ids = cmd["move"]
        if len(ids) > 1:
            names = "; ".join(f"“{store.lead(i)['name']}”" for i in ids[:4] if store.lead(i))
            return f"📇 Which lead? {names}. Say the full name."
        ld = store.lead(ids[0])
        if not ld:
            return "📇 That lead is gone."
        if cmd.get("met"):  # a conversation happened: note it, and only move a lead that was still "new"
            store.add_lead_note(ids[0], "Talked with them")
            if ld["status"] != "new":
                return (f"📇 Noted on “{ld['name']}”: talked with them today. It stays at {ld['status']}"
                        + (" 🔥" if ld["status"] == "replied" else "") + "."
                        + ("" if ld["status"] in ("won", "lost") else
                           f" Next step — send a quote? Say “I quoted {ld['name']} 4500”."))
        if ld["status"] == cmd["status"]:
            return f"📇 “{ld['name']}” is already marked {cmd['status']}."
        if ld["status"] in ("won", "lost") and not cmd.get("explicit"):
            # "emailed Ace Plumbing" after you WON them is a follow-up, not a reason to reopen the deal
            return (f"📇 “{ld['name']}” is marked {ld['status']}, so I left it alone. "
                    f"To reopen it, say “mark {ld['name']} {cmd['status']}”.")
        if ld["status"] == "replied" and cmd["status"] == "contacted" and not cmd.get("explicit"):
            # "emailed Bob" after Bob REPLIED is you answering them — don't lose that they're hot
            return (f"📇 “{ld['name']}” already replied, so it stays at replied 🔥 — the ball's in your court. "
                    f"(To change it, say “mark {ld['name']} contacted”.)")
        store.set_lead_status(ids[0], cmd["status"])
        from .todochat import remember_undo
        remember_undo(lead_change=ld["id"], was_status=ld["status"], label=ld["name"])  # build 442
        return (f"📇 “{ld['name']}” → {_SAY[cmd['status']]}. "
                f"(Wrong? Say “undo”.)")
    if cmd.get("show"):
        now = now or time.time()
        leads = store.leads()
        replied = [d["name"] for d in leads if d["status"] == "replied"]
        waiting = [d["name"] for d in leads if d["status"] == "contacted"
                   and (d.get("updated") or 0) <= now - FOLLOW_UP_DAYS * 86400]
        new = [d["name"] for d in leads if d["status"] == "new"]
        head = ""
        if cmd.get("count"):  # build 315: "how many leads do I have" — say the number first
            if not leads:
                return "📇 No leads yet. Add one: “new lead: Ace Plumbing — no website”."
            open_ = [d for d in leads if d["status"] not in ("won", "lost")]
            won = sum(d["status"] == "won" for d in leads)
            head = (f"📇 {len(open_)} open lead{'s' if len(open_) != 1 else ''}"
                    + (f" (plus {won} won)" if won else "") + ".\n")
            if open_ and not (replied or waiting or new):
                return head + "All pitched and waiting to hear back — nobody to chase yet. (Details in 💰 Money → Leads.)"
        if not (replied or waiting or new):
            return (head + "Nobody to chase right now.") if head else \
                "📇 Nobody to chase right now." + ("" if leads else " Add a lead: “new lead: Ace Plumbing — no website”.")
        out = []
        if replied:
            out.append("🔥 Replied — follow up now: " + ", ".join(replied[:5]))
        if waiting:
            out.append(f"⏰ No reply after {FOLLOW_UP_DAYS}+ days — nudge: " + ", ".join(waiting[:5]))
        if new:
            out.append("✍️ Not pitched yet: " + ", ".join(new[:5]))
        return head + "\n".join(out) + "\n(Details in 💰 Money → Leads.)"
    name, note = cmd["add"], cmd.get("note", "")
    same = store.find_open_lead(name)
    if same:
        return f"📇 “{same['name']}” is already in your leads."
    lid = store.add_lead(name, note)
    from .todochat import remember_undo
    remember_undo(lead=lid, label=name)  # build 361
    return (f"📇 Added lead: “{name}”" + (f" — {note}" if note else "") + "." + _welcome_back(name, store)
            + " Write the pitch from 💰 Money → Leads.")


def _welcome_back(name: str, store: Any) -> str:
    """A repeat customer is the warmest lead there is — say so when one comes back (build 251)."""
    key = " ".join(name.split()).lower()
    won = [d for d in store.leads() if d["status"] == "won"
           and " ".join(str(d["name"]).split()).lower() == key]
    if not won:
        return ""
    last = max(won, key=lambda d: d.get("updated") or 0)
    when = time.strftime("%B %Y", time.localtime(last.get("updated") or time.time()))
    worth = f" (${float(last['value']):,.0f})" if last.get("value") else ""
    more = f" — {len(won)} jobs with them so far" if len(won) > 1 else ""
    return f" 🔁 Repeat customer: you won a job with them in {when}{worth}{more}. Mention it when you call."


def _ghost(lid: int, store: Any, now: float) -> str:
    """They've gone quiet: say how long, put one follow-up on the list for tomorrow morning (once), never message them."""
    d = next((x for x in store.leads() if x["id"] == lid), None)
    if not d:
        return ""
    days = max(0, int((now - (d.get("updated") or now)) // 86400))
    ago = "today" if days == 0 else "yesterday" if days == 1 else f"{days} days ago"
    out = f"📇 {d['name']} — last update {ago} ({d['status']})."
    if d["status"] in ("won", "lost"):
        return out + " That one's already closed — say “" + d["name"] + " replied” if it's back in play."
    out += (" One short, friendly nudge usually does it — people get busy."
            if days >= GHOST_NUDGE_DAYS else " That's not long yet — give it a day or two before nudging.")
    task = f"Follow up with {d['name']}"
    if any(t["text"].lower().startswith(task.lower()) for t in store.todos()):
        return out + f" “{task}” is already on your list."
    from . import when as _when
    due = _when.due_from("tomorrow at 9am", now=now)
    store.add_todo(task, due=due)
    day = time.strftime("%A", time.localtime(due)) if due else ""
    return out + (f" I put “{task}” on your list for {day} at 9 AM." if due else f" I put “{task}” on your list.") + \
        " (I don't message anyone for you.)"


def _wants(lid: int, what: str, store: Any, now: float) -> str:
    d = store.lead(lid)
    if not d:
        return ""
    store.add_lead_note(lid, what)
    out = f"📇 Noted on {d['name']}: “{what}”."
    from . import when as _when
    due = _when.due_from(what, now=now)
    if due:
        rest = re.sub(r"\s+(?:by|before|on|for|until|no later than)$", "", _when.strip(what).strip(), flags=re.I)
        task = f"{d['name']}: {rest}".strip(" :")
        store.add_todo(task, due=due)
        out += f" ⏰ And on your to-do list: “{task}” — {_when.say(due, now)}."
        if re.search(r"\b(?:quote|estimate|bid|proposal|invoice)\b", what, re.I):
            out += f" Want it written? Say “write a quote for {d['name']}”."
    return out


def lead_info(store: Any, lid: int, now: float, worth: bool = False) -> str:
    """Everything BRAVO has on one lead, from the owner's own records (build 336)."""
    d = store.lead(lid)
    if not d:
        return "📇 I couldn't find that lead any more."
    stage = {"new": "not contacted yet", "contacted": "contacted — waiting on them", "replied": "replied 🔥 — follow up",
             "won": "WON 🏆", "lost": "lost"}.get(d["status"], d["status"])
    days = int((now - (d.get("updated") or d.get("created") or now)) // 86400)
    ago = "today" if days <= 0 else "yesterday" if days == 1 else f"{days} days ago"
    out = [f"📇 {d['name']} — {stage} (last update {ago})."]
    try:
        costs = sum(e["amount"] for e in store.job_expenses(d["id"]))  # build 340: what the job has cost
    except Exception:  # noqa: BLE001
        costs = 0.0
    if d.get("value"):
        out.append(f"💵 Worth ${float(d['value']):,.0f}." + (f" 🛒 ${costs:,.0f} spent on it — ${float(d['value']) - costs:,.0f} left."
                                                             if costs else ""))
    elif costs:
        out.append(f"🛒 ${costs:,.0f} spent on this job.")
    if not d.get("value") and worth:  # build 419: asked what it's worth, no price saved yet
        out.append(f"💵 No price saved for it yet — say “{d['name']} is worth 5000” or “sent {d['name']} a quote for 5000”.")
    note = (d.get("note") or "").strip()
    phone = re.search(r"(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]?\d{3}[\s.-]\d{4}", note)
    site = re.search(r"https?://(?!(?:www\.)?(?:maps\.google|google\.[a-z.]+/maps))[^\s·]+", note)
    if phone:
        out.append(f"📞 {phone.group(0).strip()}")
    # build 440: the latest saved address / email get their own line too (they were buried in the notes)
    addr = re.findall(r"(?:^|\n)(?:[A-Z][a-z]{2} \d{1,2}: )?address: ([^\n]+)", note)
    mail = re.search(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", note)
    if addr:
        out.append(f"📍 {addr[-1].strip()}")
    if mail:
        out.append(f"✉️ {mail.group(0)}")
    if site:
        out.append(f"🌐 {site.group(0)}")
    if note:
        lines = [x.strip() for x in note.split("\n") if x.strip()]
        shown = lines[-3:]
        out.append("📝 " + ("\n📝 ".join(shown)) + (f"\n(+{len(lines) - 3} older notes in 💰 Money → Leads)" if len(lines) > 3 else ""))
    else:
        out.append("No notes yet — say “note for " + d["name"] + ": …” to add one.")
    return "\n".join(out)
