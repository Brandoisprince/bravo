"""Find local businesses that could use what BRAVO's owner sells (build 325).

Uses Google's official Places API (Text Search) with the owner's own key — the key lives only in BRAVO's
encrypted vault. Only PUBLIC business listings (name, address, phone, website, rating) — no private people,
no scraping. Nothing is ever sent to a business: the owner picks who to add as a lead, BRAVO drafts the pitch,
the owner sends it himself.

Facebook Marketplace is not searched: Facebook has no official way to do it, automated scraping breaks its
rules (and can get the owner's account banned), and most sellers there are private people.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.request
from typing import Any, Callable

KEY_NAME = "BRAVO_GOOGLE_PLACES_KEY"
URL = "https://places.googleapis.com/v1/places:searchText"
FIELDS = ("places.id,places.displayName,places.formattedAddress,places.websiteUri,places.nationalPhoneNumber,"
          "places.rating,places.userRatingCount,places.businessStatus,places.googleMapsUri,"
          "places.primaryTypeDisplayName")
CACHE_SECONDS = 24 * 3600  # the same search twice in a day doesn't spend the owner's Google allowance again

Http = Callable[[str, dict, bytes], tuple[int, str]]


def _default_http(url: str, headers: dict, body: bytes) -> tuple[int, str]:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")


def has_key() -> bool:
    return bool(os.environ.get(KEY_NAME, "").strip())


def clean_query(what: str, where: str) -> str:
    what = re.sub(r"\s+", " ", str(what or "")).strip()[:60]
    where = re.sub(r"\s+", " ", str(where or "")).strip()[:60]
    if len(what) < 2 or len(where) < 2:
        raise ValueError("Say what kind of business and where — e.g. “roofers” in “Mississauga”.")
    return f"{what} in {where}"


def ideas(p: dict) -> list[str]:
    """What BRAVO's owner could offer this business — read from its public listing only. Plain guesses, labeled so."""
    out = []
    site, n, rating = p.get("website"), p.get("reviews") or 0, p.get("rating")
    if not site:
        out.append("no website on Google — offer a simple site with online booking")
    if n < 15:
        out.append(f"only {n} Google review{'s' * (n != 1)} — offer automatic review requests after each job")
    if rating is not None and rating < 4.0 and n >= 10:
        out.append(f"rated {rating:.1f} — offer AI-drafted replies to reviews")
    if not p.get("phone"):
        out.append("no phone listed — offer an AI answering service / text-back")
    if not out:
        out.append("solid listing — offer after-hours AI call & text answering so no job is missed")
    return out


def score(p: dict) -> int:
    """Higher = more room to help. A guess from the public listing, for sorting only."""
    s = 0
    s += 3 if not p.get("website") else 0
    n = p.get("reviews") or 0
    s += 2 if n < 15 else 1 if n < 40 else 0
    s += 1 if (p.get("rating") is not None and p["rating"] < 4.0 and n >= 10) else 0
    s += 1 if not p.get("phone") else 0
    return s


def _web(v: Any) -> str:
    """Only a plain http(s) web address is kept (build 354): a listing's 'website' becomes a tappable link on the phone
    and in a lead's note, so javascript:, data:, odd schemes, spaces or control characters are dropped."""
    v = str(v or "").strip()
    if len(v) > 500 or not re.fullmatch(r"https?://[^\s<>\"'\x00-\x1f\x7f]+", v, re.I):
        return ""
    return v


def _place(raw: dict) -> dict:
    p = {
        "id": str(raw.get("id", "")),
        "name": str((raw.get("displayName") or {}).get("text", "")).strip(),
        "address": str(raw.get("formattedAddress", "")),
        "website": _web(raw.get("websiteUri")),
        "phone": str(raw.get("nationalPhoneNumber", "")),
        "rating": float(raw["rating"]) if isinstance(raw.get("rating"), (int, float)) else None,
        "reviews": int(raw.get("userRatingCount") or 0),
        "maps": _web(raw.get("googleMapsUri")),
        "type": str((raw.get("primaryTypeDisplayName") or {}).get("text", "")),
        "status": str(raw.get("businessStatus", "OPERATIONAL")),
    }
    p["ideas"] = ideas(p)
    p["score"] = score(p)
    return p


def search(store: Any, what: str, where: str, _http: Http | None = None, now: float | None = None) -> dict:
    """{'ok', 'query', 'places': [...], 'message'} — open businesses, most room-to-help first, ones already in
    Leads marked. Cached a day per search."""
    try:
        q = clean_query(what, where)
    except ValueError as e:
        return {"ok": False, "message": str(e), "places": []}
    key = os.environ.get(KEY_NAME, "").strip()
    if not key:
        return {"ok": False, "places": [], "message": "Google isn't linked yet — add your Google Places key in "
                "💰 Money → 🔎 Find businesses (it's kept encrypted on this PC)."}
    now = time.time() if now is None else now
    ck = "prospect_cache:" + q.lower()
    try:
        cached = json.loads(store.get_setting(ck, "") or "{}")
    except ValueError:
        cached = {}
    if cached.get("at", 0) > now - CACHE_SECONDS and isinstance(cached.get("raw"), list):
        raw, fresh = cached["raw"], False
    else:
        body = json.dumps({"textQuery": q, "maxResultCount": 20}).encode()
        headers = {"Content-Type": "application/json", "X-Goog-Api-Key": key, "X-Goog-FieldMask": FIELDS}
        try:
            code, text = (_http or _default_http)(URL, headers, body)
        except Exception as e:  # noqa: BLE001
            from . import plainerr
            return {"ok": False, "places": [], "message": f"Couldn't reach Google ({plainerr.why(e)}). Try again."}
        if code != 200:
            return {"ok": False, "places": [], "message": _google_error(code, text)}
        try:
            raw = json.loads(text).get("places") or []
        except ValueError:
            return {"ok": False, "places": [], "message": "Google sent back something I couldn't read. Try again."}
        store.set_setting(ck, json.dumps({"at": now, "raw": raw}))
        fresh = True
    store.set_setting(WHERE_SETTING, re.sub(r"\s+", " ", str(where)).strip()[:60])
    have = {re.sub(r"\W+", "", d["name"].lower()) for d in store.leads()}
    places = [_place(r) for r in raw]
    places = [p for p in places if p["name"] and p["status"] == "OPERATIONAL"]
    for p in places:
        p["in_leads"] = re.sub(r"\W+", "", p["name"].lower()) in have
        p["note"] = lead_note(p)
    places.sort(key=lambda p: (p["in_leads"], -p["score"], p["reviews"]))
    n = len(places)
    msg = (f"🔎 {n} open {'business' if n == 1 else 'businesses'} for “{q}” — most room to help first."
           if n else f"🔎 Google found no open businesses for “{q}”. Try a nearby town or another word.")
    if not fresh and n:
        msg += " (Saved from earlier today — no Google allowance used.)"
    return {"ok": True, "query": q, "places": places, "message": msg}


def _google_error(code: int, text: str) -> str:
    try:
        err = json.loads(text).get("error") or {}
    except ValueError:
        err = {}
    status, msg = str(err.get("status", "")), str(err.get("message", ""))
    if code in (400, 403) and ("API key not valid" in msg or status == "INVALID_ARGUMENT" and "key" in msg.lower()):
        return "Google says that key isn't valid. Copy it again from Google Cloud → Credentials."
    if code == 403:
        return ("Google refused the search — in Google Cloud, turn on “Places API (New)” for this key and make sure "
                "billing is set up on the project (Google asks for it even inside the free allowance).")
    if code == 429:
        return "Google says you've hit today's search limit. Try again tomorrow."
    from . import plainerr
    return f"Google didn't answer the search ({plainerr.http_words(code)})."


def lead_note(p: dict) -> str:
    """What gets saved on the lead — the public listing facts + the idea, so the pitch writer has something real."""
    bits = ["; ".join(p.get("ideas") or [])]
    if p.get("type"):
        bits.append(p["type"])
    if p.get("phone"):
        bits.append(p["phone"])
    if p.get("website"):
        bits.append(p["website"])
    if p.get("rating") is not None:
        bits.append(f"{p['rating']:.1f}★ ({p.get('reviews', 0)} reviews)")
    if p.get("maps"):
        bits.append(p["maps"])
    return " · ".join(b for b in bits if b)[:500]


# ---- chat (build 327): "find roofers in Mississauga" → the same search; "add 2" / "add Joe's Roofing as a lead" ----
_FIND = re.compile(
    r"^(?:(?:can you |could you |please )?(?:find|search(?: google| maps)?(?: for)?|look (?:for|up)|show me|get me|"
    r"who are(?: the)?|any)\s+)(?:me\s+)?(?:some\s+|local\s+|all(?: the)?\s+)*"
    r"(?P<what>[a-z][a-z &'/-]{2,40}?)\s+(?P<biz>businesses\s+|companies\s+|shops\s+|contractors\s+|stores\s+)?(?:in|near|around)\s+"
    r"(?P<where>[a-z0-9][a-z0-9 .,'-]{1,50}?)\s*[?.!]*$", re.I)
_NOT_WHAT = re.compile(r"^(?:my|the|your|our|a|an|this|that|it|him|her|them|me|out|what|who|where|how|anything|something|stuff|things?)\b", re.I)
_NOT_WHERE = re.compile(r"^(?:my|the|your|our|this|that|it|here|there|progress|stock|today|tomorrow|tonight|last|next|"
                        r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t|tember)?|"
                        r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d{4}|\d{1,2} ?(?:days?|weeks?|months?))\b(?![-'])", re.I)
_NOT_WHAT_ANY = re.compile(r"\b(?:invoices?|leads?|to-?dos?|tasks?|reminders?|jobs?|messages?|emails?|texts?|"
                           r"payments?|bills?|receipts?|notes?|files?|docs?|documents?|photos?|pictures?|"
                           # build 328: things that aren't businesses — "any snow in Mississauga", "show me news in Toronto"
                           r"weather|traffic|news|snow|rain|storms?|events?|deals?|sales?|prices?|costs?|rates?|scores?|"
                           r"accidents?|closures?|listings?|permits?|for sale|for rent|games?|shows?|movies?|concerts?)\b|"
                           # a home or a piece of land is a listing, not a business — but "home builders" and
                           # "property managers" are exactly who a contractor pitches, so only when it's the last word
                           r"\b(?:houses?|homes?|condos?|apartments?|rentals?|properties|property|land|lots?|construction)$",
                           re.I)
_TIME_IN_WHERE = re.compile(r"\b(?:today|tonight|tomorrow|this (?:week(?:end)?|month|year|morning|afternoon|evening)|"
                            r"next (?:week|month)|right now|now)\b", re.I)
_NEAR_ME = re.compile(r"^(?:me|us|here|home|my (?:house|place|home|area|shop|office)|where i am|my location)$", re.I)
WHERE_SETTING = "prospect_where"  # the last town the owner searched — "roofers near me" uses it
_ADD = re.compile(r"^(?:add|save|keep)\s+(?:#|number\s+|no\.?\s*)?(?P<n>\d{1,2}|the (?:first|second|third|fourth|fifth|"
                  r"top|last) one|(?P<name>.+?))\s*(?:(?:as|to)\s+(?:a\s+)?(?:my\s+)?leads?)?\s*[?.!]*$", re.I)
_ORD = {"first": 1, "top": 1, "second": 2, "third": 3, "fourth": 4, "fifth": 5}
_LAST: list[dict] = []  # the last chat search's results, in the order shown (the PC's memory only)
SHOW = 5


def chat_parse(text: str) -> dict | None:
    t = re.sub(r"\s+", " ", str(text or "")).strip()
    m = _FIND.match(t)
    topic_ok = bool(m) and (bool(m.group("biz")) or not _NOT_WHAT_ANY.search(m.group("what")))
    if m and _NEAR_ME.match(m.group("where").strip(" ,.")) and not _NOT_WHAT.match(m.group("what")) and topic_ok:
        what = re.sub(r"^(?:businesses|companies)$", "", m.group("what").strip(), flags=re.I)
        if m.group("biz") and what:
            what += " " + m.group("biz").strip().lower()
        return {"find": what or "businesses", "where": ""}  # filled with the last town, or BRAVO asks which town
    if m and not _NOT_WHAT.match(m.group("what")) and not _NOT_WHERE.match(m.group("where")) \
            and topic_ok and not _TIME_IN_WHERE.search(m.group("where")):
        what = re.sub(r"^(?:businesses|companies)$", "", m.group("what").strip(), flags=re.I)
        if m.group("biz") and what:
            what += " " + m.group("biz").strip().lower()
        return {"find": what or "businesses", "where": m.group("where").strip(" ,.")}
    m = _ADD.match(t)
    if m and not _LAST and re.fullmatch(r"\d{1,2}|the (?:first|second|third|fourth|fifth|top|last) one", m.group("n").lower()):
        return {"pick": 0}  # "add 1" with no search yet
    if m and _LAST:
        n = m.group("n").lower()
        if n.isdigit():
            return {"pick": int(n)}
        if n.startswith("the "):
            word = n.split()[1]
            return {"pick": len(_LAST) if word == "last" else _ORD[word]}
        name = (m.group("name") or "").strip().lower()
        if re.search(r"\b(?:as|to)\s+(?:a\s+)?(?:my\s+)?leads?\b", t, re.I) and any(
                re.sub(r"\W+", "", name) in re.sub(r"\W+", "", p["name"].lower()) for p in _LAST):
            return {"pick_name": name}  # build 336: a name not in the last search is a normal new lead
        if any(re.sub(r"\W+", "", name) == re.sub(r"\W+", "", p["name"].lower()) for p in _LAST):
            return {"pick_name": name}
    return None


def chat_run(cmd: dict, store: Any, _http: Http | None = None) -> str:
    if "find" in cmd:
        where = cmd["where"] or store.get_setting(WHERE_SETTING, "")
        if not where:
            return f"🔎 Which town? Say “find {cmd['find']} in Mississauga” (any city or zip) — I'll remember it for “near me”."
        out = search(store, cmd["find"], where, _http=_http)
        if not out["ok"]:
            return "🔎 " + out["message"].lstrip("🔎 ")
        places = out["places"]
        _LAST[:] = places[:SHOW]
        if not places:
            return out["message"]
        lines = [out["message"]]
        for i, p in enumerate(_LAST, 1):
            tag = " (already a lead)" if p["in_leads"] else ""
            facts = [f"{p['rating']:.1f}★ ({p['reviews']})" if p.get("rating") is not None else "no reviews",
                     "no website" if not p.get("website") else "", p.get("phone", "")]
            lines.append(f"{i}. {p['name']}{tag} — " + " · ".join(f for f in facts if f) + f"\n   💡 {p['ideas'][0]}")
        more = len(places) - len(_LAST)
        lines.append((f"…and {more} more in 💰 Money → 🔎 Find businesses. " if more > 0 else "")
                     + "Say “add 1” (or a name) to save one as a lead — nothing is sent to them.")
        return "\n".join(lines)
    if "pick" in cmd:
        if not _LAST:
            return "🔎 Search first — say “find roofers in Mississauga” (your trade and town), then “add 1”."
        if not 1 <= cmd["pick"] <= len(_LAST):
            return f"🔎 Pick a number from 1 to {len(_LAST)} from the last search."
        p = _LAST[cmd["pick"] - 1]
    else:
        key = re.sub(r"\W+", "", cmd["pick_name"])
        hits = [p for p in _LAST if key and key in re.sub(r"\W+", "", p["name"].lower())]
        if len(hits) != 1:
            return ("🔎 Which one? Say its number from the last search, e.g. “add 1”." if hits else None) or \
                   f"🔎 “{cmd['pick_name']}” wasn't in the last search. Say its number, e.g. “add 1”."
        p = hits[0]
    same = store.find_open_lead(p["name"])
    if same:
        return f"📇 {p['name']} is already in your leads."
    store.add_lead(p["name"], p.get("note") or lead_note(p))
    p["in_leads"] = True
    return (f"📇 Added {p['name']} as a lead, with their phone, rating and map link. Nothing was sent to them. "
            "Tap ✍️ Write pitch on it in 💰 Money → Leads.")
