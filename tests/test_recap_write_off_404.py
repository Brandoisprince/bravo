"""Build 404: the month recap left written-off invoices out of "Billed" and never mentioned them."""
from bravo import recap
from tests.test_web import wait, web  # noqa: F401


def test_month_shows_write_off(web, store):
    say = lambda t: wait(web, web("/api/chat", {"text": t})["job"])["result"]  # noqa: E731
    say("invoice ace plumbing 1200")
    say("invoice bob 500")
    say("bob paid")
    say("write off ace plumbing")
    out = recap.month_summary(store)
    assert "• 💵 Collected: $500" in out
    assert "• 🧾 Billed: $1,700 on 2 invoices" in out
    assert "• ✖️ Written off: $1,200 (1 invoice never paid)" in out
    assert "Still owed" not in out
