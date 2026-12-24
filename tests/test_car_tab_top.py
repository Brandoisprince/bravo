"""Build 243: Car tab — the long intro hides once a car is added, and the chat tip uses truck examples."""
from bravo import web as webmod


def test_car_top():
    p = webmod.PAGE
    assert '<p class="meta" id="carintro">' in p
    assert '$("carintro").style.display=(r.vehicles||[]).length?"none":"";' in p
    assert "“do I need gas?”" in p and "“car battery?”" not in p
