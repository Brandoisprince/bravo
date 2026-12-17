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
    assert {"estimate", "invoice", "ad", "proposal", "followup", "price",
            "outreach", "bounty"} <= ks
    assert all(k["label"] for k in earn.kinds())


def test_bounty_insists_on_authorization():
    p = earn.build_prompt("bounty", "found XSS on example.com")
    low = p.lower()
    assert "authorized" in low and "without permission is illegal" in low


def test_outreach_is_honest_not_spammy():
    p = earn.build_prompt("outreach", "Joe's Pizza, no website")
    assert "no spammy" in p.lower() and "honest" in p.lower()


def test_build_prompt_uses_the_saved_business_profile():
    p = earn.build_prompt("invoice", "fence repair $300", business="Acme Builders, lic #A1")
    assert "Acme Builders" in p and "don't leave" in p.lower()


def test_business_profile_saves_and_fills_documents(web, store):
    assert web("/api/business")["business"] == ""
    web("/api/business", {"business": "Acme Builders · (555) 123-4567 · rate $55/hr"})
    assert "Acme Builders" in web("/api/business")["business"]
    assert store.get_setting("business").startswith("Acme Builders")


def test_store_setting_upsert(store):
    assert store.get_setting("missing", "fallback") == "fallback"
    store.set_setting("k", "one")
    store.set_setting("k", "two")               # upsert, not duplicate
    assert store.get_setting("k") == "two"


def test_earn_route_runs_as_a_chat_job(web):
    kinds = web("/api/earn/kinds")["kinds"]
    assert any(k["kind"] == "ad" for k in kinds)
    job = wait(web, web("/api/earn", {"kind": "ad", "details": "Oak dresser, $120, Mesa AZ"})["job"])
    assert job["status"] == "done" and job["kind"] == "chat" and job["result"]
    assert "ready" in (job.get("ready") or "").lower()   # clean PC pop, not a truncated dump


def test_long_result_pops_the_clean_ready_note(settings, monkeypatch):
    from bravo.web import Jobs
    popped = []
    import bravo.pc as pcmod
    monkeypatch.setattr(pcmod, "act", lambda a, text="": popped.append(text) or "ok")
    Jobs(settings)._maybe_notify({"status": "done", "notify": True, "input": "x",
                                  "result": "LONG " * 200, "ready": "Invoice is ready — open BRAVO."})
    assert popped == ["Invoice is ready — open BRAVO."]   # not the 1000-char result


def test_earn_route_rejects_a_bad_kind(web):
    try:
        web("/api/earn", {"kind": "nope", "details": "x"})
        raise AssertionError("expected 400")
    except Exception as e:
        assert "400" in str(e)
