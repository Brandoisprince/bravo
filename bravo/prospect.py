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


def _place(raw: dict) -> dict:
    p = {
        "id": str(raw.get("id", "")),
        "name": str((raw.get("displayName") or {}).get("text", "")).strip(),
        "address": str(raw.get("formattedAddress", "")),
        "website": str(raw.get("websiteUri", "")),
        "phone": str(raw.get("nationalPhoneNumber", "")),
        "rating": float(raw["rating"]) if isinstance(raw.get("rating"), (int, float)) else None,
        "reviews": int(raw.get("userRatingCount") or 0),
        "maps": str(raw.get("googleMapsUri", "")),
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
