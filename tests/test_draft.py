"""Build 148: a half-typed message survives the page reloading for an update."""
from bravo import web


def test_draft_saved_restored_and_cleared():
    p = web.PAGE
    assert 'addEventListener("input",saveDraft)' in p
    assert 'localStorage.getItem("bravoDraft")' in p
    # cleared only after a send the PC accepted — plus the local "open the remote" shortcut (build 242), which
    # sends nothing anywhere, so there's nothing to lose
    assert p.count('$("box").value="";saveDraft();') == 3
    assert 'WANT_REMOTE.test(t)){$("box").value="";saveDraft();openTab("pc");' in p
    assert "saveDraft();};" in p                             # voice typing is saved too
