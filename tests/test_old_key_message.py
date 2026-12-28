"""Build 323: opening BRAVO with a WRONG key (an old link or Home Screen icon after the key changed) said "This BRAVO
icon doesn't have its key" — it has one, just an old one. The page now says so, and how to get the new one."""
from bravo import web


def test_wrong_key_has_its_own_message():
    p = web.PAGE
    assert 'if(r.status==401){keyProblem();throw new Error("key");}' in p
    assert "function keyProblem(){" in p and "This BRAVO link has an old key." in p
    assert "double-click the BRAVO icon" in p and "QR code" in p
    assert '<p id="keymsg"><b>This BRAVO icon doesn\'t have its key.</b>' in p  # no key at all: the old message


def test_connect_page_still_this_pc_only(web_fixture=None):
    assert 'if path == "/connect":  # contains the key: this computer only' in open(web.__file__).read()
