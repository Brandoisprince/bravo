"""Build 213: everyday ways to ask for the to-do list."""
import pytest

from bravo import todochat as tc


@pytest.mark.parametrize("s", ["what's left", "what's left to do", "what's on my plate today", "What's left?",
                               "how many things on my list", "how many things are left",
                               "how much is left on my list", "what else do I have to do",
                               "what do I still have to do today", "what should I be working on",
                               "what am I doing today"])
def test_show(s):
    assert tc.parse(s) == {"show": True}


@pytest.mark.parametrize("s", ["what's left of the budget", "how many things in my truck",
                               "how much is left on the loan", "what's left on the Smith job",
                               "what's left in the bank", "how much is left"])
def test_not_the_list(s):
    assert not (tc.parse(s) or {}).get("show")
