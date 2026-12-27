"""Build 307: the ⏰ box on a to-do saved the WRONG time without saying so — "tmrw 3pm" → today 3pm, "12/30" → today
noon, "fri 9am" → tomorrow, "saturday at 8" → tonight, "next tuesday 2:30" lost the 2:30. The box reads its whole
text as a time now. Chat is unchanged (it stays strict inside sentences)."""
import time

import pytest

from bravo import when

NOW = time.mktime((2026, 12, 27, 11, 43, 0, 0, 0, -1))  # Sunday 11:43 AM


def at(y, mo, d, h, mi=0):
    return time.mktime((y, mo, d, h, mi, 0, 0, 0, -1))


@pytest.mark.parametrize("w,want", [
    ("tmrw 3pm", at(2026, 12, 28, 15)), ("12/30", at(2026, 12, 30, 9)), ("12/30 4pm", at(2026, 12, 30, 16)),
    ("dec 30 at 10am", at(2026, 12, 30, 10)), ("december 30th", at(2026, 12, 30, 9)),
    ("fri 9am", at(2027, 1, 1, 9)), ("saturday at 8", at(2027, 1, 2, 8)), ("saturday 8", at(2027, 1, 2, 8)),
    ("next tuesday 2:30", at(2026, 12, 29, 14, 30)), ("tue 2", at(2026, 12, 29, 14)),
    ("tomorrow @ 7", at(2026, 12, 28, 7)), ("7 tomorrow", at(2026, 12, 28, 7)), ("monday morning", at(2026, 12, 28, 9)),
    ("1/2", at(2027, 1, 2, 9)), ("jan 2 at 3pm", at(2027, 1, 2, 15)), ("weekend", at(2027, 1, 2, 9)),
    ("after lunch", at(2026, 12, 27, 13)), ("9a", at(2026, 12, 28, 9)),
    # the forms that already worked still do
    ("3pm", at(2026, 12, 27, 15)), ("tonight", at(2026, 12, 27, 20)), ("friday", at(2027, 1, 1, 9)),
    ("next week", at(2026, 12, 28, 9)), ("in 2 hours", NOW + 7200), ("eod", at(2026, 12, 27, 17))])
def test_box(w, want):
    assert when.due_from_box(w, NOW) == want


@pytest.mark.parametrize("w", ["later", "soon", "whenever", "asap-ish"])
def test_still_says_it_cant_read_it(w):
    assert when.due_from_box(w, NOW) is None


def test_chat_reader_unchanged():
    assert when.due_from("call the supplier at 2 houses", NOW) is None
