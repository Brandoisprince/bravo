"""Build 161: the brief names the lead that matters most, with its dollar value."""
import time

from bravo import morning


def _lead(store, name, status, updated, value=0):
    lid = store.add_lead(name)
    store.set_lead_status(lid, status)
    store.db.execute("UPDATE leads SET updated=? WHERE id=?", (updated, lid))
    if value:
        store.set_lead_value(lid, value)
    store.db.commit()
    return lid


def test_longest_waiting_lead_is_named_first(store):
    now = time.time()
    _lead(store, "Old Roof Co", "contacted", now - 9 * 86400)
    _lead(store, "Newer Deck LLC", "contacted", now - 4 * 86400)
    line = morning.money_nudge(store, now)
    assert "no reply yet from Old Roof Co and 1 more" in line


def test_biggest_replied_job_is_named_first_with_its_value(store):
    now = time.time()
    _lead(store, "Small Patch", "replied", now - 3600, 300)
    _lead(store, "Kitchen Remodel", "replied", now - 7200, 18500)
    line = morning.money_nudge(store, now)
    assert "Kitchen Remodel ($18,500) and 1 more replied" in line


def test_no_value_means_no_dollar_tag(store):
    _lead(store, "Ace Plumbing", "replied", time.time())
    line = morning.money_nudge(store)
    assert "Ace Plumbing replied" in line and "$" not in line
