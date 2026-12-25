"""Build 266: on day one the Brief tab showed two cards of "nothing completed / none / nothing / $0.00" and a
monospace stats block. Now one plain line until BRAVO has done something; the full cards come back after."""
from bravo import web as webmod
from tests.test_web import no_proxy, web  # noqa: F401


def test_idle_on_day_one_then_not(web, store):  # noqa: F811
    assert web("/api/state")["idle"] is True
    store.create_objective("write a pitch for Ace Plumbing")
    assert web("/api/state")["idle"] is False


def test_page():
    p = webmod.PAGE
    assert 'id="idlex" style="display:none"' in p and "Nothing yet. Once BRAVO has a brain" in p
    assert '$("idlex").style.display=s.idle?"block":"none"' in p
