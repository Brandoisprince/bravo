"""Build 130: the phone checks whether the lasting bravo.local link works, and /connect shows it."""
from bravo import web as w
from tests.test_web import web  # noqa: F401


def test_lasting_host_from_stable_link():
    old = w.REACH["stable"]
    try:
        w.REACH["stable"] = "http://bravo.local:8765/#key=abc"
        assert w.lasting_host() == "bravo.local:8765"
        w.REACH["stable"] = ""
        assert w.lasting_host() == ""
    finally:
        w.REACH["stable"] = old


def test_lasting_html_states():
    old = w.REACH.get("lasting")
    try:
        w.REACH["lasting"] = None
        assert "hasn't tested" in w.lasting_html()
        w.REACH["lasting"] = {"at": 0, "ok": True, "device": "iPhone"}
        assert "✓ Your iPhone can open" in w.lasting_html()
        w.REACH["lasting"] = {"at": 0, "ok": False, "device": "<b>x"}
        h = w.lasting_html()
        assert "couldn't open" in h and "<b>x" not in h
    finally:
        w.REACH["lasting"] = old


def test_phone_reports_lasting_result(web):  # noqa: F811
    old = w.REACH.get("lasting")
    try:
        r = web("/api/reach/lasting", {"ok": True})
        assert r["ok"] is True and w.REACH["lasting"]["ok"] is True
        web("/api/reach/lasting", {"ok": "yes"})  # only a real true counts
        assert w.REACH["lasting"]["ok"] is False
    finally:
        w.REACH["lasting"] = old


def test_state_carries_lasting_host(web):  # noqa: F811
    assert "lasting" in web("/api/state")


def test_page_only_tries_from_number_links():
    assert "tryLasting(s.lasting)" in w.PAGE and "isNumberHost(location.hostname)" in w.PAGE
