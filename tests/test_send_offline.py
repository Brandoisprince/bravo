"""Build 141: a message typed while the PC is unreachable is never lost, and one tap sends once."""
import re

from bravo import web


def _send_src():
    return re.search(r"async function send\(kind\)\{.*?\n\$\(\"box\"\)\.addEventListener", web.PAGE, re.S).group(0)


def test_box_cleared_only_after_the_pc_has_it():
    src = _send_src()
    api_at = src.index('"/api/chat"')
    clear_at = src.index('$("box").value=""', api_at)       # the clear comes AFTER the send…
    assert clear_at > api_at
    # …and nowhere before it (command path + chat path), except the local remote shortcut, which sends nothing
    assert src.count('$("box").value=""') == 3
    shortcut = src[src.index("WANT_REMOTE.test(t)"):src.index("return;}", src.index("WANT_REMOTE.test(t)"))]
    assert "api(" not in shortcut and '$("box").value=""' in shortcut
    assert "catch(e)" in src and "sendFail(e,kind,t)" in src


def test_double_tap_guard_and_timeout_message():
    assert "if(!t||sending)return" in web.PAGE
    assert "It MAY have got your message" in web.PAGE      # a timeout is not claimed as a failure
