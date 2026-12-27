"""Build 305: Tailscale setup on the PC page said "Refresh this page" — after signing in, nothing happened until you
thought to refresh. The page now checks every 10 s and shows the phone's QR code by itself."""
import urllib.request

from bravo import web as webmod
from tests.test_web import web  # noqa: F401


def test_states():
    assert webmod.away_state({}) == "missing"
    assert webmod.away_state({"installed": True}) == "signed_out"
    assert webmod.away_state({"installed": True, "running": True, "ip": "100.1.2.3"}) == "ready"


def test_not_ready_page_watches_and_never_says_refresh():
    for st in ({}, {"installed": True}):
        html = webmod._away_html("http://192.168.0.5:8765/#key=abc", _status=lambda st=st: st)
        assert "/connect/away-state" in html and "location.reload()" in html
        assert "efresh this page" not in html


def test_ready_page_has_qr_and_no_watcher():
    html = webmod._away_html("http://192.168.0.5:8765/#key=abc",
                             _status=lambda: {"installed": True, "running": True, "ip": "100.1.2.3"})
    assert "100.1.2.3" in html and "/connect/away-state" not in html


def test_endpoint_this_pc_only(web, monkeypatch):  # noqa: F811
    from tests.test_web import BASE
    monkeypatch.setattr(webmod, "_quick_tailnet_status", lambda: {"installed": True})
    assert web("/connect/away-state") == {"state": "signed_out"}
    req = urllib.request.Request(BASE[0] + "/connect/away-state", headers={"X-Forwarded-For": "100.9.9.9"})
    try:
        urllib.request.urlopen(req, timeout=5)
        assert False, "a proxied (remote) request must be refused"
    except urllib.error.HTTPError as e:
        assert e.code == 403
