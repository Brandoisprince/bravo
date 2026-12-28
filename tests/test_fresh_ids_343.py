"""Build 343: SQLite reuses a deleted row's id, so anything remembered by id (a job's costs, an invoice's
part-payments, an Undo) could attach to an unrelated new to-do or lead. New ids now always move forward."""
import threading

from bravo.store import Store


def test_ids_never_reused(store):
    a = store.add_lead("A", "")
    store.delete_lead(a)
    assert store.add_lead("B", "") == a + 1
    t = store.add_todo("x")
    store.delete_todo(t)
    assert store.add_todo("y") == t + 1


def test_undo_keeps_its_old_id(store):
    t = store.add_todo("Call the inspector")
    row = store.todo(t)
    store.delete_todo(t)
    store.add_todo("Something else")
    assert store.restore_todo(row) == t
    lid = store.add_lead("Bob Smith", "")
    lrow = store.lead(lid)
    store.delete_lead(lid)
    store.add_lead("Someone", "")
    assert store.restore_lead(lrow) == lid


def test_old_database_continues_above_existing_rows(tmp_path):
    s = Store(tmp_path / "x.db")
    s.db.execute("INSERT INTO todos(id, text, done, created) VALUES (40, 'old', 0, 1)")
    assert s.add_todo("new") == 41


def test_two_connections_at_once(tmp_path):
    p = tmp_path / "x.db"
    Store(p)
    ids, errs = [], []

    def add(n):
        try:
            st = Store(p)
            for i in range(25):
                ids.append(st.add_todo(f"t{n}-{i}"))
        except Exception as e:  # noqa: BLE001
            errs.append(e)
    th = [threading.Thread(target=add, args=(n,)) for n in range(4)]
    [x.start() for x in th]
    [x.join() for x in th]
    assert not errs and len(ids) == 100 and len(set(ids)) == 100
