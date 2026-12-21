"""Build 162: re-marking a closed deal doesn't re-count it; the recap names the biggest reply first."""
import time

from bravo import recap

WEEK = 7 * 86400


def test_remarking_won_keeps_the_original_date(store):
    lid = store.add_lead("Old Deck Job")
    store.set_lead_value(lid, 9000)
    store.set_lead_status(lid, "won")
    old = time.time() - 3 * WEEK
    store.db.execute("UPDATE leads SET updated=? WHERE id=?", (old, lid))
    store.set_lead_status(lid, "won")  # a second tap, weeks later
    assert store.lead(lid)["updated"] == old
    r = recap.summarize(store.leads(), time.time())
    assert r["won_week_usd"] == 0 and r["won_all_usd"] == 9000


def test_reopening_then_winning_again_does_count(store):
    lid = store.add_lead("Back Again")
    store.set_lead_status(lid, "won")
    store.db.execute("UPDATE leads SET updated=? WHERE id=?", (time.time() - 3 * WEEK, lid))
    store.set_lead_status(lid, "replied")
    store.set_lead_status(lid, "won")
    assert store.lead(lid)["updated"] > time.time() - 60


def test_contacted_again_still_resets_the_follow_up_clock(store):
    lid = store.add_lead("Nudged")
    store.set_lead_status(lid, "contacted")
    store.db.execute("UPDATE leads SET updated=? WHERE id=?", (time.time() - WEEK, lid))
    store.set_lead_status(lid, "contacted")  # you followed up again
    assert store.lead(lid)["updated"] > time.time() - 60


def test_recap_names_the_biggest_reply_first():
    now = time.time()
    leads = [{"name": "Small", "status": "replied", "value": 200, "created": now, "updated": now},
             {"name": "Big", "status": "replied", "value": 25000, "created": now, "updated": now},
             {"name": "Odd", "status": "replied", "value": "n/a", "created": now, "updated": now}]
    line = next(x for x in recap.summarize(leads, now)["lines"] if "replied" in x)
    assert line.index("Big") < line.index("Small")
