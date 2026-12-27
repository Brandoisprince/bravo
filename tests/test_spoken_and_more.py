"""Build 303: on a busy day the spoken brief read "Unpaid: $19,500 from 4 customers — Ace $4,500; Bob $12,000." and
stopped — it sounded like only two owed you. A cut list now ends "; and 2 more"."""
from bravo import morning

P = ("Unpaid: $19,500.50 from 4 customers — Ace Plumbing $4,500 (16 days late); Bob Smith $12,000 (6 days late); "
     "Rivera Kitchens $800.50 (3 days late); Jane Doe $2,200 (2 days late). Say “<name> paid” when it comes in.")


def test_says_how_many_more():
    out = morning._shorten(P, 150)
    assert out.endswith("; and 2 more.") and "Bob Smith $12,000" in out and len(out) <= 150


def test_whole_list_when_it_fits():
    out = morning._shorten(P, 400)
    assert out == P


def test_comma_lists_unchanged():
    assert morning._shorten("To chase today: A replied — follow up, 2 to-dos, 3 leads. More text here.", 40) == \
        "To chase today: A replied — follow up."
