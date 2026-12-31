"""Build 414: the new date words (411–413) through chat. "Move X to the 15th" and "change X to the 20th at 3pm" went
to the AI (nothing moved); "remind me the 3rd of January to file" too; "…on Monday the 5th to call Ace" saved as
"Call ace the 5th"."""
import time

from bravo import when
from tests.test_web import wait, web  # noqa: F401


def _say(web, t):
    r = web("/api/chat", {"text": t})
    assert r.get("handled"), t
    return wait(web, r["job"])["result"]


def _due(store, text):
    t = next(x for x in store.todos() if x["text"] == text)
    return time.localtime(t["due"])


def test_add_texts_and_dates(web, store):
    _say(web, "remind me on monday the 5th to call ace")
    _say(web, "remind me the 3rd of january to file")
    _say(web, "remind me next month to renew the insurance")
    texts = {t["text"] for t in store.todos()}
    assert {"Call ace", "File", "Renew the insurance"} <= texts, texts
    d = _due(store, "Call ace")
    assert (d.tm_mday, d.tm_wday) == (5, 0)
    assert (_due(store, "File").tm_mon, _due(store, "File").tm_mday) == (1, 3)
    assert _due(store, "Renew the insurance").tm_mday == 1


def test_move_to_the_nth(web, store):
    store.add_todo("Renew the insurance", None)
    store.add_todo("Call the bank", None)
    assert _say(web, "move renew the insurance to the 15th").startswith("⏰ Moved")
    assert _due(store, "Renew the insurance").tm_mday == 15
    _say(web, "change call the bank to the 20th at 3pm")
    d = _due(store, "Call the bank")
    assert (d.tm_mday, d.tm_hour) == (20, 15)


def test_not_a_move():
    from bravo import todochat
    assert todochat.parse("move the drywall to the 2nd floor") is None
    assert when.strip("Paint the 1st floor tomorrow") == "Paint the 1st floor"
