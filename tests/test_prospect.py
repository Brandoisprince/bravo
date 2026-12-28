"""Build 325: find local businesses with the owner's own Google Places key. Public business listings only, the key
only in the encrypted vault, nothing ever sent to a business — the owner taps who becomes a lead."""
import json

import pytest

from bravo import prospect, web

RAW = {"places": [
    {"id": "a", "displayName": {"text": "Joe's Roofing"}, "formattedAddress": "1 Main St", "rating": 4.8,
     "userRatingCount": 6, "nationalPhoneNumber": "(555) 111-2222", "googleMapsUri": "https://maps.google.com/?cid=1",
     "businessStatus": "OPERATIONAL", "primaryTypeDisplayName": {"text": "Roofing contractor"}},
    {"id": "b", "displayName": {"text": "Big Roof Co"}, "formattedAddress": "2 Main St", "rating": 4.9,
     "userRatingCount": 400, "websiteUri": "https://bigroof.example", "nationalPhoneNumber": "(555) 333-4444",
     "businessStatus": "OPERATIONAL"},
    {"id": "c", "displayName": {"text": "Gone Roofers"}, "businessStatus": "CLOSED_PERMANENTLY"},
    {"id": "d", "displayName": {"text": "Meh Roofing"}, "websiteUri": "https://meh.example", "rating": 3.2,
     "userRatingCount": 25, "nationalPhoneNumber": "(555) 555-5555", "businessStatus": "OPERATIONAL"}]}


@pytest.fixture
def key(monkeypatch):
    monkeypatch.setenv(prospect.KEY_NAME, "AIza" + "x" * 35)


def fake(calls, code=200, body=None):
    def http(url, headers, data):
        calls.append((url, headers, json.loads(data)))
        return code, json.dumps(RAW if body is None else body)
    return http


def test_search_ranks_room_to_help_and_skips_closed(store, key):
    calls = []
    out = prospect.search(store, "roofers", "Mississauga", _http=fake(calls))
    names = [p["name"] for p in out["places"]]
    assert out["ok"] and names[0] == "Joe's Roofing" and "Gone Roofers" not in names and names[-1] == "Big Roof Co"
    joe = out["places"][0]
    assert any("no website" in i for i in joe["ideas"]) and any("6 Google reviews" in i for i in joe["ideas"])
    assert any("rated 3.2" in i for i in out["places"][1]["ideas"])
    url, headers, body = calls[0]
    assert url == prospect.URL and body["textQuery"] == "roofers in Mississauga"
    assert headers["X-Goog-Api-Key"].startswith("AIza") and "places.websiteUri" in headers["X-Goog-FieldMask"]


def test_cached_for_a_day(store, key):
    calls = []
    prospect.search(store, "roofers", "Mississauga", _http=fake(calls))
    again = prospect.search(store, "Roofers", "mississauga", _http=fake(calls))
    assert len(calls) == 1 and "no Google allowance used" in again["message"]


def test_marks_ones_already_in_leads(store, key):
    store.add_lead("Joe's Roofing", "")
    out = prospect.search(store, "roofers", "Mississauga", _http=fake([]))
    assert out["places"][-1]["name"] == "Joe's Roofing" and out["places"][-1]["in_leads"]


def test_no_key(store, monkeypatch):
    monkeypatch.delenv(prospect.KEY_NAME, raising=False)
    assert "isn't linked yet" in prospect.search(store, "roofers", "Toronto", _http=fake([]))["message"]


def test_google_refusal_is_plain(store, key):
    out = prospect.search(store, "roofers", "Toronto", _http=fake([], 403, {"error": {"status": "PERMISSION_DENIED"}}))
    assert not out["ok"] and "Places API (New)" in out["message"] and "billing" in out["message"]


def test_needs_what_and_where(store, key):
    assert "what kind of business and where" in prospect.search(store, "", "Toronto", _http=fake([]))["message"]


def test_lead_note_has_listing_facts():
    p = prospect._place(RAW["places"][0])
    n = prospect.lead_note(p)
    assert "no website" in n and "(555) 111-2222" in n and "4.8★ (6 reviews)" in n


def test_page_and_safety():
    p = web.PAGE
    assert 'id="findcard"' in p and "Nothing is sent to anyone" in p and "function findGo(" in p
    src = open(web.__file__).read()
    assert 'vault.set_secret(_pr.KEY_NAME, k)' in src  # the key only goes to the encrypted vault
    assert "facebook" not in open(prospect.__file__).read().lower().split('"""')[2]  # no Facebook code, only the note


from tests.test_web import web as webcall  # noqa: E402,F401


def test_endpoints(webcall, monkeypatch):
    monkeypatch.delenv(prospect.KEY_NAME, raising=False)
    st = webcall("/api/prospect/state")
    assert st["linked"] is False
    assert "isn't linked yet" in webcall("/api/prospect/search", {"what": "roofers", "where": "Toronto"})["message"]
    bad = webcall("/api/prospect/key", {"key": "hello"})
    assert not bad["ok"] and "doesn't look like a Google API key" in bad["message"]
    if not st["vault"]:  # no vault on the test PC → never saved anywhere
        r = webcall("/api/prospect/key", {"key": "AIza" + "x" * 35})
        assert not r["ok"] and "vault" in r["message"] and not prospect.has_key()
