"""Build 413: "Monday the 5th" gave Monday the 15th; "next month" had no date; "on march 1" in the ⏰ box was 5 PM."""
import time

import pytest

from bravo import when

NOW = time.mktime((2027, 2, 10, 10, 0, 0, 0, 0, -1))


def _f(d):
    return d and time.strftime("%a %Y-%m-%d %H:%M", time.localtime(d))


@pytest.mark.parametrize("t,want", [("call on monday the 5th", "Mon 2027-04-05 09:00"),
                                    ("call friday the 13th at 2pm", "Fri 2027-08-13 14:00"),
                                    ("call next month", "Mon 2027-03-01 09:00"),
                                    ("call early next month at 10am", "Mon 2027-03-01 10:00"),
                                    ("pay by end of next month", "Wed 2027-03-31 17:00")])
def test_chat(t, want):
    assert _f(when.due_from(t, NOW)) == want


def test_next_months_invoice_not_a_date():
    assert when.due_from("next month's invoice", NOW) is None


@pytest.mark.parametrize("t,want", [("on march 1", "Mon 2027-03-01 09:00"), ("by march 1 at 3pm", "Mon 2027-03-01 15:00"),
                                    ("next month", "Mon 2027-03-01 09:00"), ("monday the 5th", "Mon 2027-04-05 09:00")])
def test_box(t, want):
    assert _f(when.due_from_box(t, NOW)) == want


def test_new_years_eve_next_month():
    nye = time.mktime((2026, 12, 31, 22, 0, 0, 0, 0, -1))
    assert _f(when.due_from("call next month", nye)) == "Fri 2027-01-01 09:00"
