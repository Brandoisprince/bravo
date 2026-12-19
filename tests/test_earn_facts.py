"""Money documents get real facts: today's date, a counting invoice number, contractor wording."""
import time

from bravo import docs, earn
from tests.test_web import web  # noqa: F401


def test_date_is_given_not_invented():
    now = time.mktime((2026, 12, 8, 10, 0, 0, 0, 0, -1))
    p = earn.build_prompt("estimate", "deck repair", now=now)
    assert "Today's date is December 8, 2026" in p


def test_invoice_number_counts_up(settings):
    assert docs.next_invoice_number(settings) == 1
    docs.save_document(settings, "invoice", "Amount due $500")
    docs.save_document(settings, "estimate", "x")
    assert docs.next_invoice_number(settings) == 2
    p = earn.build_prompt("invoice", "gutters $800", invoice_no=2)
    assert "Invoice number: INV-002." in p and "INV-001" not in p


def test_outreach_fits_contracting():
    p = earn.build_prompt("outreach", "Joe's rental, peeling paint")
    assert "website" not in p and "property manager" in p


def test_back_to_back_invoices_get_different_numbers(web, monkeypatch):
    from bravo import earn as e
    seen = []
    real = e.build_prompt
    monkeypatch.setattr(e, "build_prompt", lambda *a, **k: seen.append(k.get("invoice_no")) or real(*a, **k))
    import threading
    gate = threading.Event()
    from bravo import web as w
    monkeypatch.setattr(w.Jobs, "_execute", lambda self, jid: gate.wait(5), raising=False)
    web("/api/earn", {"kind": "invoice", "details": "a"})
    web("/api/earn", {"kind": "invoice", "details": "b"})
    gate.set()
    assert len(seen) == 2 and seen[0] != seen[1]


def test_pending_saves_counts_only_unfinished():
    from bravo import web as w
    j = w.Jobs.__new__(w.Jobs)
    j.jobs = {1: {"save": "invoice", "status": "queued"}, 2: {"save": "invoice", "status": "running"},
              3: {"save": "invoice", "status": "done"}, 4: {"save": "estimate", "status": "queued"}}
    assert j.pending_saves("invoice") == 2


def test_deleting_an_old_invoice_never_reuses_its_number(settings, store):
    a = docs.claim_invoice_number(settings, store)
    p = docs.save_document(settings, "invoice", "Amount due $500")
    b = docs.claim_invoice_number(settings, store)
    docs.save_document(settings, "invoice", "Amount due $600")
    p.unlink()                                   # owner deletes the first invoice file
    c = docs.claim_invoice_number(settings, store)
    assert (a, b, c) == (1, 2, 3)


def test_claims_are_unique_under_concurrency(settings, store):
    import threading
    got = []
    ts = [threading.Thread(target=lambda: got.append(docs.claim_invoice_number(settings, store)))
          for _ in range(12)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert sorted(got) == list(range(1, 13))


def test_existing_files_from_before_this_build_are_respected(settings, store):
    for _ in range(4):
        docs.save_document(settings, "invoice", "old")
    assert docs.claim_invoice_number(settings, store) == 5
