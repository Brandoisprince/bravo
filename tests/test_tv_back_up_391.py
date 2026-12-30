"""Build 391: since 387 "back up a bit" / "go back a little" pressed the TV's instant replay — but they're also how
people ask BRAVO to re-explain something. The TV only when it's clearly the TV."""
import pytest

from bravo import commands
from tests.test_commands import TV


@pytest.mark.parametrize("t", ["back up a bit", "back up a little", "go back a bit", "go back a little"])
def test_conversation_not_tv(t):
    r = commands.parse(t, [TV])
    assert not r or r.get("action") != "replay"


@pytest.mark.parametrize("t", ["rewind a bit", "jump back a bit", "skip back a little", "go back a bit on the tv",
                               "go back 10 seconds", "back up 5 seconds", "replay that"])
def test_still_tv(t):
    assert commands.parse(t, [TV])["action"] == "replay"
