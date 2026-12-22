"""Build 139: the phone remote is laid out like a real remote, and every button maps to a real Roku key."""
import json
import re

from bravo import smarthome, web


def _js_array(name):
    m = re.search(rf"const {name}=(\[.*?\]\]);", web.PAGE, re.S)
    return json.loads(m.group(1))


def test_every_row_key_is_a_button_and_a_roku_key():
    buttons = {a for a, _ in _js_array("REMOTE")}
    rows = _js_array("REMOTE_ROWS")
    keys = [k for r in rows for k in r if k]
    assert set(keys) == buttons                       # nothing dropped, nothing extra
    assert all(k in smarthome.ROKU_KEYS for k in keys)


def test_arrows_form_a_cross_around_ok():
    rows = _js_array("REMOTE_ROWS")
    i = next(n for n, r in enumerate(rows) if "select" in r)
    assert rows[i] == ["left", "select", "right"]
    assert rows[i - 1] == [None, "up", None] and rows[i + 1] == [None, "down", None]


def test_build_175_every_roku_key_has_a_button():
    """Anything chat can press, the remote can press too (build 164's rewind/fast-forward were missing)."""
    buttons = {a for a, _ in _js_array("REMOTE")}
    assert set(smarthome.ROKU_KEYS) - {"power"} <= buttons
    assert ["rewind", "play", "fast_forward"] in _js_array("REMOTE_ROWS")


def test_build_176_answer_sits_under_the_buttons_and_failures_toast():
    js = web.PAGE
    assert "pad.appendChild(msg);  // the answer sits right under the buttons" in js
    assert 'if(r.ok===false)toast("📺 "' in js
