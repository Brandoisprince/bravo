"""Build 200: "what's new?" in chat + a 🆕 card in the Brief tab, read from CHANGELOG.md — which must stay
newest-first (builds 100–199 had been sitting UNDER build 99, and one entry was glued onto another's line)."""
import re
from pathlib import Path

import pytest

from bravo import whatsnew
from bravo import web as webmod
from tests.test_web import wait, web  # noqa: F401

CL = Path(__file__).resolve().parents[1] / "CHANGELOG.md"


def test_changelog_is_newest_first_and_complete():
    text = CL.read_text(encoding="utf-8")
    nums = [int(m) for m in re.findall(r"(?m)^## (?:Build )?(\d+)", text)]
    assert nums == sorted(nums, reverse=True) and len(nums) == len(set(nums))
    from bravo import BUILD
    assert nums[0] == BUILD, "the current build must be the top entry"
    assert not re.search(r"\S## ", text), "an entry got glued onto the end of another line"


def test_recent_and_one_liners():
    items = whatsnew.recent(5)
    assert len(items) == 5 and items[0][0] > items[-1][0]
    assert all(t and "\n" not in t and len(t) <= 160 for _, t in items)


@pytest.mark.parametrize("ask", ["what's new?", "what changed", "any updates", "what did you fix", "release notes"])
def test_chat_asks(ask):
    assert whatsnew.answer(ask).startswith("🆕 The latest")


@pytest.mark.parametrize("ask", ["what's new with the deck", "any updates on the Ace job", "what changed on the invoice"])
def test_not_grabbed(ask):
    assert whatsnew.answer(ask) == ""


def test_missing_file_is_safe(tmp_path):
    assert whatsnew.recent(path=tmp_path / "nope.md") == []


def test_api_and_chat(web):  # noqa: F811
    assert web("/api/whatsnew")["items"][0]["build"] >= 200
    out = wait(web, web("/api/chat", {"text": "what's new?"})["job"])["result"]
    assert out.startswith("🆕")


def test_brief_card():
    assert 'id="newbox"' in webmod.PAGE and "async function loadNew()" in webmod.PAGE


def test_heading_bullet_takes_its_first_sub_bullet(tmp_path):  # build 215
    p = tmp_path / "CHANGELOG.md"
    p.write_text("## Build 214\n- Leads by chat:\n  - \"I quoted Bob 6500\" saves it. More.\n- Other.\n", encoding="utf-8")
    assert whatsnew.recent(1, p) == [(214, 'Leads by chat: "I quoted Bob 6500" saves it')]
