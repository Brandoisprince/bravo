"""Build 211: '💵 Part' on the Owed card records a part-payment (same as "Bob paid 2000" in chat)."""
from bravo import web as webmod
from tests.test_web import web  # noqa: F401


def test_part_payment(web, store):  # noqa: F811
    web("/api/owed/add", {"who": "Bob Smith", "amount": "4500"})
    inv = web("/api/owed")["invoices"][0]
    r = web("/api/owed/part", {"id": inv["id"], "amount": "$2,000"})
    assert r["ok"] and "$2,500 still owed" in r["message"]
    o = web("/api/owed")
    assert o["invoices"][0]["amount"] == 2500 and o["total"] == 2500
    r = web("/api/owed/part", {"id": inv["id"], "amount": "2.5k"})
    assert r["ok"] and "Paid in full" in r["message"] and web("/api/owed")["invoices"] == []


def test_bad_inputs(web, store):  # noqa: F811
    web("/api/owed/add", {"who": "Bob Smith", "amount": "4500"})
    inv = web("/api/owed")["invoices"][0]
    assert not web("/api/owed/part", {"id": inv["id"], "amount": "lots"})["ok"]
    assert not web("/api/owed/part", {"id": inv["id"], "amount": "0"})["ok"]
    tid = store.add_todo("Buy milk")
    assert not web("/api/owed/part", {"id": tid, "amount": "50"})["ok"]  # not an invoice
    assert web("/api/owed")["invoices"][0]["amount"] == 4500


def test_page_has_part_button():
    assert '"/api/owed/part"' in webmod.PAGE and 'el("button","btn alt","Part")' in webmod.PAGE
