"""Build 437: "follow up with Garcia" / "Garcia is ghosting me" (part of a lead's name) went to the AI — now they ask
"Did you mean …?" like the other lead sentences (build 436). Nothing changes on a guess."""
import pytest

from bravo import leadchat

L = [{"id": 1, "name": "Maria Garcia", "status": "contacted"}, {"id": 2, "name": "Ace Plumbing", "status": "new"}]


@pytest.mark.parametrize("t,say", [("follow up with garcia", "follow up with Maria Garcia"),
                                   ("garcia is ghosting me", "Maria Garcia is ghosting me"),
                                   ("Ace is ghosting me", "Ace Plumbing is ghosting me"),
                                   ("follow up with Ace", "follow up with Ace Plumbing")])
def test_asks(t, say):
    assert leadchat.parse(t, L) == {"ask": f"📇 Did you mean {say.split(' with ')[-1].split(' is ')[0]}? "
                                           f"Say “{say}” and I'll update it."}


@pytest.mark.parametrize("t", ["follow up with the bank", "my wife is ghosting me"])
def test_left_alone(t):
    assert leadchat.parse(t, L) is None


def test_full_name_still_acts():
    assert leadchat.parse("follow up with maria garcia", L) == {"follow": 1}
    assert leadchat.parse("maria garcia is ghosting me", L) == {"ghost": 1}
