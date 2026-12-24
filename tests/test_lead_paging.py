"""Build 239: Leads list shows 15 at a time, replied first, closed last, with "Show 15 more leads"."""
from bravo import web as webmod


def test_page_bits():
    p = webmod.PAGE
    assert "const LEAD_PAGE=15;let leadShow=LEAD_PAGE;" in p
    assert "const RANK={replied:0,contacted:1,new:2,won:3,lost:4};" in p
    assert "shownL.forEach(d=>" in p and "??" not in p  # ?? breaks older iPhones
