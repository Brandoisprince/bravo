"""Build 328: the chat business search fired on everyday questions ("any snow in Mississauga", "show me news in
Toronto", "houses for sale in Brampton") and sent "me" to Google as a town ("roofers near me")."""
import json

import pytest

from bravo import prospect
from tests.test_prospect import RAW


@pytest.mark.parametrize("t", [
    "any traffic near home", "any events in Toronto this weekend", "show me news in Toronto", "any snow in Mississauga",
    "find lumber prices in Ontario", "show me houses for sale in Brampton", "find apartments for rent near Oakville",
    "any deals in Canadian Tire", "find homes in Mississauga", "look up permits in Mississauga", "find condos in Toronto",
    "find land in Caledon", "find salons in Toronto tonight", "look up the weather in Toronto"])
def test_everyday_questions_are_not_business_searches(t):
    assert prospect.chat_parse(t) is None


@pytest.mark.parametrize("t,what,where", [
    ("find home builders in Milton", "home builders", "Milton"),
    ("find property managers in Toronto", "property managers", "Toronto"),
    ("find construction companies in Milton", "construction companies", "Milton"),
    ("find roofing contractors in Milton", "roofing contractors", "Milton"),
    ("find real estate agents in Oakville", "real estate agents", "Oakville"),
    ("any roofers near me", "roofers", ""),
    ("find hvac companies near me", "hvac companies", ""),
    ("find plumbers near my shop", "plumbers", ""),
])
def test_contractor_targets_still_search(t, what, where):
    assert prospect.chat_parse(t) == {"find": what, "where": where}


def test_near_me_uses_last_town_or_asks(store, monkeypatch):
    monkeypatch.setenv(prospect.KEY_NAME, "AIza" + "x" * 35)
    calls = []

    def http(u, h, b):
        calls.append(json.loads(b)["textQuery"])
        return 200, json.dumps(RAW)
    asked = prospect.chat_run(prospect.chat_parse("any roofers near me"), store, _http=http)
    assert "Which town?" in asked and not calls  # never sends "me" to Google
    prospect.search(store, "salons", "Mississauga", _http=http)  # e.g. a search on the phone
    prospect.chat_run(prospect.chat_parse("any roofers near me"), store, _http=http)
    assert calls[-1] == "roofers in Mississauga"
    prospect._LAST.clear()
