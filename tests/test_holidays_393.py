"""Build 393: "call mom on New Year's Day" had no date, and "Christmas Eve dinner at 6pm" said on Dec 31 was set
for TONIGHT at 6. Holidays are now dates (US rule for the floating ones; the reply always shows the date)."""
import time

import pytest

from bravo import when

NYE = time.mktime((2026, 12, 31, 1, 0, 0, 0, 0, -1))


def day(t, now=NYE):
    d = when.due_from(t, now)
    return d and time.strftime("%Y-%m-%d %H:%M", time.localtime(d))


@pytest.mark.parametrize("t,want", [
    ("call mom on new year's day", "2027-01-01 09:00"), ("pay rent on new years day", "2027-01-01 09:00"),
    ("party new year's eve at 8pm", "2026-12-31 20:00"), ("christmas eve dinner at 6pm", "2027-12-24 18:00"),
    ("call grandma on christmas", "2027-12-25 09:00"), ("order turkey before thanksgiving", "2027-11-24 09:00"),
    ("finish the deck by memorial day", "2027-05-31 09:00"), ("bbq on labor day at 2pm", "2027-09-06 14:00"),
    ("flowers for mother's day", "2027-05-09 09:00"), ("brunch on easter at 11am", "2027-03-28 11:00"),
    ("close the office on july 4th", "2027-07-04 09:00"), ("call the bank on valentine's day", "2027-02-14 09:00")])
def test_holiday_dates(t, want):
    assert day(t) == want


@pytest.mark.parametrize("t", ["buy halloween decorations", "christmas lights", "new year's resolution list"])
def test_names_in_an_item_are_not_dates(t):
    assert day(t) is None


def test_after_a_holiday_that_just_passed_is_not_next_year():
    assert day("return gifts after christmas") is None
    assert day("return gifts after christmas", time.mktime((2026, 12, 20, 9, 0, 0, 0, 0, -1))) == "2026-12-26 09:00"


def test_thanksgiving_this_year_when_still_ahead():
    assert day("call the caterer before thanksgiving", time.mktime((2026, 11, 1, 9, 0, 0, 0, 0, -1))) == "2026-11-25 09:00"


def test_no_passed_note_for_holidays():
    d = when.due_from("call grandma on christmas", NYE)
    assert when.rolled_note(d, "Call grandma on christmas", NYE) == ""
