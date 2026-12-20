"""Build 149: every button tapped while the PC is unreachable gives a plain message, not silence."""
from bravo import web


def test_global_unreachable_handler():
    p = web.PAGE
    assert 'addEventListener("unhandledrejection"' in p
    assert "That didn't go through" in p and "It MAY have done it" in p
    assert "e.preventDefault()" in p
