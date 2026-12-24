"""Build 238: a long to-do list shows 20 at a time (soonest-due first) with "Show 20 more (N left)"."""
from bravo import web as webmod


def test_page_bits():
    p = webmod.PAGE
    assert "const TODO_PAGE=20;let todoShow=TODO_PAGE;" in p
    assert "const shown=list.slice(0,todoShow);" in p and '"Show "+Math.min(TODO_PAGE' in p
    assert "(a.done-b.done)||" in p  # open first, then by due time
