"""Build 425: "remind me to turn off the TV at 10" was 10 AM; "dinner at 7" 7 AM. Evening things with a bare 7–11
are PM now. Work things ("call Bob at 10", "meet the crew at 7") and an explicit "am" are unchanged."""
import time

import pytest

from bravo import when

MORNING = time.mktime((2027, 1, 4, 6, 0, 0, 0, 0, -1))


@pytest.mark.parametrize("t,h", [("turn off the tv at 10", 22), ("dinner with the in-laws at 7", 19),
                                 ("take out the trash at 9", 21), ("lock up the shop at 8", 20), ("movie at 7:30", 19),
                                 ("call bob at 10", 10), ("breakfast meeting at 8", 8), ("dinner at 7am", 7),
                                 ("meet the crew at 7", 7)])
def test_hours(t, h):
    assert time.localtime(when.due_from(t, MORNING)).tm_hour == h
