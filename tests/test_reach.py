"""Phone-can't-connect helpers: port-80 redirect and read-only Windows checks."""
import http.client

from bravo import reach
from tests.test_web import web  # noqa: F401  (live-server fixture)

PROFILE = """
Name            : HomeWiFi-5G
NetworkCategory : Public

Name            : Ethernet
NetworkCategory : Private
"""

RULES = """
DisplayName : python.exe
Direction   : Inbound
Action      : Block
Enabled     : True
"""


class Run:
    def __init__(self, outs):
        self.outs = outs

    def __call__(self, argv, **kw):
        cmd = argv[-1]
        out = self.outs[0] if "NetConnectionProfile" in cmd else self.outs[1]
        return type("R", (), {"stdout": out})()


def test_parsers():
    assert reach.public_networks(PROFILE) == ["HomeWiFi-5G"]
    assert reach.public_networks("Name : X\nNetworkCategory : Private") == []
    assert reach.blocked_python(RULES)
    assert not reach.blocked_python(RULES.replace("True", "False"))
    assert not reach.blocked_python(RULES.replace("Block", "Allow"))
    assert not reach.blocked_python("")


def test_windows_checks_reports_both_and_only_on_windows():
    found = reach.windows_checks(_run=Run([PROFILE, RULES]), _os="nt")
    assert len(found) == 2 and "Public" in found[0]["problem"] and "Private" in found[0]["fix"]
    assert reach.windows_checks(_run=Run([PROFILE, RULES]), _os="posix") == []
    assert reach.windows_checks(_run=Run(["", ""]), _os="nt") == []


def test_windows_checks_never_raises():
    def boom(*a, **k):
        raise FileNotFoundError("no powershell")
    assert reach.windows_checks(_run=boom, _os="nt") == []


def test_front_door_redirects_to_bravo_port():
    srv = reach.front_door(port=8765, listen="127.0.0.1", door_port=0)
    assert srv is not None
    try:
        c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
        c.request("GET", "/?k=abc123", headers={"Host": "192.168.0.219"})
        r = c.getresponse()
        assert r.status == 302 and r.getheader("Location") == "http://192.168.0.219:8765/?k=abc123"
        c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
        c.request("GET", "//evil.com/x", headers={"Host": "192.168.0.219"})
        assert c.getresponse().getheader("Location").startswith("http://192.168.0.219:8765/")  # same host, always
        c = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
        c.request("GET", "/", headers={"Host": "evil.com/path"})
        assert c.getresponse().status == 400
    finally:
        srv.shutdown()


def test_front_door_busy_port_is_quiet():
    srv = reach.front_door(port=8765, listen="127.0.0.1", door_port=0)
    try:
        assert reach.front_door(listen="127.0.0.1", door_port=srv.server_address[1]) is None
    finally:
        srv.shutdown()


def test_connect_page_shows_phone_help():
    from bravo import web
    web.REACH.update(problems=[{"problem": "Network is Public", "fix": "Set Private"}],
                     short="http://192.168.0.219")
    try:
        page = web.connect_page("http://192.168.0.219:8765/#key=x")
        assert "HOME Wi-Fi" in page and "Network is Public" in page and "http://192.168.0.219<" in page
    finally:
        web.REACH.update(problems=[], short="")


def test_away_from_home_box_on_pc_page():
    from bravo import web
    url = "http://192.168.0.219:8765/#key=abc123"
    none = web._away_html(url, _status=lambda: {"installed": False})
    assert "tailscale.com/download/windows" in none and "SAME account" in none
    signin = web._away_html(url, _status=lambda: {"installed": True, "running": False})
    assert "Log in" in signin
    ready = web._away_html(url, _status=lambda: {"installed": True, "running": True, "ip": "100.64.1.2",
                                                 "dns": "", "serving": False})
    assert "http://100.64.1.2:8765/?k=abc123" in ready and "<svg" in ready
    secure = web._away_html(url, _status=lambda: {"installed": True, "running": True, "ip": "100.64.1.2",
                                                  "dns": "pc.tail1.ts.net", "serving": True})
    assert "https://pc.tail1.ts.net/?k=abc123" in secure
    assert web._away_html(url, _status=lambda: 1 / 0) == ""
    assert "funnel" not in ready


def test_pc_only_pages_refuse_proxied_requests(web):
    """Tailscale's secure link connects from 127.0.0.1 too — it must not count as 'this PC'."""
    import urllib.error
    import urllib.request
    from tests.test_web import BASE
    ok = urllib.request.urlopen(BASE[0] + "/connect", timeout=5)
    assert ok.status == 200 and b"key=" in ok.read()
    for h in ("X-Forwarded-For", "Tailscale-User-Login", "Forwarded"):
        req = urllib.request.Request(BASE[0] + "/connect", headers={h: "100.64.0.9"})
        try:
            urllib.request.urlopen(req, timeout=5)
            raise AssertionError("proxied /connect was served")
        except urllib.error.HTTPError as e:
            assert e.code == 403
    req = urllib.request.Request(BASE[0] + "/setkey", data=b"k=x&api_key=sk-ant-x",
                                 headers={"X-Forwarded-For": "100.64.0.9"})
    try:
        urllib.request.urlopen(req, timeout=5)
        raise AssertionError("proxied /setkey accepted")
    except urllib.error.HTTPError as e:
        assert e.code == 403


def test_secure_link_button(web, settings, store, monkeypatch):
    import urllib.error
    import urllib.request
    from bravo import tailnet, web as w
    from tests.test_web import BASE
    url = "http://192.168.0.219:8765/#key=abc123"
    st = {"installed": True, "running": True, "ip": "100.64.1.2", "dns": "pc.ts.net", "serving": False}
    box = w._away_html(url, _status=lambda: st)
    assert "/securelink" in box and "abc123" in box
    assert "/securelink" not in w._away_html(url, _status=lambda: dict(st, serving=True))
    calls = []
    monkeypatch.setattr(tailnet, "secure_link_on", lambda port: calls.append(port) or
                        "One-time step: Open this link, tap Enable:\nhttps://login.tailscale.com/f/serve?node=x")
    # wrong key → refused, nothing run
    try:
        urllib.request.urlopen(urllib.request.Request(BASE[0] + "/securelink", data=b"k=wrong"), timeout=5)
        raise AssertionError("accepted a wrong key")
    except urllib.error.HTTPError as e:
        assert e.code == 403
    # proxied (came in over Tailscale) → refused
    try:
        urllib.request.urlopen(urllib.request.Request(BASE[0] + "/securelink", data=b"k=x",
                                                      headers={"Tailscale-User-Login": "a@b"}), timeout=5)
        raise AssertionError("accepted a proxied request")
    except urllib.error.HTTPError as e:
        assert e.code == 403
    assert calls == []
    # right key, typed on this PC → runs, shows a clickable Enable link, audited
    good = urllib.request.urlopen(urllib.request.Request(
        BASE[0] + "/securelink", data=("k=" + w.get_token(settings)).encode()), timeout=5).read().decode()
    assert calls and '<a href="https://login.tailscale.com/f/serve?node=x"' in good
    assert any(a["event"] == "tailnet.secure_on" for a in store.audit_log())


def test_tailscale_status_is_quick_and_cached(monkeypatch):
    from bravo import tailnet, web as w
    calls = []
    monkeypatch.setattr(tailnet, "status", lambda timeout=20: calls.append(timeout) or {"installed": False})
    w._TS_CACHE.update(at=0.0, st=None)
    w._quick_tailnet_status(); w._quick_tailnet_status()
    assert calls == [3]  # short timeout, and the second call came from the cache
    w._TS_CACHE.update(at=0.0, st=None)


def test_connect_page_uses_the_current_address(web, monkeypatch):
    """BRAVO started before Wi-Fi was up (or the router changed the PC's number): the QR must
    show the address the PC has NOW."""
    import urllib.request
    from bravo import web as w
    from tests.test_web import BASE
    monkeypatch.setitem(w.REACH, "live", True)
    monkeypatch.setitem(w.REACH, "short", "live")
    monkeypatch.setattr(w, "lan_ip", lambda: "192.168.0.233")
    page = urllib.request.urlopen(BASE[0] + "/connect", timeout=5).read().decode()
    assert "http://192.168.0.233:" in page and "Short address (home Wi-Fi only): <code>http://192.168.0.233<" in page


def test_phone_visit_shown_on_pc_page(web):
    import time
    import urllib.error
    import urllib.request
    from bravo import web as w
    from tests.test_web import BASE
    w.REACH["visit"] = None
    assert "No phone has reached BRAVO" in w.visit_html()
    # a request that came through a proxy (like Tailscale's secure link) counts as a phone visit
    req = urllib.request.Request(BASE[0] + "/api/state", headers={"X-Bravo-Key": "stale", "X-Forwarded-For": "100.64.0.9"})
    try:
        urllib.request.urlopen(req, timeout=5)
    except urllib.error.HTTPError:
        pass
    assert w.REACH["visit"]["ok"] is False and "old or missing key" in w.visit_html()
    w.REACH["visit"] = {"at": time.time() - 180, "ip": "192.168.0.40", "ok": True, "via": "home Wi-Fi"}
    assert "reached BRAVO 3 min ago (over home Wi-Fi)" in w.visit_html()
    w.REACH["visit"] = None


def test_pc_own_requests_are_not_phone_visits(web):
    from bravo import web as w
    w.REACH["visit"] = None
    web("/api/state")
    assert w.REACH["visit"] is None


LID = """
Power Setting GUID: 5ca83367-6e45-459f-a27b-476b1d01c936  (Lid close action)
  Possible Setting Index: 000
  Possible Setting Friendly Name: Do nothing
  Possible Setting Index: 001
  Possible Setting Friendly Name: Sleep
Current AC Power Setting Index: 0x00000001
Current DC Power Setting Index: 0x00000001
"""


class RunLid(Run):
    def __call__(self, argv, **kw):
        if "LIDACTION" in argv[-1]:
            return type("R", (), {"stdout": self.outs[2]})()
        return super().__call__(argv, **kw)


def test_lid_sleep_is_flagged():
    assert reach.lid_actions(LID) == (1, 1)
    assert reach.lid_actions("") == (None, None)
    found = reach.windows_checks(_run=RunLid(["", "", LID]), _os="nt")
    assert len(found) == 1 and "lid" in found[0]["problem"] and "Do nothing" in found[0]["fix"]


def test_lid_do_nothing_plugged_in_is_fine_or_battery_only_note():
    ok = LID.replace("AC Power Setting Index: 0x00000001", "AC Power Setting Index: 0x00000000")
    found = reach.windows_checks(_run=RunLid(["", "", ok]), _os="nt")
    assert len(found) == 1 and "On battery" in found[0]["problem"]
    both = ok.replace("DC Power Setting Index: 0x00000001", "DC Power Setting Index: 0x00000000")
    assert reach.windows_checks(_run=RunLid(["", "", both]), _os="nt") == []


def test_home_screen_icon_opens_in_safari_not_blank_fullscreen():
    from bravo import web as w
    head = w.PAGE.split("</head>")[0]
    assert 'name="apple-mobile-web-app-capable"' not in head
    assert 'name="mobile-web-app-capable"' not in head
    assert 'rel="apple-touch-icon"' in head        # still a proper BRAVO icon
    assert any("WHITE page" in t for t in reach.PHONE_TIPS)


def test_device_names():
    from bravo import web as w
    assert w.device_name("Mozilla/5.0 (iPhone; CPU iPhone OS 18_0 like Mac OS X) Safari") == "iPhone"
    assert w.device_name("Mozilla/5.0 (Linux; Android 14; Pixel 8)") == "Android phone"
    assert w.device_name("Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131") == "computer"
    assert w.device_name("") == "phone"


def test_iphone_visit_named_and_pc_own_lan_address_ignored(monkeypatch):
    import time
    from bravo import web as w
    w.REACH["visit"] = {"at": time.time(), "ip": "192.168.0.40", "ok": True, "via": "home Wi-Fi",
                        "device": "iPhone"}
    assert "Your iPhone reached BRAVO just now" in w.visit_html()
    w.REACH["visit"] = None
    # the PC opening BRAVO by its own LAN address is not a phone visit; a phone, or the secure link, is
    monkeypatch.setattr(w, "_own_ip", lambda: "192.168.0.219")
    assert not w.counts_as_visit("192.168.0.219", {}, False)
    assert w.counts_as_visit("192.168.0.40", {}, False)
    assert w.counts_as_visit("192.168.0.219", {"X-Forwarded-For": "100.64.0.2"}, False)
    assert not w.counts_as_visit("127.0.0.1", {}, True)
