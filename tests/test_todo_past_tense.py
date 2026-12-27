"""Build 235: "called Bob" / "I ordered the drywall" tick off the matching to-do; "mark all done" never ticks one at random."""
import pytest

from bravo import todochat as tc


@pytest.fixture
def lst(store):
    for x in ("Call the supplier", "Call the supplier about lumber", "Call Bob", "Order drywall", "Pick up permits",
              "Get the truck inspected"):
        store.add_todo(x)
    return store


def open_texts(store):
    return {t["text"] for t in store.todos()}


@pytest.mark.parametrize("s,gone", [("called bob", "Call Bob"), ("finished calling bob", "Call Bob"),
                                    ("I ordered the drywall", "Order drywall"),
                                    ("picked up the permits", "Pick up permits"),
                                    ("just got the truck inspected", "Get the truck inspected"),
                                    ("called the supplier", "Call the supplier")])
def test_past_tense_ticks(lst, s, gone):
    out = tc.run(tc.parse(s), lst)
    assert f"Ticked off: “{gone}”" in out and gone not in open_texts(lst) and len(lst.todos()) == 5


@pytest.mark.parametrize("s", ["I called my mom", "paid the supplier", "I got a new phone", "got the permits"])
def test_no_match_goes_to_ai(lst, s):
    c = tc.parse(s)
    # build 317: "got the permits" may ASK about "Pick up permits" — it still ticks nothing
    assert c is None or tc.run(c, lst) in ("", "✅ Did you mean “Pick up permits”? Say “done with pick up permits” and "
                                               "I'll tick it off.")
    assert len(lst.todos()) == 6


@pytest.mark.parametrize("s", ["got it", "called him", "got back", "got home"])
def test_vague_not_a_todo(s):
    assert tc.parse(s) is None


@pytest.mark.parametrize("s", ["mark all done", "mark everything done", "clear my list",
                               "clear the whole to-do list", "tick off all of them"])
def test_never_bulk(lst, s):
    out = tc.run(tc.parse(s), lst)
    assert "one to-do at a time" in out and len(lst.todos()) == 6


def test_invoice_still_wins(lst):
    assert tc.parse("sent the invoice to Bob for 4500") == {"invoice": "Bob", "amount": 4500.0}
