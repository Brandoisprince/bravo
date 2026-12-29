"""Build 356: a job whose logged costs passed its price wasn't in the morning brief. Now: "Job costs: Bob Smith is
$1,000 over its $8,000 price." (and a heads-up at 90%), spoken too."""
from bravo import morning


def _job(store, name, value, spent, status=None):
    lid = store.add_lead(name, "")
    if value:
        store.set_lead_value(lid, value)
    if status:
        store.set_lead_status(lid, status)
    store.add_expense(spent, "materials", lead_id=lid)
    return lid


def test_over_and_close(store):
    _job(store, "Bob Smith", 8000, 9000)
    _job(store, "Sun Valley Pools", 5000, 4600)
    _job(store, "Fine Co", 5000, 1000)  # well under — not mentioned
    line = morning.job_cost_line(store)
    assert line == "Job costs: Bob Smith is $1,000 over its $8,000 price; Sun Valley Pools has $400 left of $5,000."
    b = morning.compose(store)
    assert line in b and line in morning.spoken(b, limit=2000)


def test_quiet_cases(store):
    _job(store, "No Price", 0, 900)
    _job(store, "Lost One", 1000, 5000, status="lost")
    assert morning.job_cost_line(store) == ""
    assert "Job costs" not in morning.compose(store)
