"""Build 173: the math warning actually reaches the phone — from the Money buttons AND from plain chat.

Before: the warning was written onto a copy of the job and lost; and chat-made invoices were never checked."""
import pytest

from bravo.llm import fake_response, block_text
from tests.test_web import wait, web  # noqa: F401

BAD = "INVOICE\n\n- Labor: $1,000\n- Materials: $500\n\nTotal: $1,600"
GOOD = "INVOICE\n\n- Labor: $1,000\n- Materials: $500\n\nTotal: $1,500"


class _Says:
    def __init__(self, text):
        self.text = text

    def __call__(self, agent, system, messages, tools, schema):
        return fake_response(block_text(self.text))


@pytest.fixture
def team(request):
    return _Says(getattr(request, "param", BAD))


def test_money_button_warning_reaches_the_phone(web):  # noqa: F811
    job = wait(web, web("/api/earn", {"kind": "invoice", "details": "fence"})["job"])
    assert job["status"] == "done" and job.get("doc")
    assert job["result"].startswith("⚠️ Check the math") and "Check the math first" in (job.get("ready") or "")


def test_chat_invoice_is_checked_too(web):  # noqa: F811
    job = wait(web, web("/api/chat", {"text": "make an invoice for the fence job"})["job"])
    assert job["status"] == "done" and job["result"].startswith("⚠️ Check the math")


@pytest.mark.parametrize("team", [GOOD], indirect=True)
def test_good_math_gets_no_warning(web):  # noqa: F811
    job = wait(web, web("/api/chat", {"text": "make an invoice for the fence job"})["job"])
    assert "Check the math" not in job["result"]
