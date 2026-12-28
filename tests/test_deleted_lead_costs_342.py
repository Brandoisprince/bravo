"""Build 342: the database reuses a deleted lead's id, so a brand-new lead inherited the deleted job's costs
("🛒 $300 spent on this job" on a customer you'd never spent anything on). Undo must still bring them back."""
from tests.test_web import web  # noqa: F401


def test_new_lead_does_not_inherit(store):
    a = store.add_lead("Bob Smith", "")
    store.add_expense(300, "lumber", lead_id=a)
    store.delete_lead(a)
    b = store.add_lead("Brand New Customer", "")
    assert b != a  # build 343: ids are no longer reused at all
    assert store.job_costs() == {} and store.job_expenses(b) == []
    assert len(store.expenses()) == 1  # the expense itself is kept


def test_undo_relinks(store):
    a = store.add_lead("Bob Smith", "")
    store.add_expense(300, "lumber", lead_id=a)
    row = store.lead(a)
    store.delete_lead(a)
    assert store.job_costs() == {}
    store.restore_lead(row)
    assert store.job_costs() == {a: 300}


def test_through_the_phone(web, store):
    a = store.add_lead("Bob Smith", "")
    store.add_expense(300, "lumber", lead_id=a)
    r = web("/api/lead/delete", {"id": a})
    web("/api/lead/add", {"name": "Someone Else"})
    assert {d["name"]: d["spent"] for d in web("/api/leads")["leads"]} == {"Someone Else": 0}
    assert r.get("undo")
