"""Build 423: the 💰 Money card showed "$400 more out than in" (red) when no payments were logged, and never showed
the business miles."""
from bravo import web as webmod
from tests.test_web import web  # noqa: F401


def test_api_miles(web, store):
    store.add_trip(45, "smith job")
    store.add_trip(10, "bank")
    r = web("/api/expenses", None)
    assert r["miles"] == 55 and r["trips"] == 2


def test_api_no_miles(web, store):
    r = web("/api/expenses", None)
    assert r["miles"] == 0 and r["trips"] == 0


def test_page():
    assert '"no payments logged this month"' in webmod.PAGE
    assert '" business miles this year ("' in webmod.PAGE
    assert 'kept<0&&r.collected?";color:var(--acc)"' in webmod.PAGE
