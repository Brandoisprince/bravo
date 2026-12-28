"""Build 339: how people type on a phone — "Hey bravo, …", a trailing emoji, "Who owes me??", "Play Netflix.",
"… please", "spent like 300", ALL CAPS — sent good messages to the AI instead of the right answer."""
import pytest

from bravo import chatfix, expenses
from tests.test_web import wait, web  # noqa: F401


@pytest.mark.parametrize("raw,clean", [
    ("spent 300 on lumber 👍", "spent 300 on lumber"), ("Hey bravo, spent 300 on lumber", "spent 300 on lumber"),
    ("Who owes me??", "Who owes me?"), ("Play Netflix.", "Play Netflix"), ("play netflix please", "play netflix"),
    ("add buy screws please", "add buy screws"), ("how am i doing this month?!", "how am i doing this month?"),
    ("spent 300 on lumber 🔨🪵", "spent 300 on lumber"),
    ("👍", "👍"), ("please", "please"), ("Mr. Smith", "Mr. Smith"), ("call at 5 p.m.", "call at 5 p.m."),
    ("e.g.", "e.g.")])
def test_tidy(raw, clean):
    assert chatfix.tidy(raw) == clean


def test_amount_words():
    assert expenses.parse("spent like 300 on lumber")["log"] == 300
    assert expenses.parse("spent around $300 on lumber")["log"] == 300
    assert expenses.parse(chatfix.tidy("SPENT 300 ON LUMBER"))["what"] == "lumber"


@pytest.mark.parametrize("t", ["spent 300 on lumber 👍", "Hey bravo, spent 300 on lumber", "Who owes me??",
                               "add buy screws please"])
def test_handled_without_ai(web, t):
    r = web("/api/chat", {"text": t})
    assert r.get("handled"), t


def test_todo_text_has_no_please(web, store):
    wait(web, web("/api/chat", {"text": "add buy screws please"})["job"])
    assert [x["text"] for x in store.todos()] == ["Buy screws"]
