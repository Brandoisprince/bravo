"""Build 431: the 429/430 income/profit words worked for months and years but not weeks ("sales this week")."""
import pytest

from bravo import leadchat
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("t,which", [("sales this week", "this"), ("revenue this week", "this"),
                                     ("net this week", "this"), ("profit last week", "last"),
                                     ("what did i clear this week", "this"), ("income for last week", "last")])
def test_parse(t, which):
    assert leadchat.parse(t, []) == {"earnings": True, "which": which, "unit": "week"}


def test_chat(web, store):
    r = web("/api/chat", {"text": "sales this week"})
    assert r.get("handled")
    assert "this week" in wait(web, r["job"])["result"].lower()
