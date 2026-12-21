"""Build 174: an invoice job that fails or is stopped gives its number back (no gaps in your invoices)."""
from bravo import docs
from bravo.web import Jobs


def test_release_only_the_latest(settings, store):
    a = docs.claim_invoice_number(settings, store)
    b = docs.claim_invoice_number(settings, store)
    assert (a, b) == (1, 2)
    assert docs.release_invoice_number(store, 1) is False  # #2 was handed out since: keep the order
    assert docs.release_invoice_number(store, 2) is True
    assert docs.claim_invoice_number(settings, store) == 2  # reused, no gap


def _jobs(settings):
    j = Jobs.__new__(Jobs)
    j.settings = settings
    return j


def test_failed_invoice_job_releases(settings, store):
    n = docs.claim_invoice_number(settings, store)
    _jobs(settings)._release_invoice({"invoice_no": n, "status": "error"})
    assert docs.claim_invoice_number(settings, store) == n


def test_finished_invoice_keeps_its_number(settings, store):
    n = docs.claim_invoice_number(settings, store)
    _jobs(settings)._release_invoice({"invoice_no": n, "status": "done", "doc": "x.html"})
    assert docs.claim_invoice_number(settings, store) == n + 1


def test_release_happens_once(settings, store):
    n = docs.claim_invoice_number(settings, store)
    job = {"invoice_no": n, "status": "error"}
    jb = _jobs(settings)
    jb._release_invoice(job)
    m = docs.claim_invoice_number(settings, store)  # someone takes it again
    jb._release_invoice(job)                         # a second release must not give it away twice
    assert m == n and docs.claim_invoice_number(settings, store) == n + 1
