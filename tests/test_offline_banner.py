"""Build 140: the phone says plainly when it can't reach the PC, and never hangs or piles up requests."""
from bravo import web


def test_offline_banner_and_timeout_in_page():
    p = web.PAGE
    assert 'id="offline"' in p and "Can't reach your PC" in p
    assert "AbortController" in p and "ac.abort()" in p and "window.AbortController?" in p          # a sleeping PC can't hang a request forever
    assert "if(refreshing||document.hidden)return" in p                            # polls never stack up
    assert "offlineShow(false)" in p                              # banner clears when the PC answers
