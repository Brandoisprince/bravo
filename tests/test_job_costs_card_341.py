"""Build 341: job costs on the phone — each lead card shows what's been spent on it (and what's left / how much
over), and the Spent list says which job an expense belongs to."""
from bravo import expenses, web as webmod
from tests.test_web import wait, web  # noqa: F401


def test_leads_carry_spent(web, store):
    a = store.add_lead("Bob Smith", "")
    store.set_lead_value(a, 8000)
    store.add_lead("Sun Valley Pools", "")
    for t in ("spent 300 on lumber for the Smith job", "spent 120 on tile for Sun Valley", "spent 40 on gas"):
        wait(web, web("/api/chat", {"text": t})["job"])
    by = {d["name"]: d["spent"] for d in web("/api/leads")["leads"]}
    assert by == {"Bob Smith": 300, "Sun Valley Pools": 120}
    items = {x["what"]: x["job"] for x in web("/api/expenses")["items"]}
    assert items == {"lumber": "Bob Smith", "tile": "Sun Valley Pools", "gas": ""}


def test_page_bits():
    p = webmod.PAGE
    assert "spent on this job" in p and '"🔨 "+x.job+" job"' in p and "more out than in" in p


def test_a_lot_of_keeps_its_a():
    assert expenses.parse("spent 9000 on a lot of materials")["what"] == "a lot of materials"
    assert expenses.parse("spent 120 on an oil change")["what"] == "oil change"
