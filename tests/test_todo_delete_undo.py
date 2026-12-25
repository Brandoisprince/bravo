"""Build 256: deleting a to-do has Undo (same bar as ticking) instead of an "are you sure?" pop-up —
and Undo puts it back exactly: same id (so same place), due time, tick and dates."""
from bravo import web as webmod
from tests.test_web import no_proxy, web  # noqa: F401


def test_delete_then_restore_exactly(web, store):  # noqa: F811
    a = store.add_todo("Call the supplier", 1_900_000_000.0)
    b = store.add_todo("Order drywall")
    store.complete_todo(b)
    for tid in (a, b):
        before = store.todo(tid)
        r = web("/api/todo/delete", {"id": tid})
        assert r["ok"] and r["undo"]["text"] == before["text"] and store.todo(tid) is None
        assert web("/api/todo/restore", {"row": r["undo"]})["id"] == tid
        assert store.todo(tid) == before


def test_restore_when_the_id_is_taken_gets_a_new_one(web, store):  # noqa: F811
    tid = store.add_todo("Buy screws")
    gone = web("/api/todo/delete", {"id": tid})["undo"]
    store.restore_todo(dict(gone))  # restored once already (double tap on Undo)
    new = web("/api/todo/restore", {"row": gone})["id"]
    assert new != tid and store.todo(new)["text"] == "Buy screws"


def test_restore_rejects_junk(web):  # noqa: F811
    import urllib.error
    for body in ({"row": {}}, {"row": None}):
        try:
            web("/api/todo/restore", body)
            raise AssertionError("junk was accepted")
        except urllib.error.HTTPError as e:
            assert e.code == 400


def test_page_uses_undo_not_confirm():
    p = webmod.PAGE
    assert 'undoBar("🗑️ Deleted “"+t.text+"”"' in p and 'api("/api/todo/restore",{row:r.undo})' in p
    assert 'confirm("Delete “"+t.text' not in p
