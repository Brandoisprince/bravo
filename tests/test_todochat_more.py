"""Build 136: common ways of asking for the to-do list, and delete/erase from it."""
import pytest
from bravo import todochat


@pytest.mark.parametrize("text", [
    "what's my to do list", "what is my to-do list for today", "what are my tasks", "my to-do list",
    "to do list", "todo list?", "the to do list", "what's the to-do list", "whats my list",
])
def test_show_phrases(text):
    assert todochat.parse(text) == {"show": True}


@pytest.mark.parametrize("text,item", [
    ("delete call bank from my to do list", "call bank"), ("erase milk from the list", "milk"),
    ("scratch buy lumber off my list", "buy lumber"),
])
def test_delete_phrases(text, item):
    assert todochat.parse(text)["done"] == item


@pytest.mark.parametrize("text", ["what's the list", "what's my list price", "to do list apps",
                                  "what's the best to do list app"])
def test_not_todo(text):
    assert todochat.parse(text) is None


def test_clear_my_list_is_refused_honestly():  # build 235: one sentence never wipes the list
    assert "one to-do at a time" in todochat.parse("clear my list")["say"]
