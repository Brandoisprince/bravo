"""Build 354: a Google listing's website / Maps address becomes a tappable link (🔎 Find results, the lead's note).
Only plain http(s) addresses are kept — a javascript: or data: "website" would otherwise run on the phone page."""
import pytest

from bravo import prospect, web as webmod


@pytest.mark.parametrize("bad", ["javascript:alert(1)", "JavaScript:alert(1)", " javascript:x", "data:text/html,hi",
                                 'https://a.com" onmouseover=x', "https://a b.com", "ftp://x", "vbscript:x",
                                 "https://a.com/\x00", "https://" + "a" * 600, None, 42])
def test_bad_links_dropped(bad):
    assert prospect._web(bad) == ""


@pytest.mark.parametrize("good", ["https://example.com", "http://x.ca/a?b=1&c=2", "https://maps.google.com/?cid=123"])
def test_good_links_kept(good):
    assert prospect._web(good) == good


def test_place_and_note():
    raw = {"id": "1", "displayName": {"text": "Evil Co"}, "websiteUri": "javascript:alert(document.cookie)",
           "googleMapsUri": "javascript:alert(1)", "nationalPhoneNumber": "416-555-0100"}
    p = prospect._place(raw)
    assert p["website"] == "" and p["maps"] == ""
    assert "javascript" not in prospect.lead_note(p)


def test_page_checks_map_link():
    assert "if(p.maps&&/^https?:\\/\\//i.test(p.maps))" in webmod.PAGE
