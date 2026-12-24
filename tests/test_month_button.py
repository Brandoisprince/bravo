"""Build 229: Money tab "This month" / "Last month" buttons → /api/month."""
from bravo import web as webmod
from tests.test_web import no_proxy, wait, web  # noqa: F401


def test_page():
    p = webmod.PAGE
    assert "onclick=\"loadMonth('')\"" in p and "onclick=\"loadMonth('/last')\"" in p
    assert 'api("/api/month"+which)' in p


def test_api(web):  # noqa: F811
    wait(web, web("/api/chat", {"text": "billed Ace Plumbing 4500"})["job"])
    t = web("/api/month")["text"]
    assert "so far:" in t and "🧾 Billed: $4,500 on 1 invoice" in t
    assert "so far" not in web("/api/month/last")["text"].split("\n")[0]
