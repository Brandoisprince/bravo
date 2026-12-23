"""Build 181: more date questions answered by the PC clock (no AI needed), and an up-to-date help list."""
import time

import pytest

from bravo import clock

NOW = time.mktime((2026, 12, 22, 5, 43, 0, 0, 0, -1))  # Tuesday


@pytest.mark.parametrize("text,want", [
    ("time?", "🕒 It's 5:43 AM"),
    ("date", "📅 Today is Tuesday, December 22nd, 2026"),
    ("what year is it", "📅 It's 2026."),
    ("what month is it", "📅 It's December 2026."),
    ("what's the date tomorrow", "📅 Tomorrow is Wednesday, December 23rd, 2026."),
    ("how many days until christmas", "📅 3 days until Christmas (Friday, December 25th)."),
    ("how many days till christmas eve", "📅 2 days until Christmas Eve"),
    ("how long until new year's", "📅 10 days until New Year's (Friday, January 1st)."),
    ("days until march 15th", "📅 83 days until March 15 (Monday, March 15th)."),
    ("how many days until 15th of march", "📅 83 days until March 15"),
])
def test_answers(text, want):
    assert clock.answer(text, NOW).startswith(want)


def test_today_and_tomorrow_wording():
    xmas = time.mktime((2026, 12, 25, 9, 0, 0, 0, 0, -1))
    assert clock.answer("how many days until christmas", xmas).startswith("📅 Christmas is today")
    eve = time.mktime((2026, 12, 24, 9, 0, 0, 0, 0, -1))
    assert clock.answer("how many days until christmas", eve).startswith("📅 Christmas is tomorrow")


def test_after_the_day_it_counts_to_next_year():
    after = time.mktime((2026, 12, 26, 9, 0, 0, 0, 0, -1))
    assert clock.answer("how many days until christmas", after).startswith("📅 364 days until Christmas")


@pytest.mark.parametrize("text", ["how many days until my birthday", "how many days until february 30",
                                  "what time is the game tonight", "what time is it in tokyo"])
def test_unknowns_go_to_the_ai(text):
    assert clock.answer(text, NOW) == ""


def test_help_lists_the_newer_commands():
    h = clock.help_answer("what can I say without a brain")
    for bit in ("what's due today?", "how many days until Christmas?", "rewind the TV", "running hot",
                "I quoted Ace Plumbing 4500", "what's my pipeline worth?"):
        assert bit in h
