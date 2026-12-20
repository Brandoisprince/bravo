"""Build 148: a half-typed message survives the page reloading for an update."""
from bravo import web


def test_draft_saved_restored_and_cleared():
    p = web.PAGE
    assert 'addEventListener("input",saveDraft)' in p
    assert 'localStorage.getItem("bravoDraft")' in p
    assert p.count('$("box").value="";saveDraft();') == 2   # cleared only after a send the PC accepted
    assert "saveDraft();};" in p                             # voice typing is saved too
