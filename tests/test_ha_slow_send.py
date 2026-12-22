"""Build 198: a Home Assistant command that times out AFTER sending must not say "couldn't reach"
(the owner would tap again — a second tap reverses a garage door). Read it back and say it MAY have worked."""
import urllib.error

import pytest

from bravo import homeassistant as ha


def client(post_exc=None, state="opening", get_fails=False):
    sent = []

    def h(method, url, token, body):
        if method == "POST":
            sent.append(1)
            if post_exc:
                raise post_exc
            return 200, []
        if get_fails and sent:  # readable before the send, gone after it
            raise TimeoutError()
        return 200, {"state": state}
    return ha.HA("http://192.168.0.5:8123", "t", _http=h, _sleep=lambda x: None)


@pytest.mark.parametrize("exc", [TimeoutError(), ConnectionResetError(), urllib.error.URLError(TimeoutError())])
def test_slow_after_send_says_may_have_worked(exc):
    r = client(exc).run("cover.garage", "open_cover")
    assert r["sent"] and not r["verified"] and not r["ok"]
    assert "MAY have gone through" in r["message"] and "'opening'" in r["message"]
    assert "before tapping again" in r["message"] and "Couldn't reach" not in r["message"]


@pytest.mark.parametrize("exc", [ConnectionRefusedError(), urllib.error.URLError(ConnectionRefusedError())])
def test_refused_means_nothing_sent(exc):
    r = client(exc).run("light.porch", "turn_on")
    assert "nothing was sent" in r["message"] and not r.get("sent")


def test_cannot_read_back_either():
    r = client(TimeoutError(), get_fails=True).run("cover.garage", "open_cover")
    assert "MAY have gone through." in r["message"]


def test_normal_still_verified():
    r = client(state="open").run("cover.garage", "open_cover")
    assert r["verified"] and r["message"].startswith("✓")


def test_down_before_sending_sends_nothing():
    posts = []

    def down(method, url, token, body):
        posts.append(method)
        raise TimeoutError()
    with pytest.raises(TimeoutError):
        ha.HA("http://192.168.0.5:8123", "t", _http=down, _sleep=lambda x: None).run("cover.garage", "open_cover")
    assert "POST" not in posts
