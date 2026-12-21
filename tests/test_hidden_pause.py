"""Build 155: no polling while the page is hidden; instant catch-up when it's back on screen."""
from bravo import web


def test_hidden_pause_and_catch_up():
    p = web.PAGE
    assert "if(refreshing||document.hidden)return" in p
    assert '||document.hidden)return;' in p.split("async function pcRefresh")[1][:120]
    assert 'addEventListener("visibilitychange",()=>{if(!document.hidden){refresh();checkUpdate();}})' in p
