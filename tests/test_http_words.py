"""Build 290: "Home Assistant answered 401", "Living room TV answered 500", "refused to open YouTube (503)" — web
status codes in messages the owner reads. Now plain words, and a guard so a bare code doesn't creep back in."""
import re
from pathlib import Path

import pytest

from bravo import homeassistant as ha, plainerr


@pytest.mark.parametrize("code,words", [(401, "login or token is wrong"), (403, "isn't allowed"),
                                        (404, "couldn't find that"), (500, "problem of its own"),
                                        (503, "problem of its own"), (429, "too many requests"), (400, "didn't accept"),
                                        (302, "didn't expect"), ("x", "didn't expect")])
def test_words(code, words):
    assert words in plainerr.http_words(code)


def test_home_assistant_messages():
    c = ha.HA("http://192.168.1.5:8123", "t", _http=lambda m, u, tok, b: (500, None))
    assert c.ping()["message"] == ("Home Assistant didn't connect: it had a problem of its own — try again in a "
                                   "minute (restarting it usually fixes this).")


def test_no_bare_codes_in_messages():
    src = Path(__file__).resolve().parents[1] / "bravo"
    bad = []
    for f in ("homeassistant.py", "smarthome.py", "automotive.py", "devices.py", "commands.py", "carchat.py"):
        for n, line in enumerate((src / f).read_text().splitlines(), 1):
            if '"message"' in line and re.search(r"(?:answered|refused)\s*\(?\{status\}", line):
                bad.append(f"{f}:{n}")
    assert not bad, bad
