"""Build 324: lists were read 100 to-dos / 200 leads at a time. With 120 open invoices, "who owes me" saw 70 and said
$70,000 owed instead of $120,000; a lead older than the newest 200 stopped matching "Bob Smith signed"."""
from bravo import leadchat, todochat as tc


def test_who_owes_me_counts_every_invoice(store):
    for i in range(120):
        store.add_todo(f"Get paid: Customer{i} $1,000 (invoiced Dec 1)", None)
    for i in range(30):
        store.add_todo(f"Task {i}", None)
    assert len(tc.open_invoices(store)) == 120
    assert tc.run(tc.parse("who owes me"), store).startswith("💵 120 open invoices — $120,000 owed")


def test_old_lead_still_matches(store):
    store.add_lead("Bob Smith", "")
    for i in range(250):
        store.add_lead(f"Company {i}", "")
    c = leadchat.parse("Bob Smith signed", store.leads())
    assert leadchat.run(c, store).startswith("📇 “Bob Smith” → WON")
