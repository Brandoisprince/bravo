"""Build 138: Home Assistant never fakes a toggle, and says JAMMED straight away."""
from bravo import homeassistant as ha
from tests.test_homeassistant import TOKEN, FakeHA


def _h(fake):
    return ha.HA("192.168.1.50", TOKEN, _http=fake, _sleep=lambda s: None)


def test_toggle_from_unknown_state_is_not_claimed_done():
    f = FakeHA()
    f.st["light.kitchen"]["state"] = "unavailable"
    r = _h(f).run("light.kitchen", "toggle")
    assert r["verified"] is False and "can't tell" in r["message"]


def test_toggle_from_known_state_still_verified():
    r = _h(FakeHA()).run("light.kitchen", "toggle")
    assert r["verified"] is True and r["state"] == "on"


class JamHA(FakeHA):
    def __call__(self, method, url, token, body):
        out = super().__call__(method, url, token, body)
        if "/api/services/lock/" in url:
            self.st["lock.front_door"]["state"] = "jammed"
        return out


def test_jammed_lock_reported_at_once():
    f = JamHA()
    r = _h(f).run("lock.front_door", "unlock")
    assert r["ok"] is False and "JAMMED" in r["message"]
    reads = [c for c in f.calls if c[0] == "GET"]
    assert len(reads) <= 3  # stopped early, didn't poll for 20 s
