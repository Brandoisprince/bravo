"""Build 403: an invoice written off (build 392) vanished from the accountant's spreadsheet — not billed, not a bad
debt. Now it's listed as invoiced (note "written off") plus a "Written off" line and total; never as money in."""
from bravo import export
from tests.test_web import wait, web  # noqa: F401


def test_written_off_in_export(web, store):
    say = lambda t: wait(web, web("/api/chat", {"text": t})["job"])["result"]  # noqa: E731
    say("invoice ace plumbing 1200")
    say("invoice bob 500")
    say("bob paid")
    say("write off ace plumbing")
    import time
    d = export.year_csv(store, time.localtime().tm_year)
    assert d["money_in"] == 500 and d["invoiced"] == 1700 and d["written_off"] == 1200
    csv = d["csv"]
    assert "Written off,ace plumbing,,1200.00,bad debt — never paid" in csv
    assert "Invoice sent,ace plumbing,,1200.00,written off" in csv
    assert "Total written off (bad debt),,,1200.00" in csv


def test_no_write_off_line_when_none(store):
    import time
    d = export.year_csv(store, time.localtime().tm_year)
    assert "written off" not in d["csv"].lower() and d["written_off"] == 0
