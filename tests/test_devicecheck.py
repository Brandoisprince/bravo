"""Device self-test: look-only checks of the owner's own devices, plus the tap-only wiggle test.

All network traffic is simulated — the real thing runs on the owner's PC.
"""
import socket

from bravo import devicecheck, smarthome
from tests.test_web import web  # noqa: F401  (reuse the live-server fixture)

INFO = ("<device-info><friendly-device-name>Living Room</friendly-device-name>"
        "<model-name>TCL 55S</model-name><power-mode>PowerOn</power-mode></device-info>")
APP = '<active-app><app id="12">Netflix</app></active-app>'


class KV:
    def __init__(self):
        self.d = {}

    def get_setting(self, k, default=""):
        return self.d.get(k, default)

    def set_setting(self, k, v):
        self.d[k] = v


def tv_http(down_hosts=()):
    calls = []

    def http(method, url, timeout):
        calls.append((method, url))
        if any(h in url for h in down_hosts):
            raise OSError("no route")
        if url.endswith("/query/device-info"):
            return 200, INFO
        if url.endswith("/query/active-app"):
            return 200, APP
        return 200, ""
    http.calls = calls
    return http


def test_full_self_test_reports_each_device():
    kv = KV()
    smarthome.add_device(kv, "Living room TV", "roku", host="192.168.1.20")
    smarthome.add_device(kv, "Old TV", "roku", host="192.168.1.99")
    smarthome.add_device(kv, "Office PC", "wol", mac="aa:bb:cc:dd:ee:ff")
    http = tv_http(down_hosts=("192.168.1.99",))
    r = devicecheck.run(
        kv, _http=http,
        _find_rokus=lambda: {"ok": True, "rokus": [
            {"host": "192.168.1.20", "name": "Living Room"},
            {"host": "192.168.1.55", "name": "Bedroom Roku"}]},
        _find_ps=lambda: {"ok": True, "consoles": [
            {"host": "192.168.1.40", "name": "PS5-123", "type": "PS5", "state": "on",
             "app": "Fortnite"}]})
    by = {c["name"]: c for c in r["checks"]}
    assert by["Living room TV"]["status"] == "ok" and "showing: Netflix" in by["Living room TV"]["detail"]
    assert by["Old TV"]["status"] == "fail" and "same Wi-Fi" in by["Old TV"]["fix"]
    assert by["Office PC"]["status"] == "info"
    assert by["Bedroom Roku"]["status"] == "warn"                  # found, not added
    assert by["PS5-123"]["status"] == "ok" and "playing Fortnite" in by["PS5-123"]["detail"]
    assert r["fails"] == 1 and "not answering" in r["summary"]
    assert all(m == "GET" for m, _ in http.calls)                  # look-only: nothing sent


def test_nothing_set_up_yet():
    r = devicecheck.run(KV(), _find_rokus=lambda: {"ok": True, "rokus": []},
                        _find_ps=lambda: {"ok": True, "consoles": []})
    names = [c["name"] for c in r["checks"]]
    assert "Roku search" in names and "PlayStation" in names and r["fails"] == 0


def test_search_failure_is_reported_not_raised():
    def boom():
        raise OSError("x")
    r = devicecheck.run(KV(), _find_rokus=boom, _find_ps=boom)
    assert r["ok"] and any(c["status"] == "fail" for c in r["checks"])


def test_alerts_fire_once_per_new_failure():
    res = {"checks": [{"name": "Old TV", "status": "fail"}, {"name": "TV", "status": "ok"}]}
    fresh, last = devicecheck.new_failures(res, set())
    assert [c["name"] for c in fresh] == ["Old TV"]
    fresh, last = devicecheck.new_failures(res, last)
    assert fresh == []                                             # still failing: no repeat
    fresh, last = devicecheck.new_failures({"checks": []}, last)
    assert last == set()                                           # recovered: alert again next time


def test_wiggle_goes_up_then_back_down():
    http = tv_http()
    r = smarthome.roku_wiggle({"name": "TV", "protocol": "roku", "host": "192.168.1.20"}, _http=http)
    assert r["ok"] and [u.rsplit("/", 1)[1] for m, u in http.calls] == ["VolumeUp", "VolumeDown"]
    r = smarthome.roku_wiggle({"name": "TV", "protocol": "roku", "host": "192.168.1.20"},
                              _http=tv_http(down_hosts=("192.168.1.20",)))
    assert not r["ok"]


# ---- PlayStation look-only discovery ----
PS_ON = ("HTTP/1.1 200 Ok\nhost-id:ABC\nhost-type:PS5\nhost-name:PS5-123\n"
         "running-app-name:Fortnite\nsystem-version:09000000\n")
PS_REST = "HTTP/1.1 620 Server Standby\nhost-id:ABC\nhost-type:PS5\nhost-name:PS5-123\n"


def test_parse_ddp():
    assert smarthome.parse_ddp(PS_ON)["state"] == "on"
    assert smarthome.parse_ddp(PS_REST) == {"state": "resting", "name": "PS5-123", "type": "PS5",
                                            "app": "", "system": ""}
    assert smarthome.parse_ddp("HTTP/1.1 200 OK\r\nST: roku:ecp\r\n") == {}
    assert smarthome.parse_ddp("garbage") == {}


class FakeBroadcast:
    def __init__(self, replies):
        self.replies, self.sent = list(replies), []

    def setsockopt(self, *a):
        pass

    def settimeout(self, t):
        pass

    def sendto(self, data, addr):
        self.sent.append((data, addr))

    def recvfrom(self, n):
        if self.replies:
            return self.replies.pop(0)
        raise socket.timeout()

    def close(self):
        pass


def test_find_playstations_asks_only_and_keeps_home_addresses():
    t = [0.0]

    def clock():
        t[0] += 0.5
        return t[0]
    net = FakeBroadcast([(PS_ON.encode(), ("192.168.1.40", 9302)),
                         (PS_ON.encode(), ("192.168.1.40", 9302)),          # duplicate
                         (PS_ON.encode(), ("8.8.8.8", 9302))])              # not home network
    r = smarthome.find_playstations(_sock=lambda: net, wait=5, _clock=clock)
    assert [c["host"] for c in r["consoles"]] == ["192.168.1.40"]
    assert {p for _, (_, p) in net.sent} == {9302, 987}
    assert all(d.startswith(b"SRCH") for d, _ in net.sent)                  # a question, nothing else


def test_routes(web, monkeypatch):
    from bravo import devicecheck as dc
    monkeypatch.setattr(dc, "run", lambda store: {"ok": True, "checks": [], "summary": "s", "fails": 0})
    assert web("/api/devicetest", {"go": 1})["summary"] == "s"
    did = web("/api/smart/add", {"name": "TV", "protocol": "roku", "host": "192.168.1.20"})["device"]["id"]
    monkeypatch.setattr(smarthome, "_default_http", tv_http())
    assert web("/api/smart/wiggle", {"id": did})["ok"]


def test_device_tick_alerts_once_and_waits_between_runs(settings, store, monkeypatch):
    from bravo.web import Jobs
    res = {"ok": True, "fails": 1, "summary": "x",
           "checks": [{"name": "Old TV", "status": "fail", "detail": "Didn't answer.", "fix": "Plug it in."}]}
    runs = []
    monkeypatch.setattr(devicecheck, "run", lambda st: runs.append(1) or res)
    jobs = Jobs(settings)
    jobs.device_tick(store, force=True)
    jobs.device_tick(store, force=True)                     # still failing
    jobs.device_tick(store)                                 # not due yet: no new run
    alerts = store._all("SELECT title FROM memory WHERE kind='alert'")
    assert [a["title"] for a in alerts] == ["Old TV isn't answering"] and len(runs) == 2
