"""Build 145: set a lead's dollar value with a tap on the phone."""
import pytest
from bravo import web as w
from tests.test_web import web  # noqa: F401


@pytest.mark.parametrize("raw,v", [("4500", 4500), ("$4,500", 4500), ("4.5k", 4500), ("$ 12K", 12000),
                                   ("", 0), ("0", 0), (None, 0), ("99.99", 99.99)])
def test_lead_value_parse(raw, v):
    assert w.lead_value(raw) == v


@pytest.mark.parametrize("raw", ["abc", "-5", "4,5,00x", "1e9", "5 dollars"])
def test_lead_value_rejects(raw):
    assert w.lead_value(raw) is None


def test_set_value_over_api(web):  # noqa: F811
    lid = web("/api/lead/add", {"name": "Value Test Co"})["id"]
    assert web("/api/lead/value", {"id": lid, "value": "4.5k"}) == {"ok": True, "value": 4500.0}
    row = next(d for d in web("/api/leads")["leads"] if d["id"] == lid)
    assert row["value"] == 4500
    assert web("/api/lead/value", {"id": lid, "value": ""})["value"] == 0


def test_page_has_value_button():
    assert '"/api/lead/value"' in w.PAGE and '"💵 "+cash(wonUsd)' in w.PAGE
