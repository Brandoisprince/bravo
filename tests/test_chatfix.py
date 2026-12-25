"""Build 268: typing and voice-dictation slips are tidied before chat routes the message — the history and
the AI still get exactly what was typed. Each fix is narrow: an obvious slip, never a guess at meaning."""
import pytest

from bravo.chatfix import tidy
from tests.test_web import no_proxy, wait, web  # noqa: F401


@pytest.mark.parametrize("raw,clean", [
    ("whats do today", "what's due today"), ("what's due to day", "what's due today"),
    ("what's on my to-do-list", "what's on my to-do list"), ("Ace Plumbing payed", "Ace Plumbing paid"),
    ("Ace Plumbing has paid", "Ace Plumbing paid"), ("who owe me money", "who owes me money"),
    ("billed Ace Plumbing four thousand", "billed Ace Plumbing 4000"), ("billed Bob twenty five hundred", "billed Bob 2500"),
    ("bill Bob six grand", "bill Bob 6000"), ("i'm done with the supplier call", "done with the supplier call"),
    ("finished the supplier call", "done with the supplier call"), ("finished with the deck", "done with the deck"),
    ("turn of the tv", "turn off the tv"), ("turn the tv of", "turn the tv off"), ("pause the t.v.", "pause the tv"),
    ("volume up 3 times", "volume up 3"), ("what time is it ?", "what time is it?"), ("ok what's on my list", "what's on my list"),
])
def test_slips(raw, clean):
    assert tidy(raw) == clean


@pytest.mark.parametrize("text", ["I have a turn of phrase", "the kids have paid attention", "Show me a photo of the roof",
                                  "write a pitch for a roofing company", "what's the weather like"])
def test_leaves_real_sentences_alone(text):
    assert tidy(text) == text


def test_history_keeps_what_was_typed(web, store):  # noqa: F811
    store.add_todo("Call the supplier")
    r = web("/api/chat", {"text": "whats do today"})
    assert r.get("handled") and wait(web, r["job"])["result"].startswith("⏰")
    assert [m["content"] for m in store.chat_history(5) if m["role"] == "user"][-1] == "whats do today"
