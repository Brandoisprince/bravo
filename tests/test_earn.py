"""The Money helper: a few details -> a ready-to-send estimate, invoice, ad, proposal, follow-up."""
import pytest

from bravo import earn
from tests.test_web import web, wait  # noqa: F401  (reuse the live-server fixture)


def test_build_prompt_includes_details_and_asks_when_blank():
    p = earn.build_prompt("estimate", "Replace drywall, $55/hr, 16 hours, materials $400")
    assert "drywall" in p and "ready to copy and send" in p.lower()
    blank = earn.build_prompt("invoice", "   ")
    assert "ask for" in blank.lower()           # no details -> BRAVO asks what it needs


def test_unknown_kind_raises():
    with pytest.raises(KeyError):
        earn.build_prompt("get-rich-quick", "x")


def test_kinds_cover_the_money_tasks():
    ks = {k["kind"] for k in earn.kinds()}
    assert {"estimate", "invoice", "ad", "proposal", "followup", "price"} <= ks
    assert all(k["label"] for k in earn.kinds())


def test_earn_route_runs_as_a_chat_job(web):
    kinds = web("/api/earn/kinds")["kinds"]
    assert any(k["kind"] == "ad" for k in kinds)
    job = wait(web, web("/api/earn", {"kind": "ad", "details": "Oak dresser, $120, Mesa AZ"})["job"])
    assert job["status"] == "done" and job["kind"] == "chat" and job["result"]


def test_earn_route_rejects_a_bad_kind(web):
    try:
        web("/api/earn", {"kind": "nope", "details": "x"})
        raise AssertionError("expected 400")
    except Exception as e:
        assert "400" in str(e)
